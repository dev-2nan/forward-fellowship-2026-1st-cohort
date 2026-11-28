"""카드 만들기: 1단계 추출 결과(store/docs)를 읽어 근거가 붙은 카드를 만든다.

LLM 없이 config.toml의 이름표(머리글, 항목 이름, 키워드)로 읽고, 값마다 원래 블록의 위치와 글자를 근거로 붙인다.
맨 위 "공통" 부분(ID, 출처, 증명 문서, 문서 골라 읽기, 값 해석, 근거 붙은 값 만들기)을 모든 카드가 같이 쓴다.
이름표가 붙은 값은 rules.py의 공통 함수 find_labeled_values()로 찾는다: 표의 항목 이름 칸 오른쪽 칸, 또는 "항목: 값" 줄.
(1단계 개인정보 표시도 같은 함수를 쓴다.)

실적 후보 (2-A)
- 실적 표(실적 정리 엑셀의 시트, 지난 제안서의 수행 실적 표): 표마다 머리글 행을 찾고, 그 아래 행마다 후보 1건
- 실적증명서: 이름표가 붙은 값을 읽어 문서마다 후보 1건

인증·수상 카드: 원문(인증서, 인정서, 확인서, 상장) 하나가 카드 하나다.
- 종류는 제목(없으면 파일명)의 키워드로 정한다.
- 상장 등급은 등급 단어로 시작하는 줄, 이름표 없는 발급일은 날짜만 있는 줄에서 찾는다.

과거 입찰 결과 (참고 정보, 진입 판단 계산에는 쓰지 않음)
- 결과 통보: 날짜·제목("항목: 값" 줄), 선정/탈락(본문 표현, 없으면 파일명)
- 평가의견: 평가 결과 원문("항목: 값" 줄), "평가 항목 → 의견" 표
- 두 문서는 파일명의 마지막 "_" 뒤 사업 이름이 같으면 잇는다.

실적 카드 (2-B): 같은 실적으로 보는 기준 (모두 만족해야 합친다)
1. 사업명: 괄호 안 글자와 띄어쓰기를 빼고 같거나, 한쪽이 다른 쪽을 포함한다.
2. 고객: 둘 다 있으면 같아야 한다. 한쪽이 없으면(증명서 표에 발주처 칸이 없는 경우)
   사업명이 비슷한 다른 후보들의 고객이 하나로 정해질 때만 합친다. 여럿이면 합치지 않고 확인 필요로 남긴다.
3. 기간: 둘 다 있고 겹치지 않으면 다른 실적으로 본다(예: 같은 행사의 2024년, 2025년).
   단 한쪽이 증명 문서면 합치고 기간 불일치로 남긴다(원본 우선, Q02 통신대기업B).
항목 값은 원본 우선으로 하나 채택한다: 증명 문서 후보 → config의 source_priority 순서(실적 정리 → 지난 제안서).
채택하지 않은 값은 차이로 남기고, 같은 다른 값을 적은 출처들은 차이 하나로 묶는다.
등급은 출처에 증명 문서가 있으면 증명됨, 없으면 미증명이다.

공개 함수
- find_performance_candidates(store_dir, rules): store의 문서에서 실적 후보를 모두 뽑는다.
  후보를 만들지 못한 문서 목록도 함께 돌려준다(PerformanceScan).
- read_table_candidates(document, rules), read_certificate_candidates(document, rules)
- parse_period(text), parse_amount(text, rules, default_unit), parse_count(text)
- merge_performance_candidates(candidates, rules): 후보 목록 → 카드 목록
- build_performance_cards(store_dir, rules): store에서 후보를 뽑아 카드까지 만든다
- read_certification_card(document, rules), build_certification_cards(store_dir, rules): 인증·수상 카드
- build_bid_results(store_dir, rules), count_repeated_opinion_items(results): 과거 입찰 결과
- find_document_date(document, rules): 문서 기준일
- build_figure_cards(store_dir, rules): 회사 수치 카드 (기준일이 가장 최근인 값, adopt_latest)
- build_curriculum_cards(store_dir, rules): 커리큘럼 카드 (판마다, 최신판 표시)
- build_staff_cards(store_dir, rules): 인력 카드 (사람별·항목별 최신값, adopt_latest)
- build_all_cards(store_dir, rules), save_all_cards(store_dir, builds): 모든 묶음을 한 번에
- save_cards(store_dir, file_name, cards), load_cards(store_dir, file_name, card_model)
"""
from __future__ import annotations

import calendar
import datetime
import hashlib
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any, Generic, NamedTuple, TypeVar

from .cards import (
    Amount,
    CurriculumCard,
    CurriculumSession,
    FigureCard,
    StaffCard,
    BidResult,
    CardSource,
    CertificationCard,
    Difference,
    DifferenceKind,
    Evidence,
    Grade,
    ItemOpinion,
    PerformanceCandidate,
    PerformanceCard,
    Period,
    SourcedValue,
    Validity,
    VatStatus,
)
from .ingest import load_documents_by_type
from .records import Block, Document, Location, Record
from .rules import (
    LABELED_LINE_PATTERN,
    Rules,
    compact,
    find_labeled_spans,
    find_labeled_values,
    first_keyword_match,
    labels_to_fields,
    table_cells_by_position,
    value_part_block,
)

ValueType = TypeVar("ValueType")
CardType = TypeVar("CardType", bound=Record)

# 날짜 하나: "2025", "2025-11", "2025.11.03", "2025년 11월 3일". 앞뒤에 숫자가 붙은 큰 수(금액 등)는 날짜로 보지 않는다.
DATE_PATTERN = re.compile(
    r"(?<!\d)(\d{4})(?!\d)"
    r"(?:\s*[.\-/년]\s*(\d{1,2})(?!\d))?"
    r"(?:\s*[.\-/월]\s*(\d{1,2})(?!\d))?"
)
# 범위 표시. 이것이 있으면 날짜가 정확히 2개여야 한다 ("2025.11.03 ~ 11.07"처럼 줄여 쓴 끝 날짜를 하루로 잘못 읽지 않게).
RANGE_MARKER_PATTERN = re.compile(r"[~∼〜]|부터|까지")
OPEN_RANGE_PATTERN = re.compile(r"[~∼〜]|부터")     # 시작만 있고 끝이 빠진 범위 ("2025.09.22 ~")
# 날짜만 있는 줄 (증명서 아래쪽의 발급일). 예: "2023년 5월 15일", "2023.05.15."
STANDALONE_DATE_PATTERN = re.compile(r"^\s*\d{4}\s*[.\-/년]\s*\d{1,2}\s*[.\-/월]\s*\d{1,2}\s*[일.]?\s*$")
NUMBER_PATTERN = re.compile(r"\d[\d,]*(?:\.\d+)?")
PARENTHESES_PATTERN = re.compile(r"\((.*?)\)")       # 괄호와 그 안의 글자. 예: 머리글 "금액(천원, VAT포함)", 사업명 "교육(5일 40시간)"
PRECISION_ORDER = ["day", "month", "year"]           # 뒤로 갈수록 거친 단위
# 사람이 확인할 점(problem)은 모두 "종류: 설명" 모양이다. 종류로 모아 "확인할 것" 목록을 만든다(2-C).
# - 판단 불가: 규칙으로 하나로 정할 수 없음 → 사용자가 편집 기록으로 정한다
# - 해석 실패: 원문은 있으나 값으로 읽지 못함
# - 파일명 기준: 본문 근거 없이 파일명으로 정함 → 맞는지 확인
# - 연결 안 됨: 이어야 할 짝을 찾지 못함
UNDECIDED = "판단 불가"
PARSE_FAILED = "해석 실패: 원문은 있으나 해석하지 못함"
MULTIPLE_CELLS = f"{UNDECIDED}: 같은 항목에 해당하는 칸이 여러 개"
PERFORMANCE_CARDS_FILE = "performance_cards.jsonl"
CARD_FIELDS = ["client", "title", "period", "amount", "participants", "content", "note"]
TEXT_FIELDS = {"client", "title", "content", "note"}
AMBIGUOUS_CLIENT = f"{UNDECIDED}: 사업명이 비슷한 후보가 서로 다른 고객의 실적에 맞아 합치지 않음"
CERTIFICATION_CARDS_FILE = "certification_cards.jsonl"
UNCLASSIFIED_KIND = "미분류"
UNCLASSIFIED_KIND_PROBLEM = f"{UNDECIDED}: 인증·수상 종류를 정하지 못함 (제목·파일명에 아는 키워드 없음)"
KIND_CONFLICT = f"{UNDECIDED}: 제목과 파일명이 가리키는 인증·수상 종류가 다름"
RANK_CONFLICT = f"{UNDECIDED}: 등급으로 보이는 줄이 여럿이고 서로 다름"
ISSUED_DATE_CONFLICT = f"{UNDECIDED}: 발급일로 보이는 날짜만 있는 줄이 여럿이고 서로 다름"
BID_RESULTS_FILE = "bid_results.jsonl"
OUTCOME_FROM_FILE_NAME = "파일명 기준: 본문에 결과 표현이 없어 파일명으로 판단함"
OUTCOME_CONFLICT = f"{UNDECIDED}: 본문에 선정·탈락 표현이 엇갈림"
OUTCOME_MISSING = f"{UNDECIDED}: 본문·파일명에 결과 표현이 없음"
UNLINKED_EVALUATION = "연결 안 됨: 같은 사업 이름의 결과 통보가 없어 평가의견만 있음"

