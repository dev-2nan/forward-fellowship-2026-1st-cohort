"""파일 읽기: 파일마다 역할 확인 → 중복 확인 → 형식 판별 → 추출(extractors) → 규칙 적용 → 저장.

공개 함수
- read_source_folder(source_dir, store_dir, rules, report): 자료 폴더의 파일을 처리하고 manifest 항목 목록을 돌려준다 (환경세팅).
  이전에 처리한 파일이 그대로면(이름·크기·수정 시각, 추출기 판과 분류 규칙이 같으면) 다시 읽지 않고 저장된 결과를 쓴다
  (공유 드라이브의 파일을 매번 내려받아 다시 추출하지 않게). 바뀐 파일만 다시 처리한다.
  검토할 공고 폴더의 파일은 "실행 입력"으로 기록만 하고 읽지 않는다 (실행 때 묶음마다 읽음).
- read_named_files(named_files, store_dir, rules, role_of, report, read_targets, extract_cache): 이름을 붙인 파일들을
  같은 방법으로 처리한다 (환경세팅과 실행 묶음이 같이 쓰는 처리 본체). extract_cache를 주면 추출 결과를 파일 해시로
  다시 쓴다 (분석 기록의 공고 파일).
- load_manifest(store_dir), load_document(store_dir, file_id), load_documents_by_type(store_dir, document_types):
  저장된 결과 읽기 (카드 만들기와 판정에서 사용).

추출 뒤 저장 전에 적용하는 규칙 (내용은 config.toml, 적용은 여기)
- 대외비: 파일 경로나 문서 앞부분에 키워드가 있으면 제외한다.
- 개인정보: 가리지 않고 블록마다 위치만 표시한다. 가리기는 LLM에 보낼 때만 쓴다 (실무자 화면에는 그대로 보여 줌).
- 문서 유형: 역할(폴더)과 본문, 파일 경로의 키워드로 정한다 (원본 증빙 판정, 엑셀 머리글 포함).

원본 폴더(source_dir)에는 아무것도 쓰지 않는다.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from collections.abc import Callable
from pathlib import Path

from pydantic import ValidationError

from ..config import (
    CERTIFICATION_PROOF,
    CURRICULUM_DOCUMENT,
    EVALUATION_OPINION,
    NOTICE,
    NOTICE_PARTS,
    OTHER_DOCUMENT,
    PAST_PROPOSAL,
    PAST_PROPOSALS,
    PAST_RESULTS,
    PERFORMANCE_PROOF,
    PERFORMANCE_SUMMARY,
    RESULT_NOTICE,
    SAMPLE_NOTICES,
    STAFF_LIST,
    TARGET_NOTICES,
    Rules,
    load_rules,
    proof_folder_kind,
    source_role_of,
)
from ..schemas import (
    READ_FILES,
    Block,
    Document,
    FileRecord,
    Items,
    ManifestEntry,
    PersonalInfo,
    Reporter,
    State,
    Status,
    read_lines,
    read_model,
    write_model,
)
from .block_tools import (
    PARENTHESES_PATTERN,
    STANDALONE_DATE_PATTERN,
    LabeledSpan,
    compact,
    find_labeled_spans,
    find_labeled_values,
    first_keyword_match,
    has_any_word,
    labels_to_fields,
)
from .extractors import EXTRACTORS

DOCS_DIR = "docs"               # 추출 결과를 두는 폴더
MANIFEST_FILE = "manifest.jsonl"

# 구글 드라이브의 구글 문서·시트·슬라이드는 폴더에 바로가기 파일로만 보여 내용이 없다.
GOOGLE_DOCUMENT_EXTENSIONS = {".gdoc", ".gsheet", ".gslides", ".gdraw", ".gform"}
GOOGLE_DOCUMENT_REASON = "구글 문서 형식이라 읽지 못함 (hwp·docx·xlsx·pdf로 내려받아 같은 폴더에 두세요)"

# 확장자 → 형식. 여기에 없는 확장자는 "unknown"(미지원)으로 기록된다.
# 확장자와 실제 내용이 다르면 추출기가 파일을 열지 못해 "오류"로 기록되므로 조용히 넘어가지 않는다.
EXTENSION_TO_FORMAT = {
    ".txt": "txt",
    ".docx": "docx",
    ".xlsx": "xlsx",
    ".xlsm": "xlsx",   # 매크로가 든 엑셀: 셀 값은 xlsx와 같이 읽는다
    ".hwpx": "hwpx",
    ".hwp": "hwp",
    ".pdf": "pdf",
}


UNCLASSIFIED = "미분류"


PROOF_SHAPE_MISSING = "판단 불가: 제목은 증명 문서인데 본문이 원본 증빙 모양이 아님 (원본이면 사람이 확인해 정함)"


PROOF_NAME_ONLY = "판단 불가: 파일명만 증명 문서이고 제목·본문이 원본 증빙 모양이 아님 (원본이면 사람이 확인해 정함)"


def find_confidential_reason(file_name: str, blocks: list[Block], rules: Rules) -> str | None:
    """대외비면 어디서 걸렸는지(파일명 / 문서 앞부분)를 돌려주고, 아니면 None을 돌려준다.

    사유에는 문서 내용을 인용하지 않는다. 글자를 못 읽은 파일(미지원·오류)도 파일명으로는 판정한다.
    """
    keywords = [compact(keyword) for keyword in rules.confidential.keywords]
    if any(keyword in compact(file_name) for keyword in keywords):
        return "대외비 표시 있음 (파일명)"
    first_blocks = blocks[: rules.confidential.check_first_blocks]
    if any(keyword in compact(block.text) for block in first_blocks for keyword in keywords):
        return "대외비 표시 있음 (문서 앞부분)"
    return None


def mark_personal_info(blocks: list[Block], rules: Rules) -> list[Block]:
    """블록마다 개인정보 자리를 찾아 personal_info에 표시한 새 목록을 돌려준다. 글자는 바꾸지 않는다.

    두 가지 방법으로 찾는다.
    - 항목 이름: "휴대전화", "주소" 같은 이름표가 붙은 값 (표의 오른쪽 칸 전체, 또는 "항목: 값" 줄의 값 부분)
    - 패턴: 휴대전화 번호, 이메일처럼 모양이 일정한 값 (어디서든)
    """
    labeled_spans: dict[int, list[LabeledSpan]] = {}
    for span in find_labeled_spans(blocks, labels_to_fields(rules.personal_info.labels)):
        labeled_spans.setdefault(span.index, []).append(span)

    marked_blocks = []
    for index, block in enumerate(blocks):
        found = []
        for span in labeled_spans.get(index, []):
            # 빈칸이나 "-" 같은 기호만 있는 입력란은 값이 없으므로 표시하지 않는다.
            if any(character.isalnum() for character in block.text[span.start:span.end]):
                found.append(PersonalInfo(kind=span.field, start=span.start, end=span.end))
        for kind, pattern in rules.personal_info.patterns.items():
            for match in re.finditer(pattern, block.text):
                found.append(PersonalInfo(kind=kind, start=match.start(), end=match.end()))
        marked_blocks.append(block.model_copy(update={"personal_info": remove_covered(found)}))
    return marked_blocks


def remove_covered(found: list[PersonalInfo]) -> list[PersonalInfo]:
    """다른 자리에 완전히 덮이는 자리를 뺀다. (예: 셀 전체 표시 안의 전화번호 패턴)"""
    kept = []
    for info in sorted(found, key=lambda info: (info.start, -info.end)):
        if kept and kept[-1].start <= info.start and info.end <= kept[-1].end:
            continue
        kept.append(info)
    return kept


def guess_document_type(file_name: str, rules: Rules) -> str:
    """파일 경로의 키워드로 문서 유형을 정한다. 위의 규칙부터 보고, 맞는 것이 없으면 "미분류"."""
    keywords_by_type = {rule.name: rule.keywords for rule in rules.document_types}
    return first_keyword_match(file_name, keywords_by_type) or UNCLASSIFIED


def classify_document(role: str, file_name: str, blocks: list[Block], file_format: str, rules: Rules) -> tuple[str, str]:
    """역할과 본문으로 문서 유형을 정한다. 돌려주는 값: (문서 유형, 사람이 확인할 점 또는 "").

    - 지난 제안서 폴더: 지난 제안서
    - 지난 결과 폴더: 평가 항목 표가 있으면 평가의견, 없으면 파일명 키워드(평가의견/결과통보), 그것도 없으면 결과 통보
    - 참고 공고 폴더와 검토할 공고(실행 때 넣은 묶음): 파일명 키워드로 공고 종류(입찰공고문, 제안요청서, 제출서식), 없으면 공고
      (두 쪽이 같은 규칙이라, 요구를 뽑는 문서도 같다)
    - 회사 자료 폴더: 엑셀은 머리글로(실적 정리, 인력 현황, 커리큘럼), 원본 증빙은 제목 + 본문 + 회사 이름으로,
      그 밖은 파일명 키워드로. 증명 문서처럼 보이지만 원본 모양이 아니면 기타 문서 + 판단 불가.
      원본 증빙 폴더(proof_rules.proof_folders)에 든 파일은 판정 없이 그 폴더의 원본 증빙 종류다.
    """
    if role == PAST_PROPOSALS:
        return PAST_PROPOSAL, ""
    if role == PAST_RESULTS:
        headers = {compact(header) for header in rules.bid_results.opinion_table_headers}
        if any(block.kind == "cell" and compact(block.text) in headers for block in blocks):
            return EVALUATION_OPINION, ""
        guessed = guess_document_type(file_name, rules)   # 표가 없는 평가의견도 있으므로 파일명을 본다
        return (guessed if guessed in (EVALUATION_OPINION, RESULT_NOTICE) else RESULT_NOTICE), ""
    if role in (SAMPLE_NOTICES, TARGET_NOTICES):
        guessed = guess_document_type(file_name, rules)
        return (guessed if guessed in NOTICE_PARTS else NOTICE), ""
    return classify_company_record(file_name, blocks, file_format, rules)


def classify_company_record(file_name: str, blocks: list[Block], file_format: str, rules: Rules) -> tuple[str, str]:
    """회사 자료 문서의 유형. 원본 증빙 폴더 → 엑셀 머리글 → 원본 증빙(제목 + 본문) → 파일명 키워드 순서로 본다."""
    folder_kind = proof_folder_kind(file_name, rules)
    if folder_kind:
        return folder_kind, ""
    if file_format == "xlsx":
        spreadsheet_type = spreadsheet_kind(blocks, rules)
        if spreadsheet_type:
            return spreadsheet_type, ""
    proof_type, note = proof_document_kind(blocks, rules)
    if proof_type:
        return proof_type, ""
    guessed = guess_document_type(file_name, rules)
    if guessed in (PERFORMANCE_PROOF, CERTIFICATION_PROOF):   # 파일명만 증명서
        return OTHER_DOCUMENT, note or PROOF_NAME_ONLY
    if note:
        return OTHER_DOCUMENT, note
    return (OTHER_DOCUMENT if guessed == UNCLASSIFIED else guessed), ""


def proof_document_kind(blocks: list[Block], rules: Rules) -> tuple[str | None, str]:
    """원본 증빙 문서인지 판정한다. 돌려주는 값: (실적증명서 / 인증·수상 / None, 사람이 확인할 점).

    제목의 증명 문서 이름 + 본문 특징(이름표 칸, 맺음말, 발급일 줄) 두 가지 이상 + 본문의 회사 이름 (config.toml의 proof_rules).
    제목이 증명 문서가 아니면 (None, ""), 제목은 증명 문서인데 나머지가 모자라면 (None, 판단 불가).
    """
    settings = rules.proof_rules
    title = next((compact(block.text) for block in blocks if block.text), "")
    if has_any_word(title, settings.negative_title_words):
        return None, ""
    if has_any_word(title, settings.performance_title_words):
        kind = PERFORMANCE_PROOF
    elif has_any_word(title, settings.certification_title_words):
        kind = CERTIFICATION_PROOF
    else:
        return None, ""
    labels = {
        **labels_to_fields(rules.performance.certificate_labels.model_dump()),
        **labels_to_fields(rules.certification.labels.model_dump()),
    }
    signals = [
        len(find_labeled_values(blocks, labels)) >= settings.min_labeled_fields,
        any(compact(phrase) in compact(block.text) for block in blocks for phrase in settings.closing_phrases),
        any(block.kind != "cell" and STANDALONE_DATE_PATTERN.match(block.text) for block in blocks),
    ]
    has_company_name = any(compact(rules.company.name) in compact(block.text) for block in blocks)
    if sum(signals) >= settings.min_body_signals and has_company_name:
        return kind, ""
    return None, PROOF_SHAPE_MISSING


def spreadsheet_kind(blocks: list[Block], rules: Rules) -> str | None:
    """엑셀 시트의 첫 행 머리글로 회사 자료 엑셀의 종류를 정한다. 모르면 None.

    사업명 + 다른 실적 머리글 → 실적 정리, 회차 + 시간 → 커리큘럼, 기준(월) + 수치·인원 → 인력 현황.
    """
    headers = {
        compact(PARENTHESES_PATTERN.sub("", block.text))
        for block in blocks if block.location.sheet is not None and block.location.row == 0 and block.text
    }

    def fields_of(labels_by_field: dict[str, list[str]]) -> set[str]:
        """머리글 가운데 아는 항목들."""
        field_by_label = labels_to_fields(labels_by_field)
        return {field_by_label[header] for header in headers if header in field_by_label}

    performance_fields = fields_of(rules.performance.table_columns.model_dump())
    if "title" in performance_fields and len(performance_fields) >= 2:
        return PERFORMANCE_SUMMARY
    if {"session", "hours"} <= fields_of(rules.curriculum.table_columns.model_dump()):
        return CURRICULUM_DOCUMENT
    if {"as_of", "value"} <= fields_of(rules.company_figures.table_columns.model_dump()):
        return STAFF_LIST
    return None


# ---------------------------------------------------------------- 입력 목록

def list_local_files(source_dir: Path) -> list[Path]:
    """자료 폴더 안의 파일을 이름순으로 모은다. 숨김 파일, Office 잠금 파일(~$), 수집기 보조 파일(공고정보.txt, *.part)은 뺀다."""
    files = [
        file for file in source_dir.rglob("*")
        if file.is_file()
        and not file.name.startswith((".", "~$"))
        and file.name != "공고정보.txt"
        and not file.name.endswith(".part")
    ]
    return sorted(files, key=lambda file: relative_name(file, source_dir))


def relative_name(file: Path, source_dir: Path) -> str:
    """자료 폴더 기준 상대 경로를 '/'로 이어 붙이고, 한글을 완성형(NFC)으로 통일한다.

    macOS에서 넘어온 파일은 한글 자모가 분리(NFD)되어 있어, 통일하지 않으면 같은 이름이 다르게 보인다.
    """
    return unicodedata.normalize("NFC", file.relative_to(source_dir).as_posix())


def detect_format(file: Path) -> str:
    """확장자로 파일 형식을 정한다. 모르는 확장자는 "unknown"."""
    return EXTENSION_TO_FORMAT.get(file.suffix.lower(), "unknown")


def file_hash(file: Path) -> str:
    """파일 내용의 SHA-256 해시를 구한다. 같은 내용이면 이름이 달라도 같은 값이 나온다."""
    return hashlib.sha256(file.read_bytes()).hexdigest()


# ---------------------------------------------------------------- 저장·읽기

def save_document(store_dir: Path, document: Document) -> None:
    """추출 결과를 store/docs/<file_id>.json으로 저장한다."""
    document_path = store_dir / DOCS_DIR / f"{document.file.file_id}.json"
    document_path.parent.mkdir(parents=True, exist_ok=True)
    write_model(document_path, document, exclude_defaults=True)


def save_manifest(store_dir: Path, entries: list[ManifestEntry]) -> None:
    """처리 결과 목록을 store/manifest.jsonl로 저장한다 (한 줄에 파일 하나)."""
    lines = [entry.model_dump_json(exclude_none=True) + "\n" for entry in entries]
    (store_dir / MANIFEST_FILE).write_text("".join(lines), encoding="utf-8")


def remove_stored_outputs(store_dir: Path, file_id: str) -> None:
    """파일 하나의 추출 결과가 store에 남아 있으면 지운다. (예: 나중에 대외비로 판정된 파일)"""
    (store_dir / DOCS_DIR / f"{file_id}.json").unlink(missing_ok=True)


def load_manifest(store_dir: Path) -> list[ManifestEntry]:
    """store/manifest.jsonl을 읽어 검증된 처리 결과 목록으로 돌려준다. 없으면 빈 목록, 모양이 틀리면 오류."""
    return read_lines(Path(store_dir) / MANIFEST_FILE, ManifestEntry)


def load_document(store_dir: Path, file_id: str) -> Document | None:
    """store/docs/<file_id>.json을 읽어 검증된 추출 결과로 돌려준다. 없으면 None."""
    return read_model(Path(store_dir) / DOCS_DIR / f"{file_id}.json", Document)


def load_documents_by_type(store_dir: Path | str, document_types: set[str]) -> list[Document]:
    """처리된 파일 가운데 문서 유형이 document_types에 드는 것의 추출 결과를 manifest 순서대로 읽는다.

    manifest에는 처리됨인데 추출 결과 파일이 없으면 store가 망가진 것이므로 오류를 낸다(조용히 빠지지 않게).
    """
    documents = []
    for entry in load_manifest(store_dir):
        if entry.status is not Status.PROCESSED or entry.file.document_type not in document_types:
            continue
        document = load_document(store_dir, entry.file.file_id)
        if document is None:
            raise FileNotFoundError(f"manifest에는 처리됨인데 추출 결과가 없음: {entry.file.original_name}")
        documents.append(document)
    return documents


# ---------------------------------------------------------------- 실행

def read_source_folder(
    source_dir: Path | str, store_dir: Path | str, rules: Rules | None = None, report: Reporter | None = None,
) -> list[ManifestEntry]:
    """자료 폴더의 모든 파일을 처리해 store 폴더에 저장하고, 파일별 처리 결과를 돌려준다.

    rules를 주지 않으면 기본 설정 파일(config.toml)의 규칙을 쓴다. report를 주면 파일마다 진행을 알린다.
    """
    source_dir = Path(source_dir).resolve()
    store_dir = Path(store_dir).resolve()
    if store_dir == source_dir or source_dir in store_dir.parents:
        raise ValueError("store 폴더를 원본 폴더 안에 둘 수 없습니다 (원본 폴더에는 쓰지 않음).")
    rules = rules or load_rules()
    named_files = [(file, relative_name(file, source_dir)) for file in list_local_files(source_dir)]
    return read_named_files(named_files, store_dir, rules, lambda name: source_role_of(name, rules), report)


READ_VERSION = 1   # 추출기나 처리 코드를 바꾸면 올린다 (저장된 추출 결과를 모두 다시 만들게)
# 파일 처리(역할·대외비·문서 유형·개인정보)에 쓰는 설정. 이것이 바뀌면 다시 처리한다 (판정·LLM 설정이 바뀐 것은 상관없음)
READ_SECTIONS = {"input_folders", "company", "proof_rules", "confidential", "personal_info", "document_types",
                   "bid_results", "certification", "company_figures", "curriculum", "performance", "staff"}


def read_rules_key(rules: Rules) -> str:
    """추출기 판과 파일 처리 규칙의 해시."""
    settings = rules.model_dump_json(include=READ_SECTIONS)
    return hashlib.sha256(f"{READ_VERSION}|{settings}".encode("utf-8")).hexdigest()[:16]


def reusable_entry(previous: ManifestEntry | None, file: Path, key: str, store_dir: Path) -> bool:
    """이전 처리 결과를 그대로 써도 되는지: 처리됨이고, 크기·수정 시각·처리 규칙이 같고, 추출 결과 파일이 있음."""
    if previous is None or previous.status is not Status.PROCESSED or previous.read_key != key:
        return False
    status = file.stat()
    return (previous.file.size_bytes == status.st_size and previous.file.modified_ns == status.st_mtime_ns
            and (store_dir / DOCS_DIR / f"{previous.file.file_id}.json").exists())


def read_named_files(
    named_files: list[tuple[Path, str]], store_dir: Path | str, rules: Rules,
    role_of: Callable[[str], str | None], report: Reporter | None = None, read_targets: bool = False,
    extract_cache: Path | None = None,
) -> list[ManifestEntry]:
    """(파일, 원본 이름)들을 처리해 store에 저장하고 manifest를 쓴다. role_of는 원본 이름 → 입력 역할 키.

    extract_cache를 주면 추출 결과를 파일 내용(해시)과 추출기 판으로 그 폴더에 저장해 두고 다시 쓴다
    (분석 기록마다 store가 따로라, 같은 공고를 다시 분석해도 다시 추출하지 않게).

    환경세팅(자료 폴더)과 실행(공고 묶음)이 같이 쓴다. 처리 방법은 process_file 하나뿐이다.
    read_targets가 False면(환경세팅) 검토할 공고는 "실행 입력"으로 기록만 한다.
    """
    store_dir = Path(store_dir)
    store_dir.mkdir(parents=True, exist_ok=True)
    key = read_rules_key(rules)
    try:
        previous_entries = load_manifest(store_dir)
    except ValidationError:   # 스키마가 바뀌기 전의 처리 결과: 다시 쓰지 않고 모든 파일을 다시 처리한다
        previous_entries = []
    previous_by_name = {entry.file.original_name: entry for entry in previous_entries}
    first_name_by_file_id: dict[str, str] = {}   # 중복 확인용: 파일 해시 → 먼저 처리된 원본 이름
    entries, reused = [], 0   # reused: 이전 처리 결과나 저장된 추출 결과를 쓴 파일 수
    for number, (file, name) in enumerate(named_files, start=1):
        previous = previous_by_name.get(name)
        if reusable_entry(previous, file, key, store_dir) and previous.file.file_id not in first_name_by_file_id:
            first_name_by_file_id[previous.file.file_id] = name
            entries.append(previous)
            reused += 1
            continue
        if report:
            report.step(READ_FILES, number, len(named_files), name, f"파일 읽는 중: {name}")
        entry = process_file(file, name, role_of(name), store_dir, rules, first_name_by_file_id, read_targets,
                             extract_cache)
        reused += entry.extract_reused
        entries.append(entry.model_copy(update={"read_key": key}))
    save_manifest(store_dir, entries)
    if report:
        processed = sum(entry.status is Status.PROCESSED for entry in entries)
        report.done(READ_FILES, f"파일 {len(entries)}개 가운데 {processed}개 읽음 "
                                f"(바뀌지 않아 저장된 결과를 쓴 파일 {reused}개)",
                    State.CACHED if processed and reused == processed else State.DONE)
    return entries


def extract_blocks(file: Path, file_id: str, extractor: Callable[[Path], list[Block]],
                   extract_cache: Path | None) -> tuple[list[Block], bool]:
    """파일의 블록과, 저장된 추출 결과를 썼는지. extract_cache에 같은 내용·같은 추출기 판의 결과가 있으면 그것을,
    없으면 추출해 저장한다."""
    if extract_cache is None:
        return extractor(file), False
    path = extract_cache / f"{file_id}_{READ_VERSION}.json"
    cached = read_model(path, Items[Block])
    if cached is not None:
        return cached.items, True
    blocks = extractor(file)
    write_model(path, Items[Block](items=blocks), exclude_defaults=True)
    return blocks, False


def process_file(
    file: Path, name: str, role: str | None, store_dir: Path, rules: Rules, first_name_by_file_id: dict[str, str],
    read_targets: bool = False, extract_cache: Path | None = None,
) -> ManifestEntry:
    """파일 하나를 처리한다: 역할 확인 → 중복 확인 → 추출(메모리 안에서만) → 규칙 적용 → 저장.

    다섯 입력 폴더 밖의 파일은 "역할 없음"으로 기록하고 읽지 않는다 (내용 해시도 구하지 않아 file_id가 빈칸).
    문서 유형은 추출한 뒤 역할과 본문으로 정한다 (원본 증빙 판정에 본문이 필요하므로).
    store에는 "추출에 성공했고 대외비가 아닌 파일"만 저장한다.
    - 대외비: 저장하지 않고, 이전 실행에서 남은 결과가 있으면 지운다.
    - 미지원·오류: 추출 결과가 없으므로 저장하지 않는다.
    """
    skipped = role is None or (role == TARGET_NOTICES and not read_targets)
    file_id = "" if skipped else file_hash(file)   # 읽지 않을 파일은 내용도 읽지 않는다 (공유 드라이브에서 내려받지 않게)
    file_format = detect_format(file)
    record = FileRecord(
        file_id=file_id,
        original_name=name,
        original_path=str(file),
        file_format=file_format,
        source_role=role or "",
        document_type=guess_document_type(name, rules),   # 추출에 실패한 파일의 기록용. 성공하면 본문으로 다시 정한다
        size_bytes=file.stat().st_size,
        modified_ns=file.stat().st_mtime_ns,
    )
    if role is None:
        return ManifestEntry(file=record, status=Status.NO_ROLE, reason="다섯 입력 폴더(config의 input_folders) 밖이라 읽지 않음")
    if role == TARGET_NOTICES and not read_targets:
        return ManifestEntry(file=record, status=Status.RUN_INPUT, reason="검토할 공고는 실행 때 묶음마다 읽음")

    # 같은 내용이 이미 처리됐으면 다시 처리하지 않는다.
    if file_id in first_name_by_file_id:
        return ManifestEntry(
            file=record, status=Status.DUPLICATE, reason="같은 내용의 파일이 이미 있음",
            duplicate_of=first_name_by_file_id[file_id],
        )
    first_name_by_file_id[file_id] = name

    # 추출: 결과는 아직 저장하지 않고 메모리에만 둔다.
    blocks: list[Block] = []
    extract_reused = False
    failure: ManifestEntry | None = None
    extractor = EXTRACTORS.get(file_format)
    if extractor is None:
        reason = (GOOGLE_DOCUMENT_REASON if file.suffix.lower() in GOOGLE_DOCUMENT_EXTENSIONS
                  else f"아직 지원하지 않는 형식: {file_format}")
        failure = ManifestEntry(file=record, status=Status.UNSUPPORTED, reason=reason)
    else:
        try:
            blocks, extract_reused = extract_blocks(file, file_id, extractor, extract_cache)
        except Exception as error:  # 한 파일의 실패가 전체를 멈추지 않게 한다
            failure = ManifestEntry(file=record, status=Status.ERROR, reason=f"{type(error).__name__}: {error}")

    # 규칙 적용 1: 대외비면 저장하지 않는다. 글자를 못 읽은 파일도 파일명으로는 판정한다.
    confidential_reason = find_confidential_reason(name, blocks, rules)
    if confidential_reason:
        remove_stored_outputs(store_dir, file_id)
        return ManifestEntry(file=record, status=Status.EXCLUDED, reason=confidential_reason)
    if failure:
        return failure

    # 규칙 적용 2: 역할과 본문으로 문서 유형을 정한다 (원본 증빙 판정 포함).
    document_type, note = classify_document(role, name, blocks, file_format, rules)
    record = record.model_copy(update={"document_type": document_type, "classification_note": note})

    # 규칙 적용 3: 개인정보 자리를 표시한다(가리지 않음).
    blocks = mark_personal_info(blocks, rules)

    # 저장: 추출 결과 (원본은 자료 폴더·기록의 upload에 있으므로 사본을 만들지 않는다).
    save_document(store_dir, Document(file=record, blocks=blocks))
    return ManifestEntry(
        file=record,
        status=Status.PROCESSED,
        extract_reused=extract_reused,
        block_count=len(blocks),
        personal_info_count=sum(len(block.personal_info) for block in blocks),
    )
