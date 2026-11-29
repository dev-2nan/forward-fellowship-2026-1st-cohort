"""필수 정보 (카테고리 ⑤): 회사 수치(기준일이 가장 최근인 값)와 커리큘럼(최신판 표시)."""
from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

from ..blocks import (
    NUMBER_PATTERN,
    PAIR_TABLE,
    PARENTHESES_PATTERN,
    compact,
    count_outside_paragraphs,
    find_labeled_spans,
    group_cells_by_table,
    labels_to_fields,
    parse_count,
    parse_period,
    read_table,
    table_records,
    value_part_block,
)
from ..cards import (
    CurriculumCard,
    CurriculumSession,
    Difference,
    DifferenceKind,
    FigureCard,
    Period,
    SourcedValue,
)
from ..records import Block, Document
from ..rules import Rules
from .common import (
    UNDECIDED,
    CardBuild,
    DatedValue,
    adopt_latest,
    display_value,
    find_document_date,
    first_text_block,
    keep_text,
    latest_first,
    make_card_source,
    make_evidence,
    make_sourced_field,
    make_sourced_value,
    make_stable_id,
    merge_same_differences,
    pair_table_cell_indexes,
    read_each_document,
    same_period,
    shape_rules_for,
)

CURRICULUM_UNDATED = f"{UNDECIDED}: 개정일이 없어 최신판인지 정할 수 없음 (Q07: 개정일 필수)"
CURRICULUM_LATEST_TIE = f"{UNDECIDED}: 가장 최근 개정일이 같은 판이 여럿"


# ================================================================ 회사 수치 카드

class FigureCandidate(NamedTuple):
    """문서 하나에서 나온 회사 수치 하나 (카드로 합치기 전)."""
    item: str
    value: SourcedValue[str]
    as_of: SourcedValue[Period]
    document: Document
    new_label: bool = False        # 설정(company_figures.items)에 없는 이름 칸에서 읽음 (회사 정보 표의 새 항목)


NEW_FIGURE_ITEM = ("새 항목: 설정(company_figures.items)에 없는 이름으로 회사 정보 표에서 읽음 "
                   "(같은 뜻의 항목이 이미 있으면 그 항목의 이름 목록에 더함)")


def read_figure_candidates(document: Document, rules: Rules) -> list[FigureCandidate]:
    """문서 하나에서 회사 수치 후보를 읽는다.

    1. "기준" 칸이 있는 표: 머리글(항목·수치·기준) 아래 모든 행. 기준일은 그 행의 기준 칸.
    2. "항목 → 값" 칸·줄: config의 items에 적은 항목만. 기준일은 값 안 괄호의 날짜(예: 42명(2025년 11월)),
       없으면 값 오른쪽 칸의 날짜, 그것도 없으면 문서 기준일.
    3. 공고·지난 제안서의 회사 정보 표(아는 항목 이름이 min_known_labels개 이상인 항목 표)에서는 모르는 이름의 칸도
       새 항목으로 읽는다 (예: "면허/허가/등록증보유현황", "주요 사업"). 개인정보 이름표(전화번호 등)의 칸은 읽지 않는다.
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
    shape_rules = shape_rules_for(document, rules)
    for record in table_records(document.blocks, field_by_header, "as_of", shape_rules):
        column_of = {field: column for column, field in record.field_by_column.items()}
        if "item" not in column_of or "value" not in column_of:
            continue
        item_block, value_block = record.cells.get(column_of["item"]), record.cells.get(column_of["value"])
        if not item_block or not value_block or not item_block.text or not value_block.text:
            continue
        date_block = record.cells.get(column_of["as_of"])
        as_of = make_sourced_value(document, [date_block] if date_block else [], parse_period)
        candidates.append(FigureCandidate(
            item_name(item_block.text), make_sourced_value(document, [value_block], keep_text, [item_block]),
            as_of if as_of.value is not None else document_date, document,
        ))
        used_value_blocks.add(id(value_block))

    tables = group_cells_by_table(document.blocks)
    pair_cells = pair_table_cell_indexes(document, rules) if shape_rules else None
    for span in find_labeled_spans(document.blocks, item_by_label):
        block = document.blocks[span.index]
        if pair_cells is not None and block.kind == "cell" and span.index not in pair_cells:
            continue   # 공고·제안서: 항목 표가 아닌 표의 칸은 "이름 → 값"으로 읽지 않는다
        already_read = any(candidate.item == span.field for candidate in candidates)   # 한 문서에서 항목은 처음 것만
        if id(block) in used_value_blocks or already_read:
            continue
        value_block = value_part_block(block, span.start, span.end)
        candidates.append(FigureCandidate(
            span.field, make_sourced_value(document, [value_block], keep_text),
            figure_date(document, value_block, tables, document_date), document,
        ))
        used_value_blocks.add(id(block))
    if shape_rules:
        candidates += read_new_label_candidates(document, rules, item_by_label, used_value_blocks, tables, document_date)
    return candidates


def read_new_label_candidates(
    document: Document,
    rules: Rules,
    item_by_label: dict[str, str],
    used_value_blocks: set[int],
    tables: dict[str | int, dict[int, dict[int, Block]]],
    document_date: SourcedValue[Period],
) -> list[FigureCandidate]:
    """회사 정보 표(아는 항목 이름이 min_known_labels개 이상인 항목 표)에서 설정에 없는 이름 칸의 값 (새 항목).

    사람별 이력 표처럼 회사 항목 이름이 없는 항목 표는 회사 정보 표가 아니므로 읽지 않는다.
    """
    personal_labels = {compact(label) for labels in rules.personal_info.labels.values() for label in labels}
    outside = count_outside_paragraphs(document.blocks)
    candidates = []
    for rows in tables.values():
        view = read_table(rows, rules, outside)
        if view.shape != PAIR_TABLE:
            continue
        known = sum(compact(label.text) in item_by_label for label, _ in view.pairs)
        if known < rules.company_figures.min_known_labels:
            continue
        for label, value in view.pairs:
            label_text = compact(label.text)
            if label_text in item_by_label or label_text in personal_labels or value is None:
                continue
            if id(value) in used_value_blocks or not any(character.isalnum() for character in value.text):
                continue
            candidates.append(FigureCandidate(
                " ".join(label.text.split()), make_sourced_value(document, [value], keep_text, [label]),
                figure_date(document, value, tables, document_date), document, new_label=True,
            ))
    return candidates


def figure_date(
    document: Document,
    value_block: Block,
    tables: dict[str | int, dict[int, dict[int, Block]]],
    document_date: SourcedValue[Period],
) -> SourcedValue[Period]:
    """"항목 → 값"으로 읽은 수치의 기준일: 값 안 괄호의 날짜 → 값 오른쪽 칸의 날짜 → 문서 기준일.

    오른쪽 칸은 문서 표에서만 본다 (값을 이름표로 찾는 곳이 문서 표와 "항목: 값" 줄이므로).
    """
    for inside in PARENTHESES_PATTERN.findall(value_block.text):
        period = parse_period(inside)
        if period:
            return SourcedValue(value=period, evidence=[make_evidence(document, value_block)])
    location = value_block.location
    if value_block.kind == "cell" and location.table is not None:
        row = tables.get(location.table, {}).get(location.row, {})
        right_block = row.get(location.column + value_block.column_span)
        if right_block is not None:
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
    - 신용평가등급·매출액·자본금(config의 proposal_trusted_items)은 adopt_trusted_item을 따른다
    """
    by_item: dict[str, list[FigureCandidate]] = {}
    for candidate in candidates:
        by_item.setdefault(compact(candidate.item), []).append(candidate)

    cards = []
    for group in by_item.values():
        item = group[0].item
        if item in rules.company_figures.proposal_trusted_items:
            ordered, value, as_of, differences = adopt_trusted_item(group, rules.company_figures.proposal_trusted_items[item], rules)
        else:
            ordered = sorted(group, key=lambda candidate: latest_first(candidate.as_of))
            value, as_of, differences = adopt_latest(
                [DatedValue(candidate.value, candidate.as_of) for candidate in ordered],
                same_figure, "value", DifferenceKind.MISMATCH,
            )
        cards.append(FigureCard(
            card_id=make_stable_id("figure", compact(item)),
            item=item,
            value=value,
            as_of=as_of,
            sources=[make_card_source(candidate.document, as_of=candidate.as_of.value) for candidate in ordered],
            differences=differences,
            problems=[NEW_FIGURE_ITEM] if all(candidate.new_label for candidate in group) else [],
        ))
    return cards