DATE_FROM_FILE_NAME = "파일명 기준: 문서 안에 날짜가 없어 파일명으로 기준일을 정함"
LATEST_DATE_TIE = f"{UNDECIDED}: 기준일이 같은 출처들의 값이 다름"
HUMAN_INPUT_ITEM = "사람 입력: 문서에 적힌 값은 참고만 하고 사람이 입력해야 하는 항목 (Q05·Q15)"
FILE_NAME_YEAR_MONTH_PATTERN = re.compile(r"(?<!\d)(\d{2})(0[1-9]|1[0-2])(?!\d)")   # 파일명의 2512 → 2025-12
FILE_NAME_YEAR_PATTERN = re.compile(r"(?<!\d)(20\d{2})(?!\d)")                    # 파일명의 (2025), _2025

CURRICULUM_UNDATED = f"{UNDECIDED}: 개정일이 없어 최신판인지 정할 수 없음 (Q07: 개정일 필수)"
CURRICULUM_LATEST_TIE = f"{UNDECIDED}: 가장 최근 개정일이 같은 판이 여럿"
STAFF_FIELDS = ["affiliation", "position", "specialty", "career", "education", "lecture_career", "employment"]

# 카드 묶음 이름과 저장 파일
PERFORMANCE = "실적"
CERTIFICATION = "인증·수상"
BID_RESULTS = "과거 결과"
FIGURES = "회사 수치"
CURRICULA = "커리큘럼"
STAFF = "인력"
COLLECTION_FILES = {
    PERFORMANCE: PERFORMANCE_CARDS_FILE,
    CERTIFICATION: CERTIFICATION_CARDS_FILE,
    BID_RESULTS: BID_RESULTS_FILE,
    FIGURES: "figure_cards.jsonl",
    CURRICULA: "curriculum_cards.jsonl",
    STAFF: "staff_cards.jsonl",
}


# ================================================================ 공통: 여러 카드가 같이 쓰는 것

# ---------------------------------------------------------------- ID, 출처, 증명 문서

def make_stable_id(prefix: str, key: str) -> str:
    """내용(key)으로 만드는 ID. 다시 만들어도 내용이 같으면 같은 ID가 나와, 사람 편집(2-C)이 같은 카드에 붙는다."""
    return f"{prefix}-" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:10]


def make_card_source(
    origin: Document | PerformanceCandidate, location: Location | None = None, as_of: Period | None = None,
) -> CardSource:
    """카드의 출처 하나. origin은 추출 결과(Document)나 실적 후보처럼 파일 정보를 가진 것이다."""
    file = origin.file if isinstance(origin, Document) else origin
    return CardSource(
        file_id=file.file_id,
        original_name=file.original_name,
        document_type=file.document_type,
        location=location,
        as_of=as_of,
    )


def proof_document_types(rules: Rules, card_kind: str) -> set[str]:
    """카드 종류(실적, 인증·수상)마다 원본 증명 문서로 보는 문서 유형들 (config.toml의 proof_documents)."""
    return set(rules.proof_documents.get(card_kind, []))


def read_each_document(
    store_dir: Path | str, document_types: set[str], read_document: Callable[[Document], list[ValueType]],
) -> tuple[list[ValueType], list[str]]:
    """문서 유형으로 고른 문서마다 read_document를 부르고 결과를 모은다. 돌려주는 값: (결과 목록, 읽지 못한 문서 이름).

    결과가 하나도 없는 문서는 조용히 빠지지 않게 읽지 못한 문서로 돌려준다.
    """
    results, unread_names = [], []
    for document in load_documents_by_type(store_dir, document_types):
        document_results = read_document(document)
        if not document_results:
            unread_names.append(document.file.original_name)
        results.extend(document_results)
    return results, unread_names


# ---------------------------------------------------------------- 값 해석

def parse_period(text: str) -> Period | None:
    """기간 글자를 해석한다. 날짜가 1개면 그 단위 전체(예: 2025-11 → 11월 한 달), 2개면 시작~종료.

    날짜가 없거나 3개 이상이거나, 범위 표시(~, 부터)가 있는데 날짜가 2개가 아니거나,
    있을 수 없는 날짜거나, 종료가 시작보다 앞서면 None.
    정밀도는 두 날짜 가운데 거친 쪽을 따른다(예: 2025-11-03 ~ 2025-12 → month).
    """
    date_ranges = find_date_ranges(text)
    if date_ranges is None or not 1 <= len(date_ranges) <= 2:
        return None
    if RANGE_MARKER_PATTERN.search(text) and len(date_ranges) != 2:
        return None
    start, end = date_ranges[0][0], date_ranges[-1][1]
    if end < start:
        return None
    precision = max((precision for _, _, precision in date_ranges), key=PRECISION_ORDER.index)
    return Period(start=start, end=end, precision=precision)


def find_date_ranges(text: str) -> list[tuple[datetime.date, datetime.date, str]] | None:
    """글자 안의 날짜들을 (그 단위의 첫날, 마지막 날, 정밀도) 목록으로. 있을 수 없는 날짜(13월 등)가 있으면 None.

    parse_period, parse_single_date, parse_validity가 같이 쓴다.
    """
    try:
        return [date_range(match) for match in DATE_PATTERN.finditer(text)]
    except ValueError:
        return None


def date_range(match: re.Match[str]) -> tuple[datetime.date, datetime.date, str]:
    """날짜 하나를 (그 단위의 첫날, 마지막 날, 정밀도)로 바꾼다. 있을 수 없는 날짜면 ValueError."""
    year = int(match.group(1))
    month = int(match.group(2)) if match.group(2) else None
    day = int(match.group(3)) if match.group(3) else None
    if month and day:
        exact_date = datetime.date(year, month, day)
        return exact_date, exact_date, "day"
    if month:
        last_day = calendar.monthrange(year, month)[1]
        return datetime.date(year, month, 1), datetime.date(year, month, last_day), "month"
    return datetime.date(year, 1, 1), datetime.date(year, 12, 31), "year"


def parse_amount(
    text: str, rules: Rules, default_unit: int = 1, default_vat: VatStatus = VatStatus.UNKNOWN
) -> Amount | None:
    """금액 글자를 원 단위로 해석한다. 예: "24,000,000원(부가세 별도)", "14500"(천원 머리글 아래).

    숫자 바로 뒤에 단위(원, 천원 등)가 있으면 그 단위를, 없으면 default_unit(머리글의 단위)을 쓴다.
    VAT 표기도 금액 글자에 있으면 그것을, 없으면 default_vat(머리글의 표기)을 쓴다.
    숫자가 없거나 2개 이상이면(예: "1억 2천만원") 잘못 읽지 않도록 None을 돌려준다.
    """
    numbers = NUMBER_PATTERN.findall(text)
    if len(numbers) != 1:
        return None
    number_match = NUMBER_PATTERN.search(text)
    after_number = text[number_match.end():].lstrip()
    unit = default_unit
    for unit_name, multiplier in units_longest_first(rules):
        if after_number.startswith(unit_name):
            unit = multiplier
            break
    won = round(float(numbers[0].replace(",", "")) * unit)
    vat = detect_vat(text, rules)
    return Amount(won=won, vat=default_vat if vat is VatStatus.UNKNOWN else vat)


def units_longest_first(rules: Rules) -> list[tuple[str, int]]:
    """금액 단위를 긴 이름부터 돌려준다. "천원"을 "원"보다 먼저 봐야 잘못 읽지 않는다."""
    return sorted(rules.performance.amount_units.items(), key=lambda item: -len(item[0]))


def detect_vat(text: str, rules: Rules) -> VatStatus:
    """금액 글자에 적힌 부가가치세 표기를 찾는다. 없으면 "모름"."""
    keywords = rules.performance.vat_keywords
    compact_text = compact(text)
    for status, words in [
        (VatStatus.INCLUDED, keywords.included),
        (VatStatus.EXCLUDED, keywords.excluded),
        (VatStatus.EXEMPT, keywords.exempt),
    ]:
        if any(compact(word) in compact_text for word in words):
            return status
    return VatStatus.UNKNOWN


def parse_count(text: str) -> int | None:
    """인원 같은 개수를 해석한다. 예: "210", "30명". 숫자가 정확히 하나가 아니면 None."""
    numbers = NUMBER_PATTERN.findall(text)
    if len(numbers) != 1 or "." in numbers[0]:
        return None
    return int(numbers[0].replace(",", ""))


# ---------------------------------------------------------------- 근거가 붙은 값 만들기

def compact_without_parentheses(text: str | None) -> str:
    """괄호와 그 안의 글자를 빼고 비교용으로 정리한다(띄어쓰기 제거, 소문자).

    예: 머리글 "금액(천원)" → "금액", 사업명 "교육(5일 40시간)" → "교육". 없으면 "".
    """
    return compact(PARENTHESES_PATTERN.sub("", text or ""))


def keep_text(text: str) -> str:
    """글자 값은 해석하지 않고 그대로 쓴다 (make_sourced_value에 넘기는 해석 함수)."""
    return text


def make_evidence(document: Document, block: Block) -> Evidence:
    """블록 하나를 근거로 바꾼다. 문서 유형과 개인정보 표시도 함께 옮긴다."""
    return Evidence(
        file_id=document.file.file_id,
        original_name=document.file.original_name,
        document_type=document.file.document_type,
        location=block.location,
        quote=block.text,
        personal_info=block.personal_info,
    )


def make_sourced_value(
    document: Document,
    value_blocks: list[Block],
    parse: Callable[[str], ValueType | None],
    context_blocks: list[Block] | None = None,
    join_separator: str | None = None,
) -> SourcedValue[ValueType]:
    """값이 든 블록들을 해석해 근거가 붙은 값을 만든다.

    - 값 블록이 모두 비어 있으면: 빈칸
    - 값 블록이 둘 이상인데 join_separator가 없으면: 어느 것이 맞는지 모르므로 근거만 남기고 문제로 적는다
    - 해석에 실패하면: 근거는 남기고 problem에 적는다 (원문을 버리지 않는다)
    join_separator는 여러 칸을 이어 하나로 해석할 때 쓴다(기간의 시작·종료 칸: " ~ ").
    context_blocks는 해석에 쓴 다른 칸(예: 단위가 적힌 머리글)으로, 값이 있을 때만 근거에 더한다.
    """
    filled_blocks = [block for block in value_blocks if block.text]
    if not filled_blocks:
        return SourcedValue()
    evidence = [make_evidence(document, block) for block in filled_blocks + (context_blocks or [])]
    if len(filled_blocks) > 1 and join_separator is None:
        return SourcedValue(evidence=evidence, problem=MULTIPLE_CELLS)
    value = parse((join_separator or "").join(block.text for block in filled_blocks))
    if value is None:
        return SourcedValue(evidence=evidence, problem=PARSE_FAILED)
    return SourcedValue(value=value, evidence=evidence)


