"""실적 카드 (카테고리 ①~④의 실적): 실적 표(엑셀, 지난 제안서)와 실적증명서에서 후보를 뽑아 같은 실적끼리 합친다."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

from ..blocks import (
    PARENTHESES_PATTERN,
    TableRecord,
    compact,
    compact_without_parentheses,
    detect_vat,
    labels_to_fields,
    parse_amount,
    parse_count,
    parse_period,
    table_records,
    units_longest_first,
)
from ..cards import (
    Amount,
    Difference,
    DifferenceKind,
    PerformanceCandidate,
    PerformanceCard,
    Period,
    SourcedValue,
    VatStatus,
)
from ..records import Block, Document
from ..rules import Rules
from .common import (
    PERFORMANCE,
    UNDECIDED,
    CardBuild,
    ValueType,
    display_value,
    evidence_grade,
    keep_text,
    labeled_blocks,
    make_card_source,
    make_sourced_field,
    make_stable_id,
    merge_same_differences,
    proof_document_types,
    read_each_document,
    same_period,
    shape_rules_for,
)

PERFORMANCE_CARDS_FILE = "performance_cards.jsonl"
CARD_FIELDS = ["client", "title", "period", "amount", "participants", "content", "note"]
TEXT_FIELDS = {"client", "title", "content", "note"}
AMBIGUOUS_CLIENT = f"{UNDECIDED}: 사업명이 비슷한 후보가 서로 다른 고객의 실적에 맞아 합치지 않음"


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
    for record in table_records(document.blocks, field_by_header, "title", shape_rules_for(document, rules)):
        candidate = make_row_candidate(document, rules, record)
        if candidate:
            candidates.append(candidate)
    return candidates


def make_row_candidate(document: Document, rules: Rules, record: TableRecord) -> PerformanceCandidate | None:
    """엑셀 한 행으로 실적 후보를 만든다. 알려진 항목이 모두 비어 있으면 None."""
    header_cells, field_by_column = record.header_cells, record.field_by_column
    blocks_by_field = dict(record.blocks_by_field)   # 아래에서 "period"를 더하므로 사본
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
    증명서를 읽지 못하면 그 실적이 원본 증빙이 아닌 등급으로 보일 수 있기 때문이다.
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


# ---------------------------------------------------------------- 카드 만들기

def make_card_id(candidates: list[PerformanceCandidate]) -> str:
    """카드 ID. 묶음 안 후보들의 (고객, 사업명, 시작 연월) 가운데 가장 앞서는 것으로 만든다.

    파일을 다시 처리해도 내용이 같으면 같은 ID가 나온다. 새 출처가 합쳐져 가장 앞서는 값이 바뀌면 ID도 바뀔 수 있다.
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
        grade=evidence_grade([candidate.document_type for candidate in candidates], rules, PERFORMANCE),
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


def build_performance_cards(
    store_dir: Path | str, rules: Rules, extra_candidates: list[PerformanceCandidate] | None = None,
) -> CardBuild[PerformanceCard]:
    """store의 1단계 결과에서 실적 후보를 뽑아 카드까지 만든다 (저장은 하지 않음).

    extra_candidates는 다른 곳(지난 제안서 A2)에서 읽은 실적이다. 같은 실적 찾기 규칙으로 엑셀·증빙 카드와 합친다.
    """
    scan = find_performance_candidates(store_dir, rules)
    return CardBuild(merge_performance_candidates(scan.candidates + list(extra_candidates or []), rules), scan.unread_names)
