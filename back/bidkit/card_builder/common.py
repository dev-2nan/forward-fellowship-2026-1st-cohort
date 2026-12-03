"""여러 카테고리가 같이 쓰는 것: 상수, ID·출처, 문서 골라 읽기, 근거가 붙은 값, 값 비교, 최신값 채택,
문서 기준일, LLM 인용 확인, 저장·읽기.

블록·표 읽기와 값 해석(날짜, 금액 등)은 카드 밖에서도 쓰므로 reading/block_tools.py에 있다."""
from __future__ import annotations

import datetime
import hashlib
import re
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any, Generic, NamedTuple, TypeVar

from ..config import Rules
from ..reading.block_tools import (
    PAIR_TABLE,
    PRECISION_ORDER,
    STANDALONE_DATE_PATTERN,
    compact,
    count_outside_paragraphs,
    find_labeled_values,
    group_cells_by_table,
    mask_with_evidence,
    parse_period,
    read_table,
)
from ..reading.document_outline import display_condition
from ..reading.read_files import load_documents_by_type
from ..schemas import (
    Amount,
    Block,
    CardSource,
    Difference,
    DifferenceKind,
    Document,
    Evidence,
    Grade,
    Location,
    Period,
    QuotedValue,
    Record,
    SourcedValue,
    Validity,
    VatStatus,
)

if TYPE_CHECKING:   # 실적 파일이 이 파일을 쓰므로 타입 표시에만 부른다
    from .performance import PerformanceCandidate

ValueType = TypeVar("ValueType")
CardType = TypeVar("CardType", bound=Record)

# 사람이 확인할 점(problem)은 모두 "종류: 설명" 모양이다. 종류로 모아 "확인할 것" 목록을 만든다(card_builder의 collect_todo).
# 사람은 카드를 고치지 않고 원본 파일을 확인·수정한 뒤 다시 실행한다.
# - 판단 불가: 규칙으로 하나로 정할 수 없음
# - 해석 실패: 원문은 있으나 값으로 읽지 못함
# - 파일명 기준: 본문 근거 없이 파일명으로 정함 → 맞는지 확인
# - 연결 안 됨: 이어야 할 짝을 찾지 못함
UNDECIDED = "판단 불가"
PARSE_FAILED = "해석 실패: 원문은 있으나 해석하지 못함"
MULTIPLE_CELLS = f"{UNDECIDED}: 같은 항목에 해당하는 칸이 여러 개"

DATE_FROM_FILE_NAME = "파일명 기준: 문서 안에 날짜가 없어 파일명으로 기준일을 정함"
DATE_FROM_FILE_TIME = "파일 수정일 기준: 문서 안과 파일명에 날짜가 없어 파일의 수정한 날짜로 기준일을 정함"
LATEST_DATE_TIE = f"{UNDECIDED}: 기준일이 같은 출처들의 값이 다름"
FILE_NAME_YEAR_MONTH_PATTERN = re.compile(r"(?<!\d)(\d{2})(0[1-9]|1[0-2])(?!\d)")   # 파일명의 2512 → 2025-12
FILE_NAME_YEAR_PATTERN = re.compile(r"(?<!\d)(20\d{2})(?!\d)")                    # 파일명의 (2025), _2025

# 카드 묶음 이름과 저장 파일
PERFORMANCE = "실적"
CERTIFICATION = "인증·수상"
BID_RESULTS = "결과 피드백"
FIGURES = "필수 정보"
CURRICULA = "커리큘럼"
STAFF = "인적 정보"
REQUIREMENTS = "진입 요구 조건"

# 회사 정보 카테고리 → 그 카테고리의 카드 묶음. 묶음은 데이터 모양(카드 종류)이 다를 때만 나눈다.
# ①~④ 실적·수상은 카드의 근거 등급(Grade)으로 나뉜다. ⑥ 진입 요구 조건은 공고 파서가 채운다.
CATEGORIES = {
    "실적·수상": [PERFORMANCE, CERTIFICATION],     # ①~④ 원본 증빙 / 엑셀 정리 / 지난 제안서 / 기타 문서
    "필수 정보": [FIGURES, CURRICULA],             # ⑤ 같은 항목은 최근 날짜의 값
    "진입 요구 조건": [REQUIREMENTS],              # ⑥ 샘플 공고의 요구 항목, 지난 제안서의 요구 → 대응
    "인적 정보": [STAFF],                          # ⑦ 사람별·항목별 최근 날짜의 값
    "결과 피드백": [BID_RESULTS],                  # ⑧ 지난 제안서 결과와 평가의견 (참고)
}