def labeled_blocks(blocks: list[Block], field_by_label: dict[str, str]) -> dict[str, list[Block]]:
    """이름표가 붙은 값을 항목 → 블록 목록 모양으로 찾는다 (make_sourced_field에 넘기는 모양)."""
    return {field: [block] for field, block in find_labeled_values(blocks, field_by_label).items()}


def make_sourced_field(
    document: Document,
    blocks_by_field: dict[str, list[Block]],
    field: str,
    parse: Callable[[str], ValueType | None],
    context_blocks: list[Block] | None = None,
    join_separator: str | None = None,
) -> SourcedValue[ValueType]:
    """항목별 블록에서 항목 하나의 근거가 붙은 값을 만든다. 블록이 없는 항목은 빈칸."""
    return make_sourced_value(document, blocks_by_field.get(field, []), parse, context_blocks, join_separator)


def make_candidate(
    document: Document,
    blocks_by_field: dict[str, list[Block]],
    rules: Rules,
    amount_unit: int = 1,
    amount_vat: VatStatus = VatStatus.UNKNOWN,
    amount_context_blocks: list[Block] | None = None,
) -> PerformanceCandidate:
    """항목별 블록으로 실적 후보 하나를 만든다. 엑셀과 증명서가 같이 쓴다.

    amount_unit, amount_vat는 금액 글자에 단위나 VAT 표기가 없을 때 쓰는 기본값(엑셀 머리글의 표기)이다.
    """
    def sourced(field: str, parse: Callable[[str], ValueType | None], **options) -> SourcedValue[ValueType]:
        """이 문서·블록으로 항목 하나의 근거가 붙은 값."""
        return make_sourced_field(document, blocks_by_field, field, parse, **options)

    return PerformanceCandidate(
        file_id=document.file.file_id,
        original_name=document.file.original_name,
        document_type=document.file.document_type,
        client=sourced("client", keep_text),
        title=sourced("title", keep_text),
        period=sourced("period", parse_period, join_separator=" ~ "),   # 시작·종료 두 칸을 이어 읽는다
        amount=sourced(
            "amount", lambda text: parse_amount(text, rules, amount_unit, amount_vat), context_blocks=amount_context_blocks,
        ),
        participants=sourced("participants", parse_count),
        content=sourced("content", keep_text),
        note=sourced("note", keep_text),
    )


# ---------------------------------------------------------------- 실적 표 (엑셀 시트, 문서 안의 표)

def read_table_candidates(document: Document, rules: Rules) -> list[PerformanceCandidate]:
    """실적 표에서 행마다 실적 후보를 만든다. 엑셀 시트와 문서 안의 표를 같은 방법으로 읽는다.

    표마다 머리글 행(사업명 머리글 + 다른 머리글 하나 이상)을 찾는다. 머리글이 없는 표는 건너뛴다.
    머리글 아래에서 알려진 항목이 모두 빈 행(빈 줄, 바닥글 등)은 건너뛴다.
    """
    field_by_header = labels_to_fields(rules.performance.table_columns.model_dump())
    candidates = []
    for rows in group_cells_by_table(document).values():
        header = find_header_row(rows, field_by_header, required_field="title")
        if header is None:
            continue
        header_row, field_by_column = header
        for row_number in sorted(rows):
            if row_number <= header_row:
                continue
            candidate = make_row_candidate(document, rules, rows[header_row], rows[row_number], field_by_column)
            if candidate:
                candidates.append(candidate)
    return candidates


def group_cells_by_table(document: Document) -> dict[str | int, dict[int, dict[int, Block]]]:
    """셀 블록을 표(엑셀 시트 이름 또는 문서 표 번호) → 행 번호 → 열 번호 → 블록으로 묶는다.

    행·열 번호는 추출기가 위치에 적어 둔 것이다(0부터). 행·열 번호가 없는 블록은 건너뛴다(한 칸 때문에 멈추지 않게).
    """
    tables: dict[str | int, dict[int, dict[int, Block]]] = {}
    for block in document.blocks:
        location = block.location
        table_key = location.sheet if location.sheet is not None else location.table
        if table_key is None or location.row is None or location.column is None:
            continue
        tables.setdefault(table_key, {}).setdefault(location.row, {})[location.column] = block
    return tables


def find_header_row(
    rows: dict[int, dict[int, Block]], field_by_header: dict[str, str], required_field: str | None = None,
) -> tuple[int, dict[int, str]] | None:
    """알려진 머리글이 2개 이상 있는 첫 행을 찾는다. 돌려주는 값: (행 번호, 열 번호 → 항목).

    required_field를 주면 그 항목의 머리글이 있는 행만 본다 (예: 실적 표는 사업명이 있어야 한다).
    """
    for row_number in sorted(rows):
        field_by_column = {
            column: field_by_header[compact_without_parentheses(block.text)]
            for column, block in rows[row_number].items()
            if compact_without_parentheses(block.text) in field_by_header
        }
        fields = set(field_by_column.values())
        if len(fields) >= 2 and (required_field is None or required_field in fields):
            return row_number, field_by_column
    return None


def make_row_candidate(
    document: Document,
    rules: Rules,
    header_cells: dict[int, Block],
    row_cells: dict[int, Block],
    field_by_column: dict[int, str],
) -> PerformanceCandidate | None:
    """엑셀 한 행으로 실적 후보를 만든다. 알려진 항목이 모두 비어 있으면 None."""
    blocks_by_field: dict[str, list[Block]] = {}
    for column, field in field_by_column.items():
        if column in row_cells:
            blocks_by_field.setdefault(field, []).append(row_cells[column])
    if not any(block.text for blocks in blocks_by_field.values() for block in blocks):
        return None

    # 기간: 한 칸(period)이 있으면 그것을, 없으면 시작·종료 칸을, 그것도 없으면 연도 칸을 쓴다.
    if "period" not in blocks_by_field:
        period_blocks = blocks_by_field.get("start", []) + blocks_by_field.get("end", [])
        blocks_by_field["period"] = period_blocks or blocks_by_field.get("year", [])

    # 금액: 머리글 괄호 안의 단위(예: 천원)와 VAT 표기를 기본값으로 쓰고, 그랬다면 머리글 칸도 근거에 넣는다.
    amount_unit, amount_vat, amount_context_blocks = 1, VatStatus.UNKNOWN, []
    amount_columns = [column for column, field in field_by_column.items() if field == "amount"]
    if len(amount_columns) == 1:   # 금액 칸이 여러 개면 어느 머리글인지 모르므로 기본값을 쓰지 않는다 (값도 문제로 남음)
        header_block = header_cells[amount_columns[0]]
        header_unit = find_header_unit(header_block.text, rules)
        amount_vat = detect_vat(header_block.text, rules)
        if header_unit is not None:
            amount_unit = header_unit
        if header_unit is not None or amount_vat is not VatStatus.UNKNOWN:
            amount_context_blocks = [header_block]
    return make_candidate(document, blocks_by_field, rules, amount_unit, amount_vat, amount_context_blocks)


def find_header_unit(header_text: str, rules: Rules) -> int | None:
    """머리글 괄호 안에 금액 단위가 들어 있으면 그 배수를 돌려준다. 예: "금액(천원, VAT포함)" → 1000. 없으면 None."""
    for inside_parentheses in PARENTHESES_PATTERN.findall(header_text):
        compact_inside = compact(inside_parentheses)
        for unit_name, multiplier in units_longest_first(rules):
            if compact(unit_name) in compact_inside:
                return multiplier
    return None


# ---------------------------------------------------------------- 실적증명서

def read_certificate_candidates(document: Document, rules: Rules) -> list[PerformanceCandidate]:
    """실적증명서에서 항목 이름이 붙은 값(표 칸 또는 "항목: 값" 줄)을 읽어 실적 후보 1건을 만든다.

    아는 항목이 하나도 없으면 빈 목록. 이름표가 없는 항목(예: 발주처가 서명 줄에만 있는 경우)은 빈칸으로 둔다.
    """
    field_by_label = labels_to_fields(rules.performance.certificate_labels.model_dump())
    blocks_by_field = labeled_blocks(document.blocks, field_by_label)
    if not blocks_by_field:
        return []
    return [make_candidate(document, blocks_by_field, rules)]


# ---------------------------------------------------------------- 전체

class PerformanceScan(NamedTuple):
    """실적 후보를 뽑은 결과."""
    candidates: list[PerformanceCandidate]
    unread_names: list[str]        # 읽을 대상인데 후보를 하나도 만들지 못한 문서 (예: 표가 아닌 증명서)


def find_performance_candidates(store_dir: Path | str, rules: Rules) -> PerformanceScan:
    """store의 처리된 문서 가운데 실적 정리 엑셀과 실적증명서에서 실적 후보를 모두 뽑는다.

    어느 문서를 읽을지는 문서 유형으로 정한다(config.toml의 performance, proof_documents).
    후보를 하나도 만들지 못한 문서는 조용히 빠지지 않도록 unread_names로 돌려준다.
    증명서를 읽지 못하면 그 실적이 "미증명"으로 보일 수 있기 때문이다.
    """
    table_types = set(rules.performance.table_document_types)

    def read_document(document: Document) -> list[PerformanceCandidate]:
        """문서 유형에 맞는 읽기로 후보를 뽑는다."""
        if document.file.document_type in table_types:
            return read_table_candidates(document, rules)
        return read_certificate_candidates(document, rules)

    document_types = table_types | proof_document_types(rules, PERFORMANCE)
    return PerformanceScan(*read_each_document(store_dir, document_types, read_document))


