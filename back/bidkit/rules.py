"""추출 뒤, 저장 전에 적용하는 규칙: 대외비 판정, 개인정보 표시, 문서 유형 표시.

규칙의 내용(키워드, 패턴)은 config.toml에 두고, 이 파일은 그 규칙을 적용하는 방법만 담는다.
config.toml 전체를 읽고 검증하는 일(load_rules)도 여기서 한다. 2단계에서 쓰는 설정(증명 문서, 실적 이름표)도 포함된다.
- 대외비: 파일 경로나 문서 앞부분에 키워드가 있으면 제외한다.
- 개인정보: 가리지 않고 블록마다 위치만 표시한다. 가리기(mask_personal_info)는 밖으로 나가는 지점에서 쓴다.
- 문서 유형: 파일 경로의 키워드로 정한다.
키워드 분류(first_keyword_match)는 문서 유형 표시와 2단계 카드 만들기가 같이 쓴다.
이름표가 붙은 값 찾기, 개인정보 가리기, 비교용 글자(compact)는 bidkit/blocks.py에 있다.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

import tomllib
from pydantic import BaseModel, ConfigDict

from .blocks import (
    PARENTHESES_PATTERN,
    STANDALONE_DATE_PATTERN,
    LabeledSpan,
    compact,
    find_labeled_spans,
    find_labeled_values,
    labels_to_fields,
)
from .records import Block, PersonalInfo

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[1] / "config.toml"
UNCLASSIFIED = "미분류"

# 입력 폴더 역할 (config.toml의 input_folders 키). 코드에서는 이 키로만 역할을 부른다.
SAMPLE_NOTICES = "sample_notices"
COMPANY_RECORDS = "company_records"
PAST_PROPOSALS = "past_proposals"
PAST_RESULTS = "past_results"
TARGET_NOTICES = "target_notices"
# 문서 유형 이름 (역할과 본문으로 정한다). config.toml의 [[document_types]] name과 같은 글자여야 한다.
PERFORMANCE_PROOF = "실적증명서"
CERTIFICATION_PROOF = "인증·수상"
PERFORMANCE_SUMMARY = "실적 정리"
STAFF_LIST = "인력 현황"
CURRICULUM_DOCUMENT = "커리큘럼"
PAST_PROPOSAL = "지난 제안서"
EVALUATION_OPINION = "평가의견"
RESULT_NOTICE = "결과 통보"
NOTICE_PARTS = ("입찰공고문", "제안요청서", "제출서식")   # 샘플 공고 폴더의 공고 종류
# config에 없는, 코드가 정하는 문서 유형
OTHER_DOCUMENT = "기타 문서"
NOTICE = "공고"                    # 샘플 공고 폴더에서 종류를 모르는 공고
TARGET_NOTICE = "검토할 공고"
PROOF_SHAPE_MISSING = "판단 불가: 제목은 증명 문서인데 본문이 원본 증빙 모양이 아님 (원본이면 사람이 확인해 정함)"
PROOF_NAME_ONLY = "판단 불가: 파일명만 증명 문서이고 제목·본문이 원본 증빙 모양이 아님 (원본이면 사람이 확인해 정함)"


# ---------------------------------------------------------------- 설정

class Settings(BaseModel):
    """설정 공통 부모. 설정 파일에 모르는 항목이 있으면 오류를 낸다(오타를 바로 알 수 있게)."""
    model_config = ConfigDict(extra="forbid")


class ConfidentialRules(Settings):
    """대외비 판정 규칙."""
    keywords: list[str]
    check_first_blocks: int


class PersonalInfoRules(Settings):
    """개인정보 표시 규칙."""
    labels: dict[str, list[str]]     # 종류 → 표의 항목 이름들
    patterns: dict[str, str]         # 종류 → 정규식


class DocumentTypeRule(Settings):
    """문서 유형 하나와 그 유형으로 볼 파일 경로 키워드."""
    name: str
    keywords: list[str]


class TableColumns(Settings):
    """실적 표(엑셀 시트, 문서 안의 표)의 항목별 머리글 이름들. 기간은 period, start·end, year 가운데 있는 것을 쓴다."""
    client: list[str] = []
    title: list[str] = []
    period: list[str] = []
    start: list[str] = []
    end: list[str] = []
    year: list[str] = []
    amount: list[str] = []
    participants: list[str] = []
    content: list[str] = []
    note: list[str] = []


class CertificateLabels(Settings):
    """실적증명서 표의 항목별 이름들."""
    client: list[str] = []
    title: list[str] = []
    period: list[str] = []
    amount: list[str] = []
    participants: list[str] = []
    content: list[str] = []
    note: list[str] = []


class VatKeywords(Settings):
    """금액 옆의 부가가치세 표기."""
    included: list[str] = []
    excluded: list[str] = []
    exempt: list[str] = []


class PerformanceRules(Settings):
    """실적 후보를 뽑을 때 쓰는 이름표."""
    table_document_types: list[str]
    source_priority: list[str]       # 증명 문서 다음으로 값을 채택하는 문서 유형 순서
    table_columns: TableColumns
    certificate_labels: CertificateLabels
    amount_units: dict[str, int]     # 단위 → 원으로 바꿀 때 곱하는 수
    vat_keywords: VatKeywords


class CertificationLabels(Settings):
    """인증·수상 원문의 항목별 이름들."""
    name: list[str] = []
    holder: list[str] = []
    scope: list[str] = []
    rank: list[str] = []
    first_certified: list[str] = []
    issued: list[str] = []
    validity: list[str] = []
    issuer: list[str] = []


class CertificationHistoryRules(Settings):
    """연혁 표에서 인증·수상 기록을 찾는 규칙 (코드가 먼저 읽고, LLM 결과가 저장돼 있으면 그것을 씀)."""
    document_types: list[str]
    min_date_rows: int               # 날짜 칸(몇 번째 열이든)이 있는 행이 이만큼 있으면 연혁 표로 본다
    kind_keywords: dict[str, list[str]]   # 기록 종류 → 칸 글자의 말 (위의 종류부터)


class CertificationRules(Settings):
    """인증·수상 카드를 만들 때 쓰는 이름표."""
    award_ranks: list[str]           # 상장 등급 단어
    kinds: dict[str, list[str]]      # 종류 → 제목·파일명 키워드
    history: CertificationHistoryRules
    labels: CertificationLabels


class LLMRules(Settings):
    """LLM 설정."""
    provider: Literal["api", "claude_code"]
    max_tokens: int
    max_chars_per_call: int          # 한 번에 보낼 글자 상한 (넘으면 나눠 부름)
    claude_code_command: str         # claude_code 제공자가 부를 명령
    models: dict[str, str]           # 작업 → 모델 (history, requirements, proposals, judgment)


class BidResultLabels(Settings):
    """결과 통보·평가의견의 "항목: 값" 줄 항목 이름들."""
    notice_date: list[str] = []
    subject: list[str] = []
    evaluation_result: list[str] = []


class BidResultRules(Settings):
    """과거 입찰 결과를 정리할 때 쓰는 이름표."""
    notice_document_types: list[str]
    evaluation_document_types: list[str]
    opinion_table_headers: list[str]
    outcome_keywords: dict[str, list[str]]   # 결과 → 본문 표현 (위의 것을 먼저 봄)
    labels: BidResultLabels


class DocumentDateRules(Settings):
    """문서 기준일을 찾는 규칙."""
    cover_blocks: int                # 앞부분으로 볼 문단·줄 수 (표지의 날짜)
    keywords: list[str]              # 이 말이 있는 줄의 날짜를 기준일로 본다 (예: 개정)


class FigureTableColumns(Settings):
    """회사 수치 표의 머리글 이름들."""
    item: list[str] = []
    value: list[str] = []
    as_of: list[str] = []


class CompanyFigureRules(Settings):
    """회사 수치를 읽을 때 쓰는 이름표."""
    document_types: list[str]
    # 항목 → 그 항목의 증빙 문서 유형. 증빙 문서가 없으면 최신 날짜의 지난 제안서 값을 쓴다 (신용평가등급, 매출액, 자본금)
    proposal_trusted_items: dict[str, list[str]]
    min_known_labels: int            # 공고·제안서에서 아는 항목 이름이 이만큼 있는 항목 표는 회사 정보 표 (모르는 이름도 새 항목으로 읽음)
    items: dict[str, list[str]]      # 항목 → "항목 → 값" 칸의 이름들
    table_columns: FigureTableColumns


class CurriculumColumns(Settings):
    """커리큘럼 표의 머리글 이름들."""
    session: list[str] = []
    topic: list[str] = []
    content: list[str] = []
    hours: list[str] = []


class CurriculumRules(Settings):
    """커리큘럼 카드를 만들 때 쓰는 이름표."""
    document_types: list[str]
    table_columns: CurriculumColumns


class StaffLabels(Settings):
    """인력의 항목별 이름들 (이력서의 "항목 → 값" 칸, 제안서 인력 표의 머리글에 같이 쓴다)."""
    name: list[str] = []
    affiliation: list[str] = []
    position: list[str] = []
    specialty: list[str] = []
    career: list[str] = []
    education: list[str] = []
    lecture_career: list[str] = []
    employment: list[str] = []


class StaffRules(Settings):
    """인력 카드를 만들 때 쓰는 이름표."""
    document_types: list[str]
    name_line_labels: list[str]      # "이력서: 길태오"처럼 이름이 붙은 줄의 항목 이름
    title_words: list[str]           # "표하람 이력서"처럼 제목에서 빼면 이름이 남는 말
    labels: StaffLabels


class InputFolders(Settings):
    """입력 폴더 역할 키 → 자료 폴더 바로 아래의 폴더 이름."""
    sample_notices: str
    company_records: str
    past_proposals: str
    past_results: str
    target_notices: str


class CompanyRules(Settings):
    """회사 정보."""
    name: str


class ProofRules(Settings):
    """회사 자료 안의 원본 증빙 판정 규칙."""
    proof_folders: dict[str, str]     # 회사 자료 바로 아래 폴더 이름 → 원본 증빙 종류. 이 폴더의 파일은 판정 없이 원본 증빙
    performance_title_words: list[str]
    certification_title_words: list[str]
    negative_title_words: list[str]
    closing_phrases: list[str]
    min_labeled_fields: int
    min_body_signals: int


class GradeRules(Settings):
    """근거 등급을 정할 문서 유형들 (① 원본 증빙은 proof_documents)."""
    summary_document_types: list[str]     # ② 엑셀 정리
    proposal_document_types: list[str]    # ③ 지난 제안서


class OutlineRules(Settings):
    """공고 구조(항목 나무, 숫자 조건) 규칙."""
    units: list[str]
    comparators: list[str]
    requirement_words: list[str]
    requirement_column_words: list[str]
    response_column_words: list[str]
    toc_words: list[str]              # 목차 제목 말 (이 말로 시작하는 짧은 줄 아래, 끝이 쪽 번호인 줄들이 목차)
    running_line_min_pages: int       # 이만큼 많은 쪽의 맨 위·맨 아래에 되풀이되는 줄은 머리말·꼬리말


class TableRules(Settings):
    """표 모양 판별 규칙 (목록 / 항목 / 배치 / 서식 / 제목)."""
    shape_document_types: list[str]   # 표 모양을 보고 읽는 방법을 고르는 문서 유형 (공고, 지난 제안서)
    heading_max_length: int           # 제목 표: 한 줄 표의 글자 칸 1~2개가 이 길이 이하
    header_max_length: int            # 머리글·이름 칸의 최대 길이
    box_min_length: int               # 두 열 이하 표의 첫 행에 이보다 긴 글이 있으면 글 상자 (배치 표)
    layout_min_rows: int              # 행이 이만큼 이상이고 ...
    layout_max_outside_paragraphs: int   # ... 표 밖 문단이 이 이하면 문서 전체가 표 안 (배치 표)
    form_min_empty: float             # 빈 칸 비율이 이 이상이면 서식 표 (번호 칸이 많은 일정표는 뺌)
    pair_min_label_share: float       # 항목 표: 이름 칸처럼 보이는 행의 비율
    pair_header_words: list[str]      # 두 열 항목 표의 첫 행 칸이 이 말로 끝나면 머리글 행 (예: "항목 | 내용")


class CoverageRules(Settings):
    """읽힘 보고서 규칙."""
    expected: dict[str, list[str]]   # 카드 묶음 → 절 이름에 이 말이 있으면 그 묶음의 카드가 나와야 함


class NoticeGroupRules(Settings):
    """공고 묶음 규칙."""
    format_priority: list[str]   # 같은 묶음에 이름이 같은 파일이 여러 형식으로 있으면 이 순서로 하나만 읽는다


class RequirementRules(Settings):
    """⑥ 진입 요구 조건 규칙 (공고 구조의 항목을 요구 종류로 나누기)."""
    notice_document_types: list[str]          # 요구를 읽을 공고 문서 유형 (샘플 공고)
    proposal_document_types: list[str]        # 대응 사례를 읽을 문서 유형 (지난 제안서)
    heading_max_length: int                   # 아래 항목이 있고 글자가 이보다 짧으면 제목일 뿐이라 카드로 만들지 않는다
    excluded_category: str                    # 이 종류의 항목은 카드로 만들지 않는다 (문의처, 목차 등)
    mention_skip_prefixes: list[str]          # 지난 제안서에서 이 말로 시작하는 요구 언급은 뺀다 (예: "출처: … 과업지시서")
    categories: dict[str, list[str]]          # 요구 종류 → 위 단계 제목의 키워드 (위에서부터 먼저 본다)
    subjects: dict[str, list[str]]            # 무엇에 대한 요구인지 → 항목 글자의 키워드


class Rules(Settings):
    """config.toml 전체."""
    input_folders: InputFolders
    company: CompanyRules
    proof_rules: ProofRules
    confidential: ConfidentialRules
    personal_info: PersonalInfoRules
    document_types: list[DocumentTypeRule]
    proof_documents: dict[str, list[str]]
    grades: GradeRules   # 카드 종류 → 증명 문서로 보는 문서 유형들
    performance: PerformanceRules
    certification: CertificationRules
    bid_results: BidResultRules
    document_dates: DocumentDateRules
    company_figures: CompanyFigureRules
    curriculum: CurriculumRules
    staff: StaffRules
    llm: LLMRules
    outline: OutlineRules
    tables: TableRules
    notice_groups: NoticeGroupRules
    coverage: CoverageRules
    requirements: RequirementRules


def load_rules(config_path: Path = DEFAULT_CONFIG_PATH) -> Rules:
    """설정 파일을 읽어 검증된 규칙으로 돌려준다. 형식이 틀리면 오류를 낸다."""
    with open(config_path, "rb") as config_file:
        return Rules.model_validate(tomllib.load(config_file))


# ---------------------------------------------------------------- 대외비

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


# ---------------------------------------------------------------- 개인정보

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


# ---------------------------------------------------------------- 키워드로 분류하기

def first_keyword_match(text: str, keywords_by_name: dict[str, list[str]]) -> str | None:
    """글자에 키워드가 들어 있는 첫 이름을 돌려준다. 띄어쓰기·대소문자는 무시한다. 없으면 None.

    keywords_by_name의 순서가 우선순위다 (위의 것을 먼저 본다).
    문서 유형(파일 경로), 인증·수상 종류(제목, 파일명)를 정할 때 같이 쓴다.
    """
    compact_text = compact(text)
    for name, keywords in keywords_by_name.items():
        if any(compact(keyword) in compact_text for keyword in keywords):
            return name
    return None


# ---------------------------------------------------------------- 문서 유형

def guess_document_type(file_name: str, rules: Rules) -> str:
    """파일 경로의 키워드로 문서 유형을 정한다. 위의 규칙부터 보고, 맞는 것이 없으면 "미분류"."""
    keywords_by_type = {rule.name: rule.keywords for rule in rules.document_types}
    return first_keyword_match(file_name, keywords_by_type) or UNCLASSIFIED


# ---------------------------------------------------------------- 입력 역할과 문서 유형

def source_role_of(relative_name: str, rules: Rules) -> str | None:
    """파일의 입력 역할 키. 자료 폴더 바로 아래 폴더가 input_folders의 어느 폴더인지로 정한다. 아니면 None."""
    top_folder = relative_name.split("/", 1)[0] if "/" in relative_name else None
    for role, folder in rules.input_folders.model_dump().items():
        if top_folder is not None and compact(top_folder) == compact(folder):
            return role
    return None


def known_document_types(rules: Rules) -> set[str]:
    """사람이 정할 수 있는 문서 유형 전체: 설정의 문서 유형과 코드가 정하는 유형."""
    return {rule.name for rule in rules.document_types} | {OTHER_DOCUMENT, NOTICE, TARGET_NOTICE}


def classify_document(role: str, file_name: str, blocks: list[Block], file_format: str, rules: Rules) -> tuple[str, str]:
    """역할과 본문으로 문서 유형을 정한다. 돌려주는 값: (문서 유형, 사람이 확인할 점 또는 "").

    - 지난 제안서 폴더: 지난 제안서 / 검토할 공고 폴더: 검토할 공고
    - 지난 결과 폴더: 평가 항목 표가 있으면 평가의견, 없으면 파일명 키워드(평가의견/결과통보), 그것도 없으면 결과 통보
    - 참고 공고 폴더: 파일명 키워드로 공고 종류(입찰공고문, 제안요청서, 제출서식), 없으면 공고
    - 회사 자료 폴더: 엑셀은 머리글로(실적 정리, 인력 현황, 커리큘럼), 원본 증빙은 제목 + 본문 + 회사 이름으로,
      그 밖은 파일명 키워드로. 증명 문서처럼 보이지만 원본 모양이 아니면 기타 문서 + 판단 불가.
      원본 증빙 폴더(proof_rules.proof_folders)에 든 파일은 판정 없이 그 폴더의 원본 증빙 종류다.
    """
    if role == PAST_PROPOSALS:
        return PAST_PROPOSAL, ""
    if role == TARGET_NOTICES:
        return TARGET_NOTICE, ""
    if role == PAST_RESULTS:
        headers = {compact(header) for header in rules.bid_results.opinion_table_headers}
        if any(block.kind == "cell" and compact(block.text) in headers for block in blocks):
            return EVALUATION_OPINION, ""
        guessed = guess_document_type(file_name, rules)   # 표가 없는 평가의견도 있으므로 파일명을 본다
        return (guessed if guessed in (EVALUATION_OPINION, RESULT_NOTICE) else RESULT_NOTICE), ""
    if role == SAMPLE_NOTICES:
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


def proof_folder_kind(relative_name: str, rules: Rules) -> str | None:
    """회사 자료 바로 아래 폴더가 원본 증빙 폴더면 그 원본 증빙 종류. 예: "03_회사자료/실적증명/A.pdf" → 실적증명서."""
    parts = relative_name.split("/")
    if len(parts) < 3:   # 회사 자료 폴더 바로 아래의 파일
        return None
    folder = compact(parts[1])
    return next((kind for name, kind in rules.proof_rules.proof_folders.items() if compact(name) == folder), None)


def proof_document_kind(blocks: list[Block], rules: Rules) -> tuple[str | None, str]:
    """원본 증빙 문서인지 판정한다. 돌려주는 값: (실적증명서 / 인증·수상 / None, 사람이 확인할 점).

    제목의 증명 문서 이름 + 본문 특징(이름표 칸, 맺음말, 발급일 줄) 두 가지 이상 + 본문의 회사 이름 (config.toml의 proof_rules).
    제목이 증명 문서가 아니면 (None, ""), 제목은 증명 문서인데 나머지가 모자라면 (None, 판단 불가).
    """
    settings = rules.proof_rules
    title = next((compact(block.text) for block in blocks if block.text), "")
    if any(compact(word) in title for word in settings.negative_title_words):
        return None, ""
    if any(compact(word) in title for word in settings.performance_title_words):
        kind = PERFORMANCE_PROOF
    elif any(compact(word) in title for word in settings.certification_title_words):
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
