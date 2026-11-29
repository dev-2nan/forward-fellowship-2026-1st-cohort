"""수집·적재: 입력 목록 → 중복 확인 → 형식 판별 → 추출 → 규칙 적용 → 저장.

공개 함수
- ingest(source_dir, store_dir, rules): 폴더의 파일을 처리하고 manifest 항목 목록을 돌려준다.
- load_manifest(store_dir), load_document(store_dir, file_id), load_documents_by_type(store_dir, document_types):
  저장된 결과 읽기 (2단계에서 사용).

원본 폴더(source_dir)에는 아무것도 쓰지 않는다.
"""
from __future__ import annotations

import hashlib
import shutil
import unicodedata
from pathlib import Path

from .extractors import EXTRACTORS
from .records import Block, Document, FileRecord, ManifestEntry, Status
from .rules import (
    Rules,
    classify_document,
    find_confidential_reason,
    guess_document_type,
    load_rules,
    mark_personal_info,
    source_role_of,
)

RAW_DIR = "raw"                 # 원본 사본을 두는 폴더
DOCS_DIR = "docs"               # 추출 결과를 두는 폴더
MANIFEST_FILE = "manifest.jsonl"

# 확장자 → 형식. 여기에 없는 확장자는 "unknown"(미지원)으로 기록된다.
# 확장자와 실제 내용이 다르면 추출기가 파일을 열지 못해 "오류"로 기록되므로 조용히 넘어가지 않는다.
EXTENSION_TO_FORMAT = {
    ".txt": "txt",
    ".docx": "docx",
    ".xlsx": "xlsx",
    ".hwpx": "hwpx",
    ".hwp": "hwp",
    ".pdf": "pdf",
}


# ---------------------------------------------------------------- 입력 목록