# ================================================================ 2-B: 후보 → 카드

# ---------------------------------------------------------------- 같은 실적인지

def titles_similar(first: str | None, second: str | None) -> bool:
    """사업명이 같거나 한쪽이 다른 쪽을 포함하면 비슷하다고 본다. 사업명이 없으면 비교하지 않는다."""
    first, second = compact_without_parentheses(first), compact_without_parentheses(second)
    if not first or not second:
        return False
    return first in second or second in first


def client_key(candidate: PerformanceCandidate) -> str | None:
    """비교용 고객 이름. 없으면 None."""
    return compact(candidate.client.value) if candidate.client.value else None


def periods_overlap(first: Period, second: Period) -> bool:
    """두 기간이 하루라도 겹치는지."""
    return first.start <= second.end and second.start <= first.end


def is_proof(candidate: PerformanceCandidate, rules: Rules) -> bool:
    """증명 문서(예: 실적증명서)에서 나온 후보인지."""
    return candidate.document_type in proof_document_types(rules, PERFORMANCE)


def same_performance(first: PerformanceCandidate, second: PerformanceCandidate, rules: Rules) -> bool:
    """두 후보를 같은 실적으로 볼지. 모듈 설명의 기준 1~3 (고객이 한쪽에만 없는 경우의 확인은 따로)."""
    if not titles_similar(first.title.value, second.title.value):
        return False
    first_client, second_client = client_key(first), client_key(second)
    if first_client and second_client and first_client != second_client:
        return False
    first_period, second_period = first.period.value, second.period.value
    if first_period and second_period and not periods_overlap(first_period, second_period):
        return is_proof(first, rules) or is_proof(second, rules)
    return True


def group_candidates(candidates: list[PerformanceCandidate], rules: Rules) -> tuple[list[list[int]], set[int]]:
    """같은 실적의 후보끼리 묶는다. 돌려주는 값: (후보 순번 묶음 목록, 고객을 정할 수 없어 따로 둔 후보 순번).

    A와 B가 같고 B와 C가 같으면 A, B, C를 한 묶음으로 본다.
    """
    ambiguous = set()
    for index, candidate in enumerate(candidates):
        if client_key(candidate):
            continue
        matched_clients = {
            client_key(other) for other in candidates
            if other is not candidate and client_key(other) and same_performance(candidate, other, rules)
        }
        if len(matched_clients) > 1:
            ambiguous.add(index)

    group_of = list(range(len(candidates)))   # 후보 순번 → 묶음 대표 순번

    def find_representative(index: int) -> int:
        """묶음의 대표 순번을 찾는다."""
        while group_of[index] != index:
            index = group_of[index]
        return index

    for first in range(len(candidates)):
        for second in range(first + 1, len(candidates)):
            if first in ambiguous or second in ambiguous:
                continue
            if same_performance(candidates[first], candidates[second], rules):
                group_of[find_representative(second)] = find_representative(first)

    groups: dict[int, list[int]] = {}
    for index in range(len(candidates)):
        groups.setdefault(find_representative(index), []).append(index)
    return sorted(groups.values()), ambiguous


# ---------------------------------------------------------------- 값 비교

def truncate_date(date: datetime.date, precision: str) -> tuple[int, ...]:
    """날짜를 정밀도 단위까지만 남긴다. 예: 2025-11-03을 month로 → (2025, 11)."""
    return {"day": (date.year, date.month, date.day), "month": (date.year, date.month), "year": (date.year,)}[precision]


def same_period(first: Period, second: Period) -> bool:
    """두 기간이 거친 쪽 정밀도로 보아 같은지. 예: 2025-11(월) ↔ 2025-11-03 ~ 2025-11-07(일)은 같다."""
    precision = max(first.precision, second.precision, key=PRECISION_ORDER.index)
    return (
        truncate_date(first.start, precision) == truncate_date(second.start, precision)
        and truncate_date(first.end, precision) == truncate_date(second.end, precision)
    )


def compare_amounts(adopted: Amount, other: Amount) -> DifferenceKind | None:
    """금액 차이의 종류. 같으면 None.

    - 숫자가 같고 한쪽 VAT 표기가 없으면 같은 금액으로 본다(엑셀에 표기가 없는 경우).
    - 한쪽이 다른 쪽의 VAT 포함 금액이면 VAT 기준 차이다.
    """
    if adopted.won == other.won:
        if VatStatus.UNKNOWN in (adopted.vat, other.vat) or adopted.vat == other.vat:
            return None
        return DifferenceKind.MISMATCH
    if adopted.vat_included_won() == other.won or other.vat_included_won() == adopted.won:
        return DifferenceKind.VAT_BASIS
    return DifferenceKind.MISMATCH


def compare_values(field: str, adopted: Any, other: Any) -> DifferenceKind | None:
    """채택한 값과 다른 값의 차이 종류. 같으면 None."""
    if field == "period":
        return None if same_period(adopted, other) else DifferenceKind.MISMATCH
    if field == "amount":
        return compare_amounts(adopted, other)
    if field in TEXT_FIELDS:
        return None if compact(adopted) == compact(other) else DifferenceKind.WORDING
    return None if adopted == other else DifferenceKind.MISMATCH


def display_value(value: Any) -> str:
    """사람이 읽는 형태로 값을 바꾼다.

    예: 기간 "2023-11 ~ 2024-08", 금액 "24,000,000원 (VAT 별도)", 유효기간 "~ 2026-05-14", 날짜 "2024-10-18".
    """
    if isinstance(value, Period):
        date_format = {"day": "%Y-%m-%d", "month": "%Y-%m", "year": "%Y"}[value.precision]
        start, end = value.start.strftime(date_format), value.end.strftime(date_format)
        return start if start == end else f"{start} ~ {end}"
    if isinstance(value, Amount):
        return f"{value.won:,}원 (VAT {value.vat})"
    if isinstance(value, Validity):
        return f"{value.start or ''} ~ {value.end}".strip()
    return str(value)


# ---------------------------------------------------------------- 카드 만들기

def make_card_id(candidates: list[PerformanceCandidate]) -> str:
    """카드 ID. 묶음 안 후보들의 (고객, 사업명, 시작 연월) 가운데 가장 앞서는 것으로 만든다.

    파일을 다시 처리해도 내용이 같으면 같은 ID가 나와, 사람 편집(2-C)이 같은 카드에 붙는다.
    새 출처가 합쳐져 가장 앞서는 값이 바뀌면 ID도 바뀔 수 있다. 그때 편집은 "연결이 끊긴 편집"으로 알린다(2-C).
    """
    keys = []
    for candidate in candidates:
        start = candidate.period.value.start.strftime("%Y-%m") if candidate.period.value else ""
        keys.append(f"{client_key(candidate) or ''}|{compact_without_parentheses(candidate.title.value)}|{start}")
    return make_stable_id("perf", min(keys))


def make_card(candidates: list[PerformanceCandidate], rules: Rules, problems: list[str]) -> PerformanceCard:
    """같은 실적의 후보들로 카드 하나를 만든다. 항목마다 원본 우선으로 값을 채택하고 차이를 모은다."""
    ordered = sorted(candidates, key=lambda candidate: source_rank(candidate, rules))
    adopted_values: dict[str, SourcedValue] = {}
    differences = []
    problems = list(problems)
    for field in CARD_FIELDS:
        values = [getattr(candidate, field) for candidate in ordered]
        adopted = next((value for value in values if value.value is not None), None)
        if adopted is None:
            # 값이 있는 출처가 없으면, 해석하지 못한 원문이라도 보이게 그것을 둔다
            adopted = next((value for value in values if value.evidence), SourcedValue())
        adopted_values[field] = adopted
        for value, candidate in zip(values, ordered):
            if value is adopted:
                continue
            if value.problem:
                problems.append(f"{value.problem} ({field}, {candidate.original_name})")
                continue
            if value.value is None or adopted.value is None:
                continue
            kind = compare_values(field, adopted.value, value.value)
            if kind:
                differences.append(Difference(
                    field=field, kind=kind, other_value=display_value(value.value), evidence=value.evidence,
                ))

    sources = [
        make_card_source(candidate, candidate.title.evidence[0].location if candidate.title.evidence else None)
        for candidate in ordered
    ]
    differences = merge_same_differences(differences)
    return PerformanceCard(
        card_id=make_card_id(candidates),
        grade=Grade.PROVEN if any(is_proof(candidate, rules) for candidate in candidates) else Grade.UNPROVEN,
        sources=sources,
        differences=differences,
        problems=problems,
        **adopted_values,
    )


def source_rank(candidate: PerformanceCandidate, rules: Rules) -> tuple[bool, int, str]:
    """값을 채택하는 순서: 증명 문서 → config의 source_priority 순서 → 그 밖의 문서 → 파일 이름순."""
    priority = rules.performance.source_priority
    document_rank = priority.index(candidate.document_type) if candidate.document_type in priority else len(priority)
    return (not is_proof(candidate, rules), document_rank, candidate.original_name)


def merge_same_differences(differences: list[Difference]) -> list[Difference]:
    """같은 항목·종류·값의 차이는 하나로 묶고 근거를 모은다 (여러 출처가 같은 다른 값을 적은 경우)."""
    merged: dict[tuple[str, str, str], Difference] = {}
    for difference in differences:
        key = (difference.field, difference.kind, difference.other_value)
        if key in merged:
            merged[key] = merged[key].model_copy(update={"evidence": merged[key].evidence + difference.evidence})
        else:
            merged[key] = difference
    return list(merged.values())