def adopt_trusted_item(
    group: list[FigureCandidate], proof_document_types: list[str], rules: Rules,
) -> tuple[list[FigureCandidate], SourcedValue, SourcedValue[Period], list[Difference]]:
    """신용평가등급·매출액·자본금의 값을 고른다. 돌려주는 값: (출처 순서, 채택한 값, 기준일, 차이).

    1. 그 항목의 증빙 문서(proof_document_types)에서 나온 값이 있으면 그 가운데 기준일이 가장 최근인 값
    2. 없으면 문서 날짜가 가장 최근인 지난 제안서의 값 (값 옆에 적힌 날짜가 아니라 제안서의 날짜로 고른다)
    3. 둘 다 없으면 다른 문서의 값 가운데 기준일이 가장 최근인 값
    고르지 않은 다른 출처의 값이 다르면 차이로 남긴다.
    """
    proofs = [candidate for candidate in group if candidate.document.file.document_type in proof_document_types]
    proposals = [candidate for candidate in group
                 if candidate.document.file.document_type in rules.grades.proposal_document_types]
    if proofs:
        pool, dated = proofs, [DatedValue(candidate.value, candidate.as_of) for candidate in proofs]
    elif proposals:
        pool = proposals
        dated = [DatedValue(candidate.value, find_document_date(candidate.document, rules)) for candidate in proposals]
    else:
        pool, dated = group, [DatedValue(candidate.value, candidate.as_of) for candidate in group]
    value, as_of, differences = adopt_latest(dated, same_figure, "value", DifferenceKind.MISMATCH)
    order = sorted(range(len(pool)), key=lambda number: latest_first(dated[number].as_of))
    ordered_pool = [pool[number] for number in order]
    others = [candidate for candidate in group if candidate not in pool]
    differences = merge_same_differences(differences + [
        Difference(field="value", kind=DifferenceKind.MISMATCH, other_value=display_value(candidate.value.value),
                   evidence=candidate.value.evidence)
        for candidate in others
        if candidate.value.value is not None and value.value is not None and not same_figure(candidate.value.value, value.value)
    ])
    return ordered_pool + others, value, as_of, differences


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


def read_curriculum_card(document: Document, rules: Rules) -> CurriculumCard | None:
    """커리큘럼 문서 하나의 회차 표를 읽어 카드를 만든다. 회차를 하나도 읽지 못하면 None.

    회차 칸이 숫자인 행만 회차로 본다 (바닥글 같은 다른 행을 빼기 위해). 개정일은 문서 기준일이다.
    """
    field_by_header = labels_to_fields(rules.curriculum.table_columns.model_dump())
    sessions = []
    for record in table_records(document.blocks, field_by_header, required_field="session"):
        blocks_by_field = record.blocks_by_field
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

    cards, unread_names = read_each_document(
        store_dir, set(rules.curriculum.document_types), read_document,
    )
    return CardBuild(mark_latest_curriculum(cards), unread_names)
