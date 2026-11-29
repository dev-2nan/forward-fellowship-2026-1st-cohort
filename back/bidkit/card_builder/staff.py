"""인적 정보 (카테고리 ⑦): 이력서와 지난 제안서 인력 표에서 사람별·항목별 최신값을 채택한다."""
from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

from ..blocks import (
    LABELED_LINE_PATTERN,
    LIST_TABLE,
    PAIR_TABLE,
    compact,
    count_outside_paragraphs,
    group_cells_by_table,
    header_records,
    labels_to_fields,
    read_table,
    value_part_block,
)
from ..cards import DifferenceKind, Period, SourcedValue, StaffCard
from ..records import Block, Document
from ..rules import Rules
from .common import (
    CardBuild,
    DatedValue,
    adopt_latest,
    find_document_date,
    first_text_block,
    keep_text,
    labeled_blocks,
    latest_first,
    make_card_source,
    make_sourced_field,
    make_stable_id,
    read_each_document,
    shape_rules_for,
)

STAFF_FIELDS = ["affiliation", "position", "specialty", "career", "education", "lecture_career", "employment"]


# ================================================================ 인력 카드

class StaffCandidate(NamedTuple):
    """문서 하나에서 나온 한 사람의 값들 (카드로 합치기 전)."""
    name: str
    blocks_by_field: dict[str, list[Block]]
    as_of: SourcedValue[Period]
    document: Document
    extracted_by: str = "코드"      # 읽은 방법: "코드" 또는 "LLM:<모델>"


def read_staff_candidates(document: Document, rules: Rules) -> list[StaffCandidate]:
    """문서 하나에서 사람별 인력 후보를 읽는다. 표마다 모양을 보고 읽는 방법을 고른다.

    - 표 하나가 한 사람(이력서, 제안서의 사람별 표): "항목 → 값" 칸으로 읽는다.
      이름 칸의 값이 사람 이름(다른 항목 이름이 아님)이면 이 모양으로 본다.
    - 사람마다 한 행인 표(제안서 인력 표): 이름 머리글이 있는 행을 머리글로 보고 그 아래 행마다 한 사람.
    공고·지난 제안서는 표 모양으로 고른다: 앞의 것은 항목 표, 뒤의 것은 목록 표에서만 읽는다.
    이름 칸이 없는 "항목 → 값" 표는, 문서에 그런 표가 하나뿐이면 제목 줄("이력서: 길태오", "표하람 이력서")의 이름을 쓴다.
    기준일은 문서 기준일이다.
    """
    settings = rules.staff
    field_by_label = labels_to_fields(settings.labels.model_dump())
    as_of = find_document_date(document, rules)
    candidates, nameless = [], []
    shape_rules = shape_rules_for(document, rules)
    outside = count_outside_paragraphs(document.blocks)
    for table_key, rows in group_cells_by_table(document.blocks).items():
        shape = read_table(rows, shape_rules, outside).shape if shape_rules else None
        table_blocks = [block for row in rows.values() for block in row.values()]
        labeled = labeled_blocks(table_blocks, field_by_label) if shape in (None, PAIR_TABLE) else {}
        labeled_name = labeled.get("name", [None])[0]
        if labeled_name is not None and compact(labeled_name.text) not in field_by_label:
            candidates.append(StaffCandidate(labeled_name.text, labeled, as_of, document))
            continue
        records = header_records(rows, field_by_label, required_field="name") if shape in (None, LIST_TABLE) else None
        if records is not None:   # 사람마다 한 행인 인력 표
            for record in records:
                name_blocks = record.blocks_by_field.get("name", [])
                if name_blocks and name_blocks[0].text:
                    candidates.append(StaffCandidate(name_blocks[0].text, record.blocks_by_field, as_of, document))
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
                make_card_source(candidate.document, candidate.blocks_by_field["name"][0].location, candidate.as_of.value,
                                 extracted_by=candidate.extracted_by)
                for candidate in ordered
            ],
            differences=differences,
            **fields,
        ))
    return cards


def build_staff_cards(
    store_dir: Path | str, rules: Rules, extra_candidates: list[StaffCandidate] | None = None,
) -> CardBuild[StaffCard]:
    """store의 이력서와 지난 제안서 인력 표에서 사람별 인력 카드를 만든다 (저장은 하지 않음).

    사람을 하나도 읽지 못한 문서(이력서든 제안서든)는 읽지 못한 문서로 돌려준다.
    extra_candidates는 다른 곳(지난 제안서 A2)에서 읽은 사람이다. 같은 규칙(사람별·항목별 최근 날짜)으로 합친다.
    """
    candidates, unread_names = read_each_document(
        store_dir, set(rules.staff.document_types), lambda document: read_staff_candidates(document, rules),
    )
    return CardBuild(merge_staff_candidates(candidates + list(extra_candidates or []), rules), unread_names)