def merge_performance_candidates(candidates: list[PerformanceCandidate], rules: Rules) -> list[PerformanceCard]:
    """실적 후보 목록을 같은 실적끼리 합쳐 카드 목록을 만든다. 카드 순서는 첫 후보의 순서를 따른다.

    ID가 겹치면(드문 경우) 뒤 카드에 "-2", "-3"을 붙여 구분한다.
    """
    groups, ambiguous = group_candidates(candidates, rules)
    cards = []
    used_ids: dict[str, int] = {}
    for group in groups:
        problems = [AMBIGUOUS_CLIENT] if any(index in ambiguous for index in group) else []
        card = make_card([candidates[index] for index in group], rules, problems)
        used_ids[card.card_id] = used_ids.get(card.card_id, 0) + 1
        if used_ids[card.card_id] > 1:
            card = card.model_copy(update={"card_id": f"{card.card_id}-{used_ids[card.card_id]}"})
        cards.append(card)
    return cards


class CardBuild(NamedTuple, Generic[CardType]):
    """카드를 만든 결과. 실적 카드와 인증·수상 카드가 같이 쓴다."""
    cards: list[CardType]
    unread_names: list[str]        # 읽을 대상인데 카드(후보)를 만들지 못한 문서


def build_performance_cards(store_dir: Path | str, rules: Rules) -> CardBuild[PerformanceCard]:
    """store의 1단계 결과에서 실적 후보를 뽑아 카드까지 만든다 (저장은 하지 않음)."""
    scan = find_performance_candidates(store_dir, rules)
    return CardBuild(merge_performance_candidates(scan.candidates, rules), scan.unread_names)


# ================================================================ 인증·수상 카드

def parse_single_date(text: str) -> datetime.date | None:
    """날짜 하나를 일 단위까지 해석한다. 예: "2023년 5월 15일". 날짜가 하나가 아니거나 일이 없으면 None."""
    date_ranges = find_date_ranges(text)
    if date_ranges is None or len(date_ranges) != 1:
        return None
    start, _, precision = date_ranges[0]
    return start if precision == "day" else None


def parse_validity(text: str) -> Validity | None:
    """유효기간을 해석한다. "2025년 9월 22일 ~ 2028년 9월 21일"은 시작과 끝, "2026년 5월 14일까지"는 끝만.

    날짜가 하나인데 "~"나 "부터"가 있으면(끝이 빠짐) None. 월·연 단위면 그 단위의 마지막 날을 끝으로 본다.
    """
    date_ranges = find_date_ranges(text)
    if date_ranges is None:
        return None
    if len(date_ranges) == 2 and date_ranges[0][0] <= date_ranges[1][1]:
        return Validity(start=date_ranges[0][0], end=date_ranges[1][1])
    if len(date_ranges) == 1 and not OPEN_RANGE_PATTERN.search(text):
        return Validity(end=date_ranges[0][1])
    return None


def classify_certification(document: Document, rules: Rules) -> tuple[str, Block | None, list[str]]:
    """인증·수상 종류를 정한다. 돌려주는 값: (종류, 제목 블록, 문제 목록).

    제목(첫 글자 블록)과 파일명을 띄어쓰기 없이 키워드와 비교한다.
    - 한쪽만 맞거나 둘이 같으면: 그 종류
    - 둘이 다른 종류를 가리키거나 둘 다 없으면: 미분류 + 판단 불가
    """
    title_block = next((block for block in document.blocks if block.text), None)
    title_kind = first_keyword_match(title_block.text, rules.certification.kinds) if title_block else None
    file_kind = first_keyword_match(Path(document.file.original_name).name, rules.certification.kinds)
    if title_kind and file_kind and title_kind != file_kind:
        return UNCLASSIFIED_KIND, title_block, [KIND_CONFLICT]
    if title_kind or file_kind:
        return title_kind or file_kind, title_block, []
    return UNCLASSIFIED_KIND, title_block, [UNCLASSIFIED_KIND_PROBLEM]


def find_award_rank_blocks(blocks: list[Block], rules: Rules) -> list[Block]:
    """상장에서 등급 단어(대상, 최우수상 등)로 시작하는 블록을 모두 찾는다."""
    ranks = [compact(rank) for rank in rules.certification.award_ranks]
    return [block for block in blocks if any(compact(block.text).startswith(rank) for rank in ranks)]


def find_standalone_date_blocks(blocks: list[Block]) -> list[Block]:
    """날짜만 있는 줄(증명서 아래쪽의 발급일 후보)을 모두 찾는다."""
    return [block for block in blocks if STANDALONE_DATE_PATTERN.match(block.text)]


def pick_one_or_undecided(
    document: Document, candidates: list[Block], same_value: Callable[[Block], Any], conflict_problem: str,
) -> list[Block] | SourcedValue:
    """후보 블록들이 모두 같은 값을 가리키면 첫 블록만 담은 목록을, 서로 다르면 판단 불가 값을 돌려준다.

    same_value는 후보가 가리키는 값을 비교용으로 꺼내는 함수다(예: 날짜 줄 → 날짜).
    후보가 없으면 빈 목록. 판단 불가 값에는 엇갈린 후보들을 근거로 남긴다.
    """
    if len({same_value(block) for block in candidates}) > 1:
        evidence = [make_evidence(document, block) for block in candidates]
        return SourcedValue(evidence=evidence, problem=conflict_problem)
    return candidates[:1]


def read_certification_card(document: Document, rules: Rules) -> CertificationCard | None:
    """인증·수상 원문 하나로 카드를 만든다. 읽을 값이 하나도 없으면 None.

    - "항목: 값" 줄과 표 칸은 공통 함수(find_labeled_values)로 읽는다.
    - 이름표가 없으면: 상장 등급은 등급 단어로 시작하는 줄, 발급일은 날짜만 있는 줄에서 찾는다.
    - 그 밖에 문장 속에만 있는 값(예: 대회명, 이름표 없는 발급 기관)은 빈칸으로 둔다.
    """
    kind, title_block, problems = classify_certification(document, rules)
    field_by_label = labels_to_fields(rules.certification.labels.model_dump())
    blocks_by_field = labeled_blocks(document.blocks, field_by_label)

    # 이름표가 없을 때만 쓰는 보조 규칙. 후보가 서로 다르면 고르지 않고 판단 불가로 넘긴다.
    fallbacks = []
    if kind == "수상" and "rank" not in blocks_by_field:
        rank_blocks = find_award_rank_blocks(document.blocks, rules)
        fallbacks.append(("rank", rank_blocks, lambda block: compact(block.text), RANK_CONFLICT))
    if "issued" not in blocks_by_field:
        date_blocks = find_standalone_date_blocks(document.blocks)
        fallbacks.append(("issued", date_blocks, lambda block: parse_single_date(block.text), ISSUED_DATE_CONFLICT))
    undecided: dict[str, SourcedValue] = {}
    for field, candidates, same_value, conflict_problem in fallbacks:
        picked = pick_one_or_undecided(document, candidates, same_value, conflict_problem)
        if isinstance(picked, SourcedValue):
            undecided[field] = picked
        elif picked:
            blocks_by_field[field] = picked
    if not blocks_by_field and not undecided:
        return None

    def sourced(field: str, parse: Callable[[str], ValueType | None]) -> SourcedValue[ValueType]:
        """항목 하나의 근거가 붙은 값. 판단 불가로 넘긴 항목은 그 값을 그대로 쓴다."""
        if field in undecided:
            return undecided[field]
        return make_sourced_field(document, blocks_by_field, field, parse)

    title = make_sourced_value(document, [title_block] if title_block else [], lambda text: "".join(text.split()))
    name = sourced("name", keep_text)
    issued = sourced("issued", parse_single_date)
    identity = f"{kind}|{compact(name.value or title.value or '')}|{issued.value or ''}"
    return CertificationCard(
        card_id=make_stable_id("cert", identity),
        grade=Grade.PROVEN if document.file.document_type in proof_document_types(rules, CERTIFICATION) else Grade.UNPROVEN,
        kind=kind,
        title=title,
        name=name,
        holder=sourced("holder", keep_text),
        scope=sourced("scope", keep_text),
        rank=sourced("rank", keep_text),
        first_certified=sourced("first_certified", parse_single_date),
        issued=issued,
        validity=sourced("validity", parse_validity),
        issuer=sourced("issuer", keep_text),
        sources=[make_card_source(document, title_block.location if title_block else None)],
        problems=problems,
    )


def build_certification_cards(store_dir: Path | str, rules: Rules) -> CardBuild[CertificationCard]:
    """store의 인증·수상 원문(proof_documents의 "인증·수상" 문서)으로 카드를 만든다 (저장은 하지 않음).

    지금은 원문 하나가 카드 하나다. 소개서·제안서에만 있는 인증(미증명)은 LLM 단계(2-E)에서 후보로 들어와 합쳐진다.
    """
    def read_document(document: Document) -> list[CertificationCard]:
        """원문 하나 → 카드 하나 (읽을 값이 없으면 빈 목록)."""
        card = read_certification_card(document, rules)
        return [card] if card else []

    return CardBuild(*read_each_document(store_dir, proof_document_types(rules, CERTIFICATION), read_document))


# ================================================================ 문서 기준일