# ================================================================ 공통: 여러 카드가 같이 쓰는 것

# ---------------------------------------------------------------- ID, 출처, 증명 문서

def make_stable_id(prefix: str, key: str) -> str:
    """내용(key)으로 만드는 ID. 다시 만들어도 내용이 같으면 같은 ID가 나온다 (확인할 것과 판단 결과가 같은 카드를 가리키게)."""
    return f"{prefix}-" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:10]


def make_card_source(
    origin: Document | PerformanceCandidate,
    location: Location | None = None,
    as_of: Period | None = None,
    extracted_by: str | None = None,
) -> CardSource:
    """카드의 출처 하나. origin은 추출 결과(Document)나 실적 후보처럼 파일 정보를 가진 것이다.

    extracted_by(읽은 방법)를 주지 않으면 실적 후보는 후보의 것을, 문서는 "코드"를 쓴다.
    """
    file = origin.file if isinstance(origin, Document) else origin
    if extracted_by is None:
        extracted_by = getattr(origin, "extracted_by", "코드") if not isinstance(origin, Document) else "코드"
    return CardSource(
        file_id=file.file_id,
        original_name=file.original_name,
        document_type=file.document_type,
        location=location,
        as_of=as_of,
        extracted_by=extracted_by,
    )


def proof_document_types(rules: Rules, card_kind: str) -> set[str]:
    """카드 종류(실적, 인증·수상)마다 원본 증명 문서로 보는 문서 유형들 (config.toml의 proof_documents)."""
    return set(rules.proof_documents.get(card_kind, []))


def evidence_grade(document_types: list[str], rules: Rules, card_kind: str) -> Grade:
    """출처 문서 유형들 가운데 가장 강한 근거 등급 (① 원본 증빙 > ② 엑셀 정리 > ③ 지난 제안서 > ④ 기타 문서).

    card_kind는 proof_documents의 카드 종류(실적, 인증·수상)다. 등급별 문서 유형은 config.toml의 proof_documents, grades.
    """
    types = set(document_types)
    if types & proof_document_types(rules, card_kind):
        return Grade.ORIGINAL
    if types & set(rules.grades.summary_document_types):
        return Grade.SUMMARY
    if types & set(rules.grades.proposal_document_types):
        return Grade.PROPOSAL
    return Grade.OTHER


def shape_rules_for(document: Document, rules: Rules) -> Rules | None:
    """표 모양을 보고 표를 고르는 문서(공고·지난 제안서)면 rules, 아니면 None.

    회사 자료(엑셀, 증빙, 이력서)는 문서 유형으로 읽는 방법이 정해져 있어 None이다.
    """
    return rules if document.file.document_type in rules.tables.shape_document_types else None


def pair_table_cell_indexes(document: Document, rules: Rules) -> set[int]:
    """항목 표("이름 | 값")에 든 칸의 블록 순번들."""
    index_of = {id(block): index for index, block in enumerate(document.blocks)}
    outside = count_outside_paragraphs(document.blocks)
    return {
        index_of[id(cell)]
        for rows in group_cells_by_table(document.blocks).values()
        if read_table(rows, rules, outside).shape == PAIR_TABLE
        for row in rows.values() for cell in row.values()
    }