def list_local_files(source_dir: Path) -> list[Path]:
    """자료 폴더 안의 파일을 이름순으로 모은다. 숨김 파일과 Office 잠금 파일(~$)은 뺀다."""
    files = [
        file for file in source_dir.rglob("*")
        if file.is_file() and not file.name.startswith((".", "~$"))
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
    document_path.write_text(document.model_dump_json(indent=1, exclude_defaults=True), encoding="utf-8")


def save_manifest(store_dir: Path, entries: list[ManifestEntry]) -> None:
    """처리 결과 목록을 store/manifest.jsonl로 저장한다 (한 줄에 파일 하나)."""
    lines = [entry.model_dump_json(exclude_none=True) + "\n" for entry in entries]
    (store_dir / MANIFEST_FILE).write_text("".join(lines), encoding="utf-8")


def remove_stored_outputs(store_dir: Path, file_id: str) -> None:
    """파일 하나의 원본 사본과 추출 결과가 store에 남아 있으면 지운다. (예: 나중에 대외비로 판정된 파일)"""
    for raw_copy in (store_dir / RAW_DIR).glob(f"{file_id}.*"):
        raw_copy.unlink()
    (store_dir / DOCS_DIR / f"{file_id}.json").unlink(missing_ok=True)


def load_manifest(store_dir: Path) -> list[ManifestEntry]:
    """store/manifest.jsonl을 읽어 검증된 처리 결과 목록으로 돌려준다. 없으면 빈 목록."""
    manifest_path = Path(store_dir) / MANIFEST_FILE
    if not manifest_path.exists():
        return []
    lines = manifest_path.read_text(encoding="utf-8").splitlines()
    return [ManifestEntry.model_validate_json(line) for line in lines if line]


def load_document(store_dir: Path, file_id: str) -> Document | None:
    """store/docs/<file_id>.json을 읽어 검증된 추출 결과로 돌려준다. 없으면 None."""
    document_path = Path(store_dir) / DOCS_DIR / f"{file_id}.json"
    if not document_path.exists():
        return None
    return Document.model_validate_json(document_path.read_text(encoding="utf-8"))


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

def ingest(source_dir: Path | str, store_dir: Path | str, rules: Rules | None = None) -> list[ManifestEntry]:
    """자료 폴더의 모든 파일을 처리해 store 폴더에 저장하고, 파일별 처리 결과를 돌려준다.

    rules를 주지 않으면 기본 설정 파일(config.toml)의 규칙을 쓴다.
    """
    source_dir = Path(source_dir).resolve()
    store_dir = Path(store_dir).resolve()
    if store_dir == source_dir or source_dir in store_dir.parents:
        raise ValueError("store 폴더를 원본 폴더 안에 둘 수 없습니다 (원본 폴더에는 쓰지 않음).")
    rules = rules or load_rules()

    (store_dir / RAW_DIR).mkdir(parents=True, exist_ok=True)
    first_name_by_file_id: dict[str, str] = {}   # 중복 확인용: 파일 해시 → 먼저 처리된 원본 이름
    entries = [
        process_file(file, source_dir, store_dir, rules, first_name_by_file_id)
        for file in list_local_files(source_dir)
    ]
    save_manifest(store_dir, entries)
    return entries


def process_file(
    file: Path, source_dir: Path, store_dir: Path, rules: Rules, first_name_by_file_id: dict[str, str]
) -> ManifestEntry:
    """파일 하나를 처리한다: 역할 확인 → 중복 확인 → 추출(메모리 안에서만) → 규칙 적용 → 저장.

    다섯 입력 폴더 밖의 파일은 "역할 없음"으로 기록하고 읽지 않는다.
    문서 유형은 추출한 뒤 역할과 본문으로 정한다 (원본 증빙 판정에 본문이 필요하므로).
    store에는 "추출에 성공했고 대외비가 아닌 파일"만 저장한다.
    - 대외비: 저장하지 않고, 이전 실행에서 남은 결과가 있으면 지운다.
    - 미지원·오류: 대외비인지 글자로 확인할 수 없으므로 원본 사본도 만들지 않는다.
    """
    name = relative_name(file, source_dir)
    file_id = file_hash(file)
    file_format = detect_format(file)
    role = source_role_of(name, rules)
    record = FileRecord(
        file_id=file_id,
        original_name=name,
        original_path=str(file),
        file_format=file_format,
        source_role=role or "",
        document_type=guess_document_type(name, rules),   # 추출에 실패한 파일의 기록용. 성공하면 본문으로 다시 정한다
        size_bytes=file.stat().st_size,
    )
    if role is None:
        return ManifestEntry(file=record, status=Status.NO_ROLE, reason="다섯 입력 폴더(config의 input_folders) 밖이라 읽지 않음")

    # 같은 내용이 이미 처리됐으면 다시 처리하지 않는다.
    if file_id in first_name_by_file_id:
        return ManifestEntry(
            file=record, status=Status.DUPLICATE, reason="같은 내용의 파일이 이미 있음",
            duplicate_of=first_name_by_file_id[file_id],
        )
    first_name_by_file_id[file_id] = name

    # 추출: 결과는 아직 저장하지 않고 메모리에만 둔다.
    blocks: list[Block] = []
    failure: ManifestEntry | None = None
    extractor = EXTRACTORS.get(file_format)
    if extractor is None:
        failure = ManifestEntry(file=record, status=Status.UNSUPPORTED, reason=f"아직 지원하지 않는 형식: {file_format}")
    else:
        try:
            blocks = extractor(file)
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

    # 저장: 원본 사본(영문 경로)과 추출 결과.
    stored_path = f"{RAW_DIR}/{file_id}{file.suffix.lower()}"
    raw_copy = store_dir / stored_path
    if not raw_copy.exists():
        shutil.copyfile(file, raw_copy)
    record = record.model_copy(update={"stored_path": stored_path})
    save_document(store_dir, Document(file=record, blocks=blocks))
    return ManifestEntry(
        file=record,
        status=Status.PROCESSED,
        block_count=len(blocks),
        personal_info_count=sum(len(block.personal_info) for block in blocks),
    )