def find_document_date(document: Document, rules: Rules) -> SourcedValue[Period]:
    """문서의 기준일. 인력·회사 수치처럼 "기준일이 가장 최근인 값"을 쓸 때 값 옆에 날짜가 없으면 이것을 쓴다.

    찾는 순서 (config.toml의 document_dates)
    1. 앞부분 문단·줄 가운데 날짜만 있는 줄 (제안서 표지의 날짜)
    2. 기준일 말(개정, 작성일 등)이 들어 있는 줄의 날짜
    3. 파일명의 날짜 (예: _2512 → 2025-12, (2025) → 2025년). 근거 줄이 없으므로 "파일명 기준"으로 남긴다.
    셋 다 없으면 빈칸.
    """
    settings = rules.document_dates
    text_blocks = [block for block in document.blocks if block.kind != "cell" and block.text]
    for block in text_blocks[: settings.cover_blocks]:
        if STANDALONE_DATE_PATTERN.match(block.text) and parse_period(block.text):
            return SourcedValue(value=parse_period(block.text), evidence=[make_evidence(document, block)])
    for block in text_blocks:
        if any(keyword in block.text for keyword in settings.keywords) and parse_period(block.text):
            return SourcedValue(value=parse_period(block.text), evidence=[make_evidence(document, block)])
    file_name = Path(document.file.original_name).stem
    year_month = FILE_NAME_YEAR_MONTH_PATTERN.search(file_name)
    if year_month:
        period = parse_period(f"20{year_month.group(1)}-{year_month.group(2)}")
        return SourcedValue(value=period, problem=DATE_FROM_FILE_NAME)
    year = FILE_NAME_YEAR_PATTERN.search(file_name)
    if year:
        return SourcedValue(value=parse_period(year.group(1)), problem=DATE_FROM_FILE_NAME)
    return SourcedValue()


def latest_first(as_of: SourcedValue[Period]) -> tuple[bool, int]:
    """"기준일이 가장 최근인 것부터" 정렬할 때 쓰는 열쇠. 기준 기간의 끝날로 비교하고, 기준일이 없는 것은 맨 뒤로 간다."""
    if as_of.value is None:
        return (True, 0)
    return (False, -as_of.value.end.toordinal())


class DatedValue(NamedTuple):
    """출처 하나가 적은 값과 그 출처의 기준일."""
    value: SourcedValue
    as_of: SourcedValue[Period]


def adopt_latest(
    dated_values: list[DatedValue], same: Callable[[Any, Any], bool], field: str, difference_kind: DifferenceKind,
) -> tuple[SourcedValue, SourcedValue[Period], list[Difference]]:
    """여러 출처의 값 가운데 기준일이 가장 최근인 값을 채택한다 (회사 수치, 인력이 같이 쓴다. Q14, Q22).

    돌려주는 값: (채택한 값, 그 기준일, 다른 값들의 차이).
    - 값이 없는 출처는 비교에서 뺀다. 모두 없으면 해석하지 못한 원문이라도 보이게 그것을 둔다.
    - 기준일이 같은 최신 출처들의 값이 다르면 고르지 않고 판단 불가로 둔다 (엇갈린 값을 근거로 남김).
    - same은 두 값이 같은지 보는 함수다 (예: 수치는 숫자로, 글자는 띄어쓰기를 무시하고).
    """
    filled = [dated for dated in dated_values if dated.value.value is not None]
    if not filled:
        fallback = next((dated.value for dated in dated_values if dated.value.evidence), SourcedValue())
        return fallback, SourcedValue(), []
    ordered = sorted(filled, key=lambda dated: latest_first(dated.as_of))
    adopted = ordered[0]
    value = adopted.value
    latest = [dated for dated in ordered if dated.as_of.value == adopted.as_of.value]
    if adopted.as_of.value is not None and any(not same(dated.value.value, adopted.value.value) for dated in latest[1:]):
        value = SourcedValue(evidence=[evidence for dated in latest for evidence in dated.value.evidence], problem=LATEST_DATE_TIE)
    differences = merge_same_differences([
        Difference(field=field, kind=difference_kind, other_value=display_value(dated.value.value), evidence=dated.value.evidence)
        for dated in ordered[1:]
        if not same(dated.value.value, adopted.value.value)
    ])
    return value, adopted.as_of, differences


# ================================================================ 회사 수치 카드

class FigureCandidate(NamedTuple):
    """문서 하나에서 나온 회사 수치 하나 (카드로 합치기 전)."""
    item: str
    value: SourcedValue[str]
    as_of: SourcedValue[Period]
    document: Document


def read_figure_candidates(document: Document, rules: Rules) -> list[FigureCandidate]:
    """문서 하나에서 회사 수치 후보를 읽는다.

    1. "기준" 칸이 있는 표: 머리글(항목·수치·기준) 아래 모든 행. 기준일은 그 행의 기준 칸.
    2. "항목 → 값" 칸·줄: config의 items에 적은 항목만. 기준일은 값 안 괄호의 날짜(예: 42명(2025년 11월)),
       없으면 값 오른쪽 칸의 날짜, 그것도 없으면 문서 기준일.
    같은 칸을 두 번 읽지 않는다. 항목 이름은 items의 이름으로 맞추고, items에 없으면 적힌 이름을 쓴다.
    """
    settings = rules.company_figures
    item_by_label = labels_to_fields(settings.items)
    document_date = find_document_date(document, rules)
    candidates, used_value_blocks = [], set()

    def item_name(text: str) -> str:
        """적힌 항목 이름을 설정의 항목 이름으로 맞춘다."""
        return item_by_label.get(compact(text), text)

    field_by_header = labels_to_fields(settings.table_columns.model_dump())
    for rows in group_cells_by_table(document).values():
        header = find_header_row(rows, field_by_header, required_field="as_of")
        if header is None:
            continue
        header_row, field_by_column = header
        column_of = {field: column for column, field in field_by_column.items()}
        if "item" not in column_of or "value" not in column_of:
            continue
        for row_number in sorted(rows):
            row = rows[row_number]
            item_block, value_block = row.get(column_of["item"]), row.get(column_of["value"])
            if row_number <= header_row or not item_block or not value_block or not item_block.text or not value_block.text:
                continue
            date_block = row.get(column_of["as_of"])
            as_of = make_sourced_value(document, [date_block] if date_block else [], parse_period)
            candidates.append(FigureCandidate(
                item_name(item_block.text), make_sourced_value(document, [value_block], keep_text, [item_block]),
                as_of if as_of.value is not None else document_date, document,
            ))
            used_value_blocks.add(id(value_block))

    positions = table_cells_by_position(document.blocks)
    position_of = {index: position for position, index in positions.items()}
    for span in find_labeled_spans(document.blocks, item_by_label):
        block = document.blocks[span.index]
        already_read = any(candidate.item == span.field for candidate in candidates)   # 한 문서에서 항목은 처음 것만
        if id(block) in used_value_blocks or already_read:
            continue
        value_block = value_part_block(block, span.start, span.end)
        candidates.append(FigureCandidate(
            span.field, make_sourced_value(document, [value_block], keep_text),
            figure_date(document, value_block, positions, position_of.get(span.index), document_date), document,
        ))
    return candidates


def figure_date(
    document: Document,
    value_block: Block,
    positions: dict[tuple[int, int, int], int],
    value_position: tuple[int, int, int] | None,
    document_date: SourcedValue[Period],
) -> SourcedValue[Period]:
    """"항목 → 값"으로 읽은 수치의 기준일: 값 안 괄호의 날짜 → 값 오른쪽 칸의 날짜 → 문서 기준일."""
    for inside in PARENTHESES_PATTERN.findall(value_block.text):
        period = parse_period(inside)
        if period:
            return SourcedValue(value=period, evidence=[make_evidence(document, value_block)])
    if value_position:
        table, row, column = value_position
        right_index = positions.get((table, row, column + 1))
        if right_index is not None:
            right_block = document.blocks[right_index]
            period = parse_period(right_block.text)
            if period:
                return SourcedValue(value=period, evidence=[make_evidence(document, right_block)])
    return document_date


def same_figure(first: str, second: str) -> bool:
    """두 수치 값이 같은지. 날짜면 거친 쪽 정밀도로, 숫자가 있으면 첫 숫자로, 아니면 글자로 비교한다.

    예: "42명(2025년 11월)" = "42명", "2018.04.02." = "2018년 4월".
    """
    first_period, second_period = parse_period(first), parse_period(second)
    if first_period and second_period:
        return same_period(first_period, second_period)
    first_numbers, second_numbers = NUMBER_PATTERN.findall(first), NUMBER_PATTERN.findall(second)
    if first_numbers and second_numbers:
        return first_numbers[0].replace(",", "") == second_numbers[0].replace(",", "")
    return compact(first) == compact(second)


def merge_figure_candidates(candidates: list[FigureCandidate], rules: Rules) -> list[FigureCard]:
    """같은 항목의 수치 후보를 카드 하나로 합친다. 기준일이 가장 최근인 값을 채택하고(Q14), 다른 값은 차이로 남긴다.

    - 기준일이 가장 최근인 출처가 둘 이상인데 값이 다르면: 고르지 않고 판단 불가
    - 사람이 입력해야 하는 항목(config의 human_input_items)이면: "사람 입력"으로 알린다 (문서 값은 참고만)
    """
    by_item: dict[str, list[FigureCandidate]] = {}
    for candidate in candidates:
        by_item.setdefault(compact(candidate.item), []).append(candidate)

    cards = []
    for group in by_item.values():
        ordered = sorted(group, key=lambda candidate: latest_first(candidate.as_of))
        value, as_of, differences = adopt_latest(
            [DatedValue(candidate.value, candidate.as_of) for candidate in ordered],
            same_figure, "value", DifferenceKind.MISMATCH,
        )
        item = ordered[0].item
        cards.append(FigureCard(
            card_id=make_stable_id("figure", compact(item)),
            item=item,
            value=value,
            as_of=as_of,
            sources=[make_card_source(candidate.document, as_of=candidate.as_of.value) for candidate in ordered],
            differences=differences,
            problems=[HUMAN_INPUT_ITEM] if item in rules.company_figures.human_input_items else [],
        ))
    return cards


