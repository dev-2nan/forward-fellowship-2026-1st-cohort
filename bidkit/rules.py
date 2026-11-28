"""추출 뒤, 저장 전에 적용하는 규칙: 대외비 판정, 개인정보 표시, 문서 유형 표시.

규칙의 내용(키워드, 패턴)은 config.toml에 두고, 이 파일은 그 규칙을 적용하는 방법만 담는다.
config.toml 전체를 읽고 검증하는 일(load_rules)도 여기서 한다. 2단계에서 쓰는 설정(증명 문서, 실적 이름표)도 포함된다.
- 대외비: 파일 경로나 문서 앞부분에 키워드가 있으면 제외한다.
- 개인정보: 가리지 않고 블록마다 위치만 표시한다. 가리기(mask_personal_info)는 밖으로 나가는 지점에서 쓴다.
- 문서 유형: 파일 경로의 키워드로 정한다.
이름표가 붙은 값 찾기(find_labeled_spans, find_labeled_values)와 키워드 분류(first_keyword_match)는
개인정보 표시와 2단계 카드 만들기가 같이 쓴다.
"""
from __future__ import annotations

import re
import tomllib
from pathlib import Path
from typing import NamedTuple

from pydantic import BaseModel, ConfigDict

from .records import Block, PersonalInfo

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[1] / "config.toml"
UNCLASSIFIED = "미분류"
# "항목: 값" 줄. 첫 콜론에서 나눈다 ("인증 규격: ISO 9001:2015" → 항목 "인증 규격", 값 "ISO 9001:2015").
LABELED_LINE_PATTERN = re.compile(r"^\s*([^:：]{1,30}?)\s*[:：]\s*(.+?)\s*$")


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


class CertificationRules(Settings):
    """인증·수상 카드를 만들 때 쓰는 이름표."""
    award_ranks: list[str]           # 상장 등급 단어
    kinds: dict[str, list[str]]      # 종류 → 제목·파일명 키워드
    labels: CertificationLabels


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
    human_input_items: list[str]     # 문서 값을 쓰지 않고 사람이 입력할 항목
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


class Rules(Settings):
    """config.toml 전체."""
    confidential: ConfidentialRules
    personal_info: PersonalInfoRules
    document_types: list[DocumentTypeRule]
    proof_documents: dict[str, list[str]]   # 카드 종류 → 증명 문서로 보는 문서 유형들
    performance: PerformanceRules
    certification: CertificationRules
    bid_results: BidResultRules
    document_dates: DocumentDateRules
    company_figures: CompanyFigureRules
    curriculum: CurriculumRules
    staff: StaffRules


def load_rules(config_path: Path = DEFAULT_CONFIG_PATH) -> Rules:
    """설정 파일을 읽어 검증된 규칙으로 돌려준다. 형식이 틀리면 오류를 낸다."""
    with open(config_path, "rb") as config_file:
        return Rules.model_validate(tomllib.load(config_file))


def compact(text: str) -> str:
    """비교용으로 띄어쓰기를 지우고 영문을 소문자로 바꾼다."""
    return "".join(text.split()).lower()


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


def mask_personal_info(block: Block) -> str:
    """블록 글자에서 개인정보 자리를 "[종류]"로 바꾼 글자를 돌려준다. 밖으로 내보낼 때 쓴다."""
    return mask_text(block.text, block.personal_info)


def mask_text(text: str, personal_info: list[PersonalInfo]) -> str:
    """글자에서 개인정보 자리를 "[종류]"로 바꾼다. 블록이든 카드의 근거 인용이든 같이 쓴다."""
    for info in sorted(personal_info, key=lambda info: info.start, reverse=True):
        text = text[: info.start] + f"[{info.kind}]" + text[info.end :]
    return text


# ---------------------------------------------------------------- 이름표가 붙은 값 찾기 (표 칸, "항목: 값" 줄)
# 개인정보 표시(1단계)와 카드 만들기(2단계)가 같이 쓴다.

class LabeledSpan(NamedTuple):
    """이름표가 붙은 값 하나의 자리: 블록 순번과, 그 블록 글자 안의 값 범위."""
    index: int                     # 블록 순번
    field: str                     # 항목 (예: 주소, title)
    start: int                     # 값의 시작 위치 (블록 글자 기준)
    end: int                       # 값의 끝 위치 (이 위치의 글자는 포함하지 않음)