def read_each_document(
    store_dir: Path | str,
    document_types: set[str],
    read_document: Callable[[Document], list[ValueType]],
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


# ---------------------------------------------------------------- 근거가 붙은 값 만들기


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


def value_text(value: SourcedValue, blank: str = "-", for_llm: bool = False, limit: int = 0) -> str:
    """근거가 붙은 값을 글자로. 빈칸이면 blank. LLM에 보낼 때는 근거의 개인정보 표시로 가리고, limit이 있으면 줄인다
    (실무자 화면에는 개인정보도 그대로)."""
    if value.value is None:
        return blank
    text = display_value(value.value)
    if for_llm:
        text = mask_with_evidence(text, value.evidence)
    return text if not limit or len(text) <= limit else text[:limit] + "…"


GRADE_MARKS = {Grade.ORIGINAL: "①", Grade.SUMMARY: "②", Grade.PROPOSAL: "③", Grade.OTHER: "④"}


def card_origin(collection: str, card) -> str:
    """카드의 원래 8가지 분류 표시. 예: "① 원본 증빙", "⑤ 필수 정보", "⑥ 대응 사례"."""
    if collection in (PERFORMANCE, CERTIFICATION):
        return f"{GRADE_MARKS[card.grade]} {card.grade}"
    return {FIGURES: "⑤ 필수 정보", CURRICULA: "⑤ 필수 정보", REQUIREMENTS: "⑥ 대응 사례",
            STAFF: "⑦ 인적 정보", BID_RESULTS: "⑧ 결과 피드백"}.get(collection, collection)


def card_source_types(card) -> str:
    """카드에 합쳐진 출처들의 문서 유형. 예: "실적증명서, 실적 정리, 지난 제안서"."""
    return ", ".join(dict.fromkeys(source.document_type for source in card.sources))


def card_summary(collection: str, card, for_llm: bool = False, short: bool = False) -> str:
    """카드 한 줄 요약. 명령줄 목록, LLM에 보내는 회사 카드 목록, 판정 보고서의 카드 제목줄(short)이 같이 쓴다.

    - 명령줄: 분류·등급·출처 문서 유형(지난 제안서에만 있는 실적 등이 보이게)과 사람 이름까지 넣는다.
    - LLM (for_llm): 사람 이름·출처 파일을 빼고, 개인정보를 가리고, 긴 글자를 줄인다.
    - 화면 제목줄 (short): 카드 내용만. 분류·등급·출처는 보고서의 다른 칸(category, origin, card.sources)에 있어서 빼고,
      빈 값("유효기간 -")과 모르는 VAT("(VAT 모름)")도 뺀다.
    """
    def value(field_value: SourcedValue, limit: int = 0, blank: str = "-") -> str:
        """값 하나."""
        text = value_text(field_value, blank, for_llm, limit if for_llm else 0)
        return text.removesuffix(f" (VAT {VatStatus.UNKNOWN})") if short else text

    def named(name: str, field_value: SourcedValue, limit: int = 0) -> str:
        """이름 붙은 값 하나 (short에서 값이 없으면 빈 글자라 빠진다)."""
        text = value(field_value, limit)
        return "" if short and text == "-" else f"{name} {text}"

    def head(*parts: str) -> list[str]:
        """맨 앞의 분류·등급 (short에서는 뺌)."""
        return [] if short else list(parts)

    sources = [] if for_llm or short else [f"출처: {card_source_types(card)}"]
    if collection == PERFORMANCE:
        parts = [*head("실적", card.grade), named("발주처", card.client), value(card.title), named("기간", card.period),
                 named("금액", card.amount), *sources]
    elif collection == CERTIFICATION:
        name = " ".join(part for part in (value(card.title), value(card.name)) if part != "-") or "-"
        parts = [*head("인증·수상", card.grade), card.kind, name, named("유효기간", card.validity), *sources]
    elif collection == FIGURES:
        parts = [*head("필수 정보"), f"{card.item}: {value(card.value)}", named("기준", card.as_of)]
    elif collection == STAFF:
        role = card.position if card.position.value is not None or short else card.affiliation
        parts = [*head("인적 정보"), "인력" if for_llm else card.name, value(role), value(card.specialty),
                 named("경력", card.career, 120), *sources]
    elif collection == CURRICULA:
        hours = "-" if card.total_hours is None else f"{card.total_hours:g}시간"
        parts = [*head("커리큘럼"), "최신판" if card.is_latest else "이전 판", value(card.title),
                 named("개정", card.revised), f"{len(card.sessions)}회차", hours] \
            + ([] if for_llm or short else [card.sources[0].original_name])
    elif collection == REQUIREMENTS and card.kind == "대응 사례":
        parts = [*head("대응 사례"), f"{value(card.requirement, 80)} → {value(card.response, 160)}"]
    elif collection == REQUIREMENTS:
        conditions = ", ".join(display_condition(condition) for condition in card.conditions)
        parts = [card.kind, value(card.category, blank="종류 없음"), ",".join(card.subjects) or "-",
                 value(card.requirement)[:60] + (f" {{{conditions}}}" if conditions else "")] \
            + ([] if for_llm or short else [card.sources[0].original_name.split("/")[-1]])
    else:
        items = ", ".join(opinion.item for opinion in card.opinions)
        parts = [*head("결과 피드백"), value(card.outcome), value(card.notice_date), value(card.subject)] \
            + ([f"평가 항목: {items}"] if items else [])
    return " | ".join(str(part) for part in parts if not short or part not in ("", "-"))


def difference_of(field: str, kind: DifferenceKind, value: SourcedValue) -> Difference:
    """채택하지 않은 다른 값 하나의 차이: 사람이 읽는 값 글자와 그 근거."""
    return Difference(field=field, kind=kind, other_value=display_value(value.value), evidence=value.evidence)


def first_value(values: list[SourcedValue]) -> SourcedValue:
    """값이 있는 첫 출처의 값. 모두 없으면 해석하지 못한 원문이라도 보이게 근거가 있는 첫 것, 그것도 없으면 빈칸."""
    return next((value for value in values if value.value is not None),
                next((value for value in values if value.evidence), SourcedValue()))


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


class CardBuild(NamedTuple, Generic[CardType]):
    """카드를 만든 결과. 모든 묶음이 같이 쓴다."""
    cards: list[CardType]
    unread_names: list[str]        # 읽을 대상인데 카드(후보)를 만들지 못한 문서
    pending_llm: list[str] = []    # LLM 작업이 필요한데 아직 실행하지 않은 문서·묶음 (env build --llm)
    llm_problems: list[tuple[str, str]] = []   # (대상, "종류: 설명") LLM 결과를 쓰지 못한 까닭 (예: 인용이 원문에 없음)


# ================================================================ 인증·수상 카드


QUOTE_NOT_FOUND = f"{UNDECIDED}: AI가 준 인용을 원문에서 찾지 못함 (값을 쓰지 않음)"


def verify_quoted(
    document: Document,
    quoted: QuotedValue | None,
    parse: Callable[[str], ValueType | None],
) -> SourcedValue[ValueType]:
    """LLM이 준 값의 인용을 확인해 근거가 붙은 값으로 바꾼다 (지어낸 값을 막는 장치).

    - 인용이 비었거나, 블록 번호가 없거나, 그 블록 글자에 인용이 없으면: 값을 쓰지 않고 판단 불가
    - 값은 인용 안에 있어야 한다 (원문 글자 그대로)
    - 값을 해석하지 못하면: 근거는 남기고 해석 실패
    띄어쓰기는 무시하고 비교한다. 근거는 그 블록 전체다.
    """
    if quoted is None:
        return SourcedValue()
    if not 0 <= quoted.block < len(document.blocks):
        return SourcedValue(problem=QUOTE_NOT_FOUND)
    block = document.blocks[quoted.block]
    quote_found = bool(compact(quoted.quote)) and compact(quoted.quote) in compact(block.text)
    value_in_quote = compact(quoted.value) in compact(quoted.quote)
    if not quote_found or not value_in_quote:
        return SourcedValue(problem=QUOTE_NOT_FOUND)
    evidence = [make_evidence(document, block)]
    value = parse(quoted.value)
    if value is None:
        return SourcedValue(evidence=evidence, problem=PARSE_FAILED)
    return SourcedValue(value=value, evidence=evidence)


# ================================================================ 문서 기준일

def find_document_date(document: Document, rules: Rules, file_time: bool = False) -> SourcedValue[Period]:
    """문서의 기준일. 인력·회사 수치처럼 "기준일이 가장 최근인 값"을 쓸 때 값 옆에 날짜가 없으면 이것을 쓴다.

    찾는 순서 (config.toml의 document_dates)
    1. 앞부분 문단·줄 가운데 날짜만 있는 줄 (제안서 표지의 날짜)
    2. 기준일 말(개정, 작성일 등)이 들어 있는 줄의 날짜
    3. 파일명의 날짜 (예: _2512 → 2025-12, (2025) → 2025년). 근거 줄이 없으므로 "파일명 기준"으로 남긴다.
    4. file_time이면 파일의 수정한 날짜 (인력: 날짜를 적지 않은 이력서도 제안서와 최근 날짜를 비교하도록).
       문서 속성(작성일·수정일)은 서식 파일의 날짜가 남거나(.docx) 없는(.hwpx) 경우가 많아 쓰지 않는다. "파일 수정일 기준"으로 남긴다.
    모두 없으면 빈칸.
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
    if file_time and document.file.modified_ns:
        modified = datetime.datetime.fromtimestamp(document.file.modified_ns / 1e9).date()
        return SourcedValue(value=Period(start=modified, end=modified, precision="day"), problem=DATE_FROM_FILE_TIME)
    return SourcedValue()


def latest_first(as_of: SourcedValue[Period]) -> tuple[bool, int]:
    """"기준일이 가장 최근인 것부터" 정렬할 때 쓰는 열쇠. 기준 기간의 끝날로 비교하고, 기준일이 없는 것은 맨 뒤로 간다."""
    if as_of.value is None:
        return (True, 0)
    return (False, -as_of.value.end.toordinal())


WEAK_DATES = (DATE_FROM_FILE_NAME, DATE_FROM_FILE_TIME)   # 늘 믿을 수는 없는 기준일 (문서 안에 적힌 날짜가 아님)


def trusted_date_first(as_of: SourcedValue[Period]) -> tuple[bool, bool, int]:
    """문서 안에 적힌 기준일을 먼저, 그다음 파일명·파일 수정일로 정한 기준일, 기준일 없는 것은 맨 뒤.
    같은 무리 안에서는 최근인 것부터 (인력에서 쓴다)."""
    missing, newest = latest_first(as_of)
    return (missing, as_of.problem in WEAK_DATES, newest)


class DatedValue(NamedTuple):
    """출처 하나가 적은 값과 그 출처의 기준일."""
    value: SourcedValue
    as_of: SourcedValue[Period]


def adopt_latest(
    dated_values: list[DatedValue], same: Callable[[Any, Any], bool], field: str, difference_kind: DifferenceKind,
    order: Callable[[DatedValue], tuple] | None = None,
) -> tuple[SourcedValue, SourcedValue[Period], list[Difference]]:
    """여러 출처의 값 가운데 기준일이 가장 최근인 값을 채택한다 (회사 수치, 인력이 같이 쓴다. Q14, Q22).

    돌려주는 값: (채택한 값, 그 기준일, 다른 값들의 차이).
    - 값이 없는 출처는 비교에서 뺀다. 모두 없으면 해석하지 못한 원문이라도 보이게 그것을 둔다.
    - 기준일이 같은 최신 출처들의 값이 다르면 고르지 않고 판단 불가로 둔다 (엇갈린 값을 근거로 남김).
    - same은 두 값이 같은지 보는 함수다 (예: 수치는 숫자로, 글자는 띄어쓰기를 무시하고).
    - order를 주면 그 순서의 맨 앞을 채택한다 (기본은 기준일이 최근인 순, 인력은 trusted_date_first).
    """
    filled = [dated for dated in dated_values if dated.value.value is not None]
    if not filled:
        return first_value([dated.value for dated in dated_values]), SourcedValue(), []
    ordered = sorted(filled, key=order or (lambda dated: latest_first(dated.as_of)))
    adopted = ordered[0]
    value = adopted.value
    latest = [dated for dated in ordered if dated.as_of.value == adopted.as_of.value]
    if adopted.as_of.value is not None and any(not same(dated.value.value, adopted.value.value) for dated in latest[1:]):
        value = SourcedValue(evidence=[evidence for dated in latest for evidence in dated.value.evidence], problem=LATEST_DATE_TIE)
    differences = merge_same_differences([
        difference_of(field, difference_kind, dated.value)
        for dated in ordered[1:]
        if not same(dated.value.value, adopted.value.value)
    ])
    return value, adopted.as_of, differences


def first_text_block(document: Document) -> Block | None:
    """표가 아닌 첫 글자 블록 (문서 제목으로 본다)."""
    return next((block for block in document.blocks if block.kind != "cell" and block.text), None)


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