def build_figure_cards(store_dir: Path | str, rules: Rules) -> CardBuild[FigureCard]:
    """store의 회사소개서·지난 제안서·인력 현황에서 회사 수치 카드를 만든다 (저장은 하지 않음)."""
    candidates, unread_names = read_each_document(
        store_dir, set(rules.company_figures.document_types), lambda document: read_figure_candidates(document, rules),
    )
    return CardBuild(merge_figure_candidates(candidates, rules), unread_names)


# ================================================================ 커리큘럼 카드

def parse_hours(text: str) -> float | None:
    """교육 시간을 해석한다. 예: "3", "1.5시간". 숫자가 정확히 하나가 아니면 None."""
    numbers = NUMBER_PATTERN.findall(text)
    if len(numbers) != 1:
        return None
    return float(numbers[0].replace(",", ""))


def first_text_block(document: Document) -> Block | None:
    """표가 아닌 첫 글자 블록 (문서 제목으로 본다)."""
    return next((block for block in document.blocks if block.kind != "cell" and block.text), None)


def read_curriculum_card(document: Document, rules: Rules) -> CurriculumCard | None:
    """커리큘럼 문서 하나의 회차 표를 읽어 카드를 만든다. 회차를 하나도 읽지 못하면 None.

    회차 칸이 숫자인 행만 회차로 본다 (바닥글 같은 다른 행을 빼기 위해). 개정일은 문서 기준일이다.
    """
    field_by_header = labels_to_fields(rules.curriculum.table_columns.model_dump())
    sessions = []
    for rows in group_cells_by_table(document).values():
        header = find_header_row(rows, field_by_header, required_field="session")
        if header is None:
            continue
        header_row, field_by_column = header
        for row_number in sorted(rows):
            if row_number <= header_row:
                continue
            blocks_by_field = row_blocks_by_field(rows[row_number], field_by_column)
            session_blocks = blocks_by_field.get("session", [])
            if not session_blocks or parse_count(session_blocks[0].text) is None:
                continue
            sessions.append(CurriculumSession(
                number=session_blocks[0].text,
                topic=make_sourced_field(document, blocks_by_field, "topic", keep_text),
                content=make_sourced_field(document, blocks_by_field, "content", keep_text),
                hours=make_sourced_field(document, blocks_by_field, "hours", parse_hours),
            ))
    if not sessions:
        return None
    hours = [session.hours.value for session in sessions]
    title_block = first_text_block(document)
    return CurriculumCard(
        card_id=make_stable_id("curriculum", document.file.original_name),
        title=make_sourced_value(document, [title_block] if title_block else [], keep_text),
        revised=find_document_date(document, rules),
        sessions=sessions,
        total_hours=sum(hours) if all(hour is not None for hour in hours) else None,
        sources=[make_card_source(document)],
    )


def row_blocks_by_field(row_cells: dict[int, Block], field_by_column: dict[int, str]) -> dict[str, list[Block]]:
    """표 한 행의 칸을 머리글 항목별로 모은다."""
    blocks_by_field: dict[str, list[Block]] = {}
    for column, field in field_by_column.items():
        if column in row_cells:
            blocks_by_field.setdefault(field, []).append(row_cells[column])
    return blocks_by_field


def mark_latest_curriculum(cards: list[CurriculumCard]) -> list[CurriculumCard]:
    """개정일이 가장 최근인 판 하나를 최신판으로 표시한다 (Q07).

    개정일이 없는 판은 최신판인지 정할 수 없으므로 판단 불가로 알린다. 가장 최근 개정일이 같은 판이 여럿이어도 판단 불가.
    """
    dated = [card for card in cards if card.revised.value is not None]
    newest = min(dated, key=lambda card: latest_first(card.revised)).revised.value if dated else None
    newest_count = sum(card.revised.value == newest for card in dated)
    marked = []
    for card in cards:
        problems = list(card.problems)
        if card.revised.value is None:
            problems.append(CURRICULUM_UNDATED)
        elif card.revised.value == newest and newest_count > 1:
            problems.append(CURRICULUM_LATEST_TIE)
        is_latest = card.revised.value is not None and card.revised.value == newest and newest_count == 1
        marked.append(card.model_copy(update={"is_latest": is_latest, "problems": problems}))
    return marked


def build_curriculum_cards(store_dir: Path | str, rules: Rules) -> CardBuild[CurriculumCard]:
    """store의 커리큘럼 문서로 판마다 카드를 만들고 최신판을 표시한다 (저장은 하지 않음)."""
    def read_document(document: Document) -> list[CurriculumCard]:
        """커리큘럼 문서 하나 → 카드 하나 (회차가 없으면 빈 목록)."""
        card = read_curriculum_card(document, rules)
        return [card] if card else []

    cards, unread_names = read_each_document(store_dir, set(rules.curriculum.document_types), read_document)
    return CardBuild(mark_latest_curriculum(cards), unread_names)


# ================================================================ 인력 카드

class StaffCandidate(NamedTuple):
    """문서 하나에서 나온 한 사람의 값들 (카드로 합치기 전)."""
    name: str
    blocks_by_field: dict[str, list[Block]]
    as_of: SourcedValue[Period]
    document: Document


def read_staff_candidates(document: Document, rules: Rules) -> list[StaffCandidate]:
    """문서 하나에서 사람별 인력 후보를 읽는다. 표마다 모양을 보고 읽는 방법을 고른다.

    - 표 하나가 한 사람(이력서, 제안서의 사람별 표): "항목 → 값" 칸으로 읽는다.
      이름 칸의 값이 사람 이름(다른 항목 이름이 아님)이면 이 모양으로 본다.
    - 사람마다 한 행인 표(제안서 인력 표): 이름 머리글이 있는 행을 머리글로 보고 그 아래 행마다 한 사람.
    이름 칸이 없는 "항목 → 값" 표는, 문서에 그런 표가 하나뿐이면 제목 줄("이력서: 길태오", "표하람 이력서")의 이름을 쓴다.
    기준일은 문서 기준일이다.
    """
    settings = rules.staff
    field_by_label = labels_to_fields(settings.labels.model_dump())
    as_of = find_document_date(document, rules)
    candidates, nameless = [], []
    for table_key, rows in group_cells_by_table(document).items():
        table_blocks = [block for row in rows.values() for block in row.values()]
        labeled = labeled_blocks(table_blocks, field_by_label)
        labeled_name = labeled.get("name", [None])[0]
        if labeled_name is not None and compact(labeled_name.text) not in field_by_label:
            candidates.append(StaffCandidate(labeled_name.text, labeled, as_of, document))
            continue
        header = find_header_row(rows, field_by_label, required_field="name")
        if header is not None:
            header_row, field_by_column = header
            for row_number in sorted(rows):
                blocks_by_field = row_blocks_by_field(rows[row_number], field_by_column)
                name_blocks = blocks_by_field.get("name", [])
                if row_number > header_row and name_blocks and name_blocks[0].text:
                    candidates.append(StaffCandidate(name_blocks[0].text, blocks_by_field, as_of, document))
            continue
        if labeled and "name" not in labeled:
            nameless.append(labeled)
    if len(nameless) == 1:
        name_block = find_name_in_title(document, rules)
        if name_block is not None:
            candidates.append(StaffCandidate(name_block.text, {**nameless[0], "name": [name_block]}, as_of, document))
    return candidates


def find_name_in_title(document: Document, rules: Rules) -> Block | None:
    """제목 줄에서 사람 이름을 찾는다. 예: "이력서: 길태오" → 길태오, "표하람 이력서" → 표하람.

    이름은 값 부분만 담은 블록으로 돌려준다(근거 인용이 원문의 일부가 되게). 찾지 못하면 None.
    """
    settings = rules.staff
    title_block = first_text_block(document)
    if title_block is None:
        return None
    match = LABELED_LINE_PATTERN.match(title_block.text)
    if match and compact(match.group(1)) in {compact(label) for label in settings.name_line_labels}:
        return value_part_block(title_block, match.start(2), match.end(2))
    remainder = title_block.text
    for word in settings.title_words:
        remainder = remainder.replace(word, " ")
    remainder = remainder.strip(" :_-")
    if remainder and remainder != title_block.text.strip() and " " not in remainder:
        start = title_block.text.index(remainder)
        return value_part_block(title_block, start, start + len(remainder))
    return None


def same_text_or_contained(first: str, second: str) -> bool:
    """띄어쓰기를 무시하고 같거나 한쪽이 다른 쪽을 포함하면 같은 값으로 본다.

    예: 경력 "6년"과 "6년(교육과정 운영·교육생 관리)"은 같은 내용을 자세히 적은 것이다.
    """
    first, second = compact(first), compact(second)
    return first in second or second in first


def merge_staff_candidates(candidates: list[StaffCandidate], rules: Rules) -> list[StaffCard]:
    """같은 이름의 인력 후보를 한 사람의 카드로 합친다. 항목마다 기준일이 가장 최근인 값을 채택한다(Q14, Q22)."""
    by_name: dict[str, list[StaffCandidate]] = {}
    for candidate in candidates:
        by_name.setdefault(compact(candidate.name), []).append(candidate)

    cards = []
    for group in by_name.values():
        fields, differences = {}, []
        for field in STAFF_FIELDS:
            value, _, field_differences = adopt_latest(
                [DatedValue(make_sourced_field(candidate.document, candidate.blocks_by_field, field, keep_text), candidate.as_of)
                 for candidate in group],
                same_text_or_contained, field, DifferenceKind.WORDING,
            )
            fields[field] = value
            differences.extend(field_differences)
        ordered = sorted(group, key=lambda candidate: latest_first(candidate.as_of))
        cards.append(StaffCard(
            card_id=make_stable_id("staff", compact(group[0].name)),
            name=group[0].name,
            sources=[
                make_card_source(candidate.document, candidate.blocks_by_field["name"][0].location, candidate.as_of.value)
                for candidate in ordered
            ],
            differences=differences,
            **fields,
        ))
    return cards