def labels_to_fields(labels_by_field: dict[str, list[str]]) -> dict[str, str]:
    """설정의 "항목 → 이름 목록"을 비교용 "이름 → 항목"으로 뒤집는다. 이름은 compact()로 정리한다."""
    return {compact(label): field for field, labels in labels_by_field.items() for label in labels}


def find_labeled_spans(blocks: list[Block], field_by_label: dict[str, str]) -> list[LabeledSpan]:
    """이름표가 붙은 값의 자리를 모두 찾는다. 블록 순서대로 돌려준다.

    두 모양을 함께 본다.
    - 표: 항목 이름 칸의 바로 오른쪽 칸 (값 범위 = 칸 글자 전체)
    - 줄: "항목: 값" 모양의 줄·문단 (값 범위 = 첫 콜론 뒤의 글자)
    field_by_label은 labels_to_fields()로 만든 "비교용 이름 → 항목"이다.
    """
    spans = [
        LabeledSpan(index, field, 0, len(blocks[index].text))
        for index, field in find_labeled_cells(blocks, field_by_label).items()
    ]
    for index, block in enumerate(blocks):
        match = LABELED_LINE_PATTERN.match(block.text)
        if match and compact(match.group(1)) in field_by_label:
            spans.append(LabeledSpan(index, field_by_label[compact(match.group(1))], match.start(2), match.end(2)))
    return sorted(spans, key=lambda span: span.index)


def find_labeled_values(blocks: list[Block], field_by_label: dict[str, str]) -> dict[str, Block]:
    """항목마다 이름표가 붙은 값을 하나씩 찾는다. 돌려주는 값: 항목 → 값만 담은 블록 (위치는 원래 블록 그대로).

    같은 항목이 여러 번 나오면 문서에서 먼저 나온 것을 쓴다. 실적증명서·인증서처럼 문서 하나에서 항목마다
    값 하나를 읽을 때 쓴다.
    """
    values: dict[str, Block] = {}
    for span in find_labeled_spans(blocks, field_by_label):
        if span.field not in values:
            values[span.field] = value_part_block(blocks[span.index], span.start, span.end)
    return values


def value_part_block(block: Block, start: int, end: int) -> Block:
    """블록 글자의 일부(start~end)만 담은 블록을 만든다. 개인정보 표시도 그 범위에 맞게 옮긴다."""
    personal_info = []
    for info in block.personal_info:
        info_start, info_end = max(info.start, start) - start, min(info.end, end) - start
        if info_end > info_start:
            personal_info.append(info.model_copy(update={"start": info_start, "end": info_end}))
    return block.model_copy(update={"text": block.text[start:end], "personal_info": personal_info})


def table_cells_by_position(blocks: list[Block]) -> dict[tuple[int, int, int], int]:
    """문서 표의 셀 블록을 (표 번호, 행, 열) → 블록 순번으로 찾을 수 있게 모은다. 표가 아닌 블록은 뺀다."""
    return {
        (block.location.table, block.location.row, block.location.column): index
        for index, block in enumerate(blocks)
        if block.kind == "cell" and block.location.table is not None
    }


def find_labeled_cells(blocks: list[Block], field_by_label: dict[str, str]) -> dict[int, str]:
    """표에서 항목 이름 칸의 바로 오른쪽 칸을 찾는다. 돌려주는 값: 오른쪽 칸의 블록 순번 → 항목.

    같은 표·같은 행에서 오른쪽으로 가장 가까운 칸을 오른쪽 칸으로 본다. 추출기는 빈 칸도 블록으로 남기므로
    열 번호가 건너뛰는 것은 병합된 칸 때문이다 (예: 이름 칸이 열 5, 값 칸이 열 5~6을 합친 열 7).
    """
    index_by_position = table_cells_by_position(blocks)
    columns_by_row: dict[tuple[int, int], list[int]] = {}
    for table, row, column in index_by_position:
        columns_by_row.setdefault((table, row), []).append(column)
    labeled_cells = {}
    for (table, row, column), index in index_by_position.items():
        field = field_by_label.get(compact(blocks[index].text))
        right_columns = [other for other in columns_by_row[(table, row)] if other > column]
        if field and right_columns:
            labeled_cells[index_by_position[(table, row, min(right_columns))]] = field
    return labeled_cells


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