def build_staff_cards(store_dir: Path | str, rules: Rules) -> CardBuild[StaffCard]:
    """store의 이력서와 지난 제안서 인력 표에서 사람별 인력 카드를 만든다 (저장은 하지 않음).

    사람을 하나도 읽지 못한 문서(이력서든 제안서든)는 읽지 못한 문서로 돌려준다.
    """
    candidates, unread_names = read_each_document(
        store_dir, set(rules.staff.document_types), lambda document: read_staff_candidates(document, rules),
    )
    return CardBuild(merge_staff_candidates(candidates, rules), unread_names)


# ================================================================ 과거 입찰 결과 (참고 정보, 판정에 쓰지 않음)

def project_key(original_name: str) -> str:
    """결과 통보와 평가의견을 잇는 사업 이름: 파일명(확장자 제외)의 마지막 "_" 뒤.

    예: "04_결과자료/결과통보_02_탈락_이러닝플랫폼구축.txt" → "이러닝플랫폼구축"
    """
    return compact(Path(original_name).stem.rsplit("_", 1)[-1])


def find_outcome(document: Document, rules: Rules) -> SourcedValue[str]:
    """결과 통보에서 선정/탈락을 정한다. 확실할 때만 정하고, 아니면 판단 불가로 넘긴다.

    - 줄마다 결과 표현(config의 outcome_keywords)을 본다. 한 줄에 두 표현이 다 있으면 설정의 앞 것을 쓴다
      (예: "선정되지 못하였습니다"는 탈락).
    - 표현이 있는 줄들이 모두 같은 결과면: 그 결과, 근거는 그 줄들
    - 줄마다 결과가 엇갈리면: 판단 불가, 근거로 엇갈린 줄들을 남긴다
    - 본문에 없으면 파일명으로 정하고 "파일명 기준"으로 남긴다. 파일명에도 없으면 판단 불가.
    """
    keywords = rules.bid_results.outcome_keywords
    matched = [(first_keyword_match(block.text, keywords), block) for block in document.blocks]
    matched = [(outcome, block) for outcome, block in matched if outcome]
    evidence = [make_evidence(document, block) for _, block in matched]
    outcomes = {outcome for outcome, _ in matched}
    if len(outcomes) == 1:
        return SourcedValue(value=outcomes.pop(), evidence=evidence)
    if len(outcomes) > 1:
        return SourcedValue(evidence=evidence, problem=OUTCOME_CONFLICT)
    outcome = first_keyword_match(Path(document.file.original_name).name, keywords)
    if outcome:
        return SourcedValue(value=outcome, problem=OUTCOME_FROM_FILE_NAME)
    return SourcedValue(problem=OUTCOME_MISSING)


def read_item_opinions(document: Document, rules: Rules) -> list[ItemOpinion]:
    """평가의견 표에서 "평가 항목 → 의견" 행들을 읽는다.

    첫 칸이 머리글(config의 opinion_table_headers)인 행을 찾고, 같은 표의 그 아래 행마다
    첫 칸을 항목, 둘째 칸을 의견으로 읽는다. 항목이 빈 행은 건너뛴다.
    """
    headers = {compact(header) for header in rules.bid_results.opinion_table_headers}
    cells = {position: document.blocks[index] for position, index in table_cells_by_position(document.blocks).items()}
    header_rows = sorted(
        (table, row) for (table, row, column), block in cells.items() if column == 0 and compact(block.text) in headers
    )
    opinions = []
    for table, header_row in header_rows:
        row = header_row + 1
        while (table, row, 0) in cells:
            item_block, opinion_block = cells[(table, row, 0)], cells.get((table, row, 1))
            if item_block.text:
                opinion_blocks = [opinion_block] if opinion_block else []
                opinion = make_sourced_value(document, opinion_blocks, keep_text, [item_block])
                opinions.append(ItemOpinion(item=item_block.text, opinion=opinion))
            row += 1
    return opinions


def build_bid_results(store_dir: Path | str, rules: Rules) -> CardBuild[BidResult]:
    """결과 통보와 평가의견을 읽어 과거 입찰 결과 목록을 만든다 (저장은 하지 않음).

    같은 사업 이름(project_key)의 결과 통보와 평가의견을 하나로 잇는다.
    평가의견만 있고 결과 통보가 없으면 결과를 빈칸으로 두고 "연결 안 됨"을 남긴다.
    결과 통보에서 아무 값도 읽지 못하면 읽지 못한 문서로 돌려준다.
    """
    settings = rules.bid_results
    notice_labels = labels_to_fields(settings.labels.model_dump(include={"notice_date", "subject"}))
    evaluation_labels = labels_to_fields(settings.labels.model_dump(include={"evaluation_result"}))
    evaluations = {
        project_key(document.file.original_name): document
        for document in load_documents_by_type(store_dir, set(settings.evaluation_document_types))
    }

    results, unread_names, linked_keys = [], [], set()
    for notice in load_documents_by_type(store_dir, set(settings.notice_document_types)):
        key = project_key(notice.file.original_name)
        values = labeled_blocks(notice.blocks, notice_labels)
        outcome = find_outcome(notice, rules)
        if not values and outcome.value is None:
            unread_names.append(notice.file.original_name)
            continue
        result = BidResult(
            result_id=make_stable_id("result", key),
            project_key=key,
            notice_date=make_sourced_field(notice, values, "notice_date", parse_single_date),
            subject=make_sourced_field(notice, values, "subject", keep_text),
            outcome=outcome,
            sources=[make_card_source(notice)],
        )
        evaluation = evaluations.get(key)
        if evaluation:
            linked_keys.add(key)
            result = add_evaluation(result, evaluation, evaluation_labels, rules)
        results.append(result)

    for key, evaluation in evaluations.items():
        if key in linked_keys:
            continue
        result = BidResult(result_id=make_stable_id("result", key), project_key=key, sources=[], problems=[UNLINKED_EVALUATION])
        results.append(add_evaluation(result, evaluation, evaluation_labels, rules))
    return CardBuild(results, unread_names)


def add_evaluation(
    result: BidResult, evaluation: Document, evaluation_labels: dict[str, str], rules: Rules
) -> BidResult:
    """결과에 평가의견(평가 결과 원문, 항목별 의견)과 그 출처를 더한다."""
    values = labeled_blocks(evaluation.blocks, evaluation_labels)
    return result.model_copy(update={
        "evaluation_result": make_sourced_field(evaluation, values, "evaluation_result", keep_text),
        "opinions": read_item_opinions(evaluation, rules),
        "sources": result.sources + [make_card_source(evaluation)],
    })


def count_repeated_opinion_items(results: list[BidResult]) -> list[tuple[str, int]]:
    """여러 입찰에서 두 번 이상 지적된 평가 항목과 횟수. 많은 순서, 같으면 처음 나온 순서.

    항목 이름은 띄어쓰기를 무시하고 비교하며, 처음 나온 표기로 돌려준다. 의견 내용은 비교하지 않는다(원문은 결과에서 본다).
    """
    counts: dict[str, int] = {}
    display_names: dict[str, str] = {}
    for result in results:
        # 한 입찰 안에서 같은 항목이 두 번 나와도 한 번으로 센다
        items_in_result = {compact(opinion.item): opinion.item for opinion in result.opinions}
        for item_key, item_name in items_in_result.items():
            display_names.setdefault(item_key, item_name)
            counts[item_key] = counts.get(item_key, 0) + 1
    repeated = [(display_names[item_key], count) for item_key, count in counts.items() if count >= 2]
    return sorted(repeated, key=lambda pair: -pair[1])



# ---------------------------------------------------------------- 저장·읽기

def save_cards(store_dir: Path | str, file_name: str, cards: list[Record]) -> None:
    """카드 목록을 store/<file_name>(jsonl, 한 줄에 카드 하나)으로 저장한다. 언제든 다시 만들 수 있는 자동 결과다."""
    lines = [card.model_dump_json(exclude_defaults=True) + "\n" for card in cards]
    (Path(store_dir) / file_name).write_text("".join(lines), encoding="utf-8")


def load_cards(store_dir: Path | str, file_name: str, card_model: type[CardType]) -> list[CardType]:
    """store/<file_name>을 읽어 검증된 카드 목록으로 돌려준다. 없으면 빈 목록.

    예: load_cards(store, PERFORMANCE_CARDS_FILE, PerformanceCard)
    """
    cards_path = Path(store_dir) / file_name
    if not cards_path.exists():
        return []
    lines = cards_path.read_text(encoding="utf-8").splitlines()
    return [card_model.model_validate_json(line) for line in lines if line]


# ---------------------------------------------------------------- 세 묶음을 한 번에

def build_all_cards(store_dir: Path | str, rules: Rules) -> dict[str, CardBuild]:
    """실적 카드, 인증·수상 카드, 과거 입찰 결과를 한 번에 만든다. 돌려주는 값: 묶음 이름 → 만든 결과."""
    return {
        PERFORMANCE: build_performance_cards(store_dir, rules),
        CERTIFICATION: build_certification_cards(store_dir, rules),
        BID_RESULTS: build_bid_results(store_dir, rules),
        FIGURES: build_figure_cards(store_dir, rules),
        CURRICULA: build_curriculum_cards(store_dir, rules),
        STAFF: build_staff_cards(store_dir, rules),
    }


def save_all_cards(store_dir: Path | str, builds: dict[str, CardBuild]) -> None:
    """세 묶음의 자동 결과를 store에 jsonl로 저장한다 (다음 단계와 다른 도구가 읽을 수 있게)."""
    for collection, build in builds.items():
        save_cards(store_dir, COLLECTION_FILES[collection], build.cards)
