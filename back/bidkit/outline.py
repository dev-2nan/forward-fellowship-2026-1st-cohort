"""문서 구조 파서: 공고·제안서를 번호가 붙은 항목 나무로 바꾸고, 항목마다 숫자 조건을 뽑는다.

샘플 공고, 지난 제안서, 검토할 공고가 같은 파서를 쓴다. 무엇을 요구 조건으로 볼지(분류)는 다음 단계가 정한다.

항목 나무
- 제목 표: 번호와 제목만 있는 한 줄 표 (예: "3 | | 입찰일정"), 또는 한 칸짜리 장 제목 표 (예: "Ⅰ. 제안 개요")
- 항목: 번호 기호(1. 가. 1) (1) ① □ ㅇ - ※ 등)로 시작하는 문단. 단계는 기호 순서를 고정하지 않고 정한다:
  지금 단계들에 없던 기호면 한 단계 아래로, 이미 있던 기호면 그 단계로 돌아간다 (공고마다 기호 체계가 달라도 됨).
- 기호 없는 문단: 바로 앞 문단 항목에 이어지는 글로 붙인다 (줄바꿈된 항목, [괄호 보충] 등)
- 표지: 첫 번호 항목(또는 번호가 붙은 장 제목) 전의 기호 없는 줄 (공고 번호, 사업명, 날짜, 기관명)
- 잡음 줄은 항목 나무에 넣지 않고 뺀 것(removed)으로 기록한다: 쪽 번호("- 3 -"), 목차("목 차" 아래 끝이 쪽 번호인 줄,
  점선 줄), 머리말·꼬리말(여러 쪽의 맨 위·맨 아래에 되풀이되는 줄), 구분선("-----")
- 표: 머리글(두 줄 머리글, 맨 위 제목 칸 포함)을 읽고, 그 아래 행마다 "머리글: 값" 짝으로 된 항목을 만든다.
  병합된 칸은 추출기가 적은 병합 수로 덮는 행에 채운다 (표 묶기는 blocks.group_cells_by_table)

숫자 조건 (항목 글자마다): 숫자 + 단위 + 비교 말 (예: 총 30시간 이상, 2개월 이내, 만족도 80% 이상),
금액 (예: 1천만 원 이상, 금액·날짜 해석은 blocks의 parse_amount·DATE_PATTERN으로 카드와 같다), 최근 N년, 날짜 + 까지, 신용등급 + 이상.

지난 제안서만: 요구 열과 대응 열이 둘 다 있는 표(예: "과업지시서의 요구 | 제안 방향")는 행마다 요구 → 대응 짝이 되고,
요구 말(과업지시서 등)이 있는 문장은 "요구 언급"으로 표시한다. 공고는 글 전체가 요구 조건이므로 표시하지 않는다.

항목 글자는 개인정보를 가린 글자다 (화면·LLM으로 나가는 쪽에서 쓰므로). 원문은 block_indexes로 찾는다.
"""
from __future__ import annotations

import re
from typing import Literal, NamedTuple

from .blocks import (
    DATE_PATTERN,
    FORM_TABLE,
    HEADING_TABLE,
    LAYOUT_TABLE,
    NUMBER_PATTERN,
    PAIR_TABLE,
    TableView,
    compact,
    count_outside_paragraphs,
    date_range,
    group_cells_by_table,
    marker_kind,
    mask_personal_info,
    parse_amount,
    read_table,
    table_key_of,
    units_longest_first,
)
from .cards import Condition
from .records import Document, Location, Record
from .rules import PAST_PROPOSALS, Rules

HEADING = "제목"
COVER = "표지"
PAGE_NUMBER_PATTERN = re.compile(r"^[-–—(\[]?\s*\d{1,4}\s*[-–—)\]]?$|^\d{1,4}\s*/\s*\d{1,4}$|^(page|p\.)\s*\d+$", re.IGNORECASE)
LEADER_PATTERN = re.compile(r"[·∙.…‥ㆍ\u2024\u2027]{4,}")          # 목차의 점선 (예: "Ⅰ. 사업개요 ·········· 3")
TOC_PAGE_PATTERN = re.compile(r"\S\s+\d{1,3}$")                     # 목차 안에서 끝이 쪽 번호인 줄 (예: "Ⅰ. 제안 개요 4")
CREDIT_GRADE_PATTERN = re.compile(r"(?<![A-Za-z0-9])([A-Ea-e]{1,3}(?:-?\d)?[+-]?)\s*(이상|이하|미만)")
RECENT_PERIOD_PATTERN = re.compile(r"최근\s*(\d+)\s*(년|개월)")


class OutlineNode(Record):
    """항목 나무의 항목 하나."""
    node_id: str                   # 문서 안 번호 (N: 문단 항목, T: 표, T3-2: 표 3의 2번째 행)
    kind: Literal["제목", "항목", "표", "행", "서식", "표지"]
    marker: str = ""               # 번호 기호 종류 (예: "가.", "□"). 기호 없는 항목은 ""
    depth: int                     # 단계 (제목이 0)
    parent_id: str | None = None
    path: list[str] = []           # 위 단계 항목들의 앞부분 (예: ["2. 입찰참가자격"])
    text: str                      # 항목 글자 (개인정보는 가림)
    block_indexes: list[int]       # 원문 블록 순번들 (근거)
    location: Location             # 첫 블록의 위치
    conditions: list[Condition] = []
    # 지난 제안서에서만: "요구 표"(요구 → 대응 표의 표·행), "요구 언급"(요구 말이 있는 문장)
    requirement_hint: str = ""
    requirement: str = ""          # 요구 → 대응 표의 행: 요구 열 글자
    response: str = ""             # 요구 → 대응 표의 행: 대응 열 글자


class RemovedLine(Record):
    """항목 나무에 넣지 않은 잡음 줄 하나 (무엇을 왜 뺐는지 확인용)."""
    node_id: str
    reason: str                    # 쪽 번호, 목차, 머리말·꼬리말, 구분선
    text: str                      # 개인정보는 가린 글자
    block_indexes: list[int]
    location: Location


class Outline(NamedTuple):
    """문서 하나의 항목 나무와 뺀 잡음 줄."""
    nodes: list[OutlineNode]
    removed: list[RemovedLine]


# ---------------------------------------------------------------- 항목 나무

def build_outline(document: Document, rules: Rules) -> list[OutlineNode]:
    """문서의 항목 나무 (read_outline의 항목들)."""
    return read_outline(document, rules).nodes


def running_line_indexes(document: Document, rules: Rules) -> set[int]:
    """머리말·꼬리말 블록 순번: 쪽이 있는 문서(pdf)에서 여러 쪽의 맨 위나 맨 아래 줄에 되풀이되는 글자.

    본문 안에서 되풀이되는 글자(예: 서식마다 있는 "기한: 입찰공고문 참조")는 맨 위·맨 아래가 아니므로 빼지 않는다.
    """
    edge_indexes_by_text: dict[str, list[int]] = {}
    pages_by_text: dict[str, set[int]] = {}
    by_page: dict[int, list[int]] = {}
    for index, block in enumerate(document.blocks):
        if block.kind != "cell" and block.text and block.location.page is not None:
            by_page.setdefault(block.location.page, []).append(index)
    for page, indexes in by_page.items():
        for index in {indexes[0], indexes[-1]}:
            text = compact(document.blocks[index].text)
            edge_indexes_by_text.setdefault(text, []).append(index)
            pages_by_text.setdefault(text, set()).add(page)
    return {
        index for text, indexes in edge_indexes_by_text.items()
        if len(pages_by_text[text]) >= rules.outline.running_line_min_pages
        for index in indexes
    }


def read_outline(document: Document, rules: Rules) -> Outline:
    """문서를 항목 나무(문서 순서대로 늘어선 항목 목록, parent_id로 이어짐)로 바꾸고, 뺀 잡음 줄을 함께 돌려준다.

    표는 모양(blocks.read_table)에 따라 읽는다: 제목 표는 장 제목, 배치 표는 행마다 문단처럼,
    서식 표는 항목 하나, 항목 표는 "이름: 값" 행, 목록 표는 "머리글: 값" 행.
    첫 번호 항목 전의 기호 없는 줄은 표지다. 요구 후보 표시는 지난 제안서에만 붙인다 (공고는 글 전체가 요구 조건이다).
    """
    is_proposal = document.file.source_role == PAST_PROPOSALS
    tables = group_cells_by_table(document.blocks, fill_merged_rows=True)   # 세로 병합 칸은 덮는 행마다 값을 가진다
    plain_tables = group_cells_by_table(document.blocks)                     # 표 모양은 채우기 전 표로 정한다
    outside = count_outside_paragraphs(document.blocks)
    index_of = {id(block): index for index, block in enumerate(document.blocks)}
    nodes: list[OutlineNode] = []
    stack: list[tuple[str, OutlineNode]] = []   # (기호 종류, 항목) — 지금 위치까지의 단계들
    done_tables: set = set()
    last_was_line = False
    removed: list[RemovedLine] = []
    running_indexes = running_line_indexes(document, rules)
    toc_words = [compact(word) for word in rules.outline.toc_words]
    in_toc = False            # "목 차" 줄 아래, 끝이 쪽 번호인 줄이 이어지는 동안
    content_started = False   # 첫 번호 항목(또는 번호가 붙은 장 제목)이 나왔는지. 그 전의 기호 없는 줄은 표지

    def noise_reason(raw_text: str, indexes: list[int]) -> str:
        """잡음 줄이면 그 이유, 아니면 ""."""
        nonlocal in_toc
        text = raw_text.strip()
        compact_text = re.sub(r"^[^0-9A-Za-z가-힣ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]+", "", compact(text))   # "- 목 차 -" → "목차-"
        if any(compact_text.startswith(word) for word in toc_words) and (len(compact_text) <= 12 or LEADER_PATTERN.search(text)
                                                                       or TOC_PAGE_PATTERN.search(text)):
            in_toc = True
            return "목차"
        if in_toc and (TOC_PAGE_PATTERN.search(text) or LEADER_PATTERN.search(text)):
            return "목차"
        in_toc = False
        if LEADER_PATTERN.search(text):
            return "목차"
        if PAGE_NUMBER_PATTERN.match(text):
            return "쪽 번호"
        if not any(character.isalnum() for character in text):
            return "구분선"
        if all(index in running_indexes for index in indexes):
            return "머리말·꼬리말"
        return ""

    def add(node: OutlineNode) -> OutlineNode:
        """항목을 넣고, 숫자 조건과 요구 표시를 붙인다."""
        node = with_conditions(node, rules, is_proposal)
        nodes.append(node)
        return node

    def parent_fields() -> dict:
        """지금 단계 바로 아래에 붙을 항목의 단계·부모·경로."""
        parent = stack[-1][1] if stack else None
        return {
            "depth": len(stack),
            "parent_id": parent.node_id if parent else None,
            "path": [short_title(node) for _, node in stack],
        }

    def add_line(raw_text: str, text: str, indexes: list[int], location: Location, node_id: str) -> None:
        """글 한 줄(문단, 배치 표의 행)을 번호 기호 단계에 맞춰 넣는다.

        기호 없는 줄은 바로 앞의 기호 있는 줄 항목에 잇는다 (기호 없는 줄끼리는 잇지 않음: 표지 줄 등).
        """
        nonlocal stack, last_was_line, content_started
        reason = noise_reason(raw_text, indexes)
        if reason:
            removed.append(RemovedLine(node_id=node_id, reason=reason, text=text, block_indexes=indexes, location=location))
            return
        kind, _ = marker_kind(raw_text)
        if not kind and not content_started:
            add(OutlineNode(node_id=node_id, kind=COVER, text=text, block_indexes=indexes, location=location,
                            **parent_fields()))
            last_was_line = False
            return
        content_started = content_started or bool(kind)
        if not kind and last_was_line and nodes and nodes[-1].kind == "항목" and nodes[-1].marker:
            nodes[-1] = with_conditions(nodes[-1].model_copy(update={
                "text": f"{nodes[-1].text} {text}",
                "block_indexes": nodes[-1].block_indexes + indexes,
            }), rules, is_proposal)
            return
        if kind:
            kinds = [stack_kind for stack_kind, _ in stack]
            if kind in kinds:
                stack = stack[:kinds.index(kind)]
        node = add(OutlineNode(
            node_id=node_id, kind="항목", marker=kind, text=text,
            block_indexes=indexes, location=location, **parent_fields(),
        ))
        if kind:
            stack.append((kind, node))
        last_was_line = True

    for index, block in enumerate(document.blocks):
        if block.kind == "cell":
            table_key = table_key_of(block)
            if table_key in done_tables or table_key not in tables:
                continue
            done_tables.add(table_key)
            view = read_table(plain_tables[table_key], rules, outside, filled_rows=tables[table_key])
            if not view.rows:
                continue
            if view.shape == LAYOUT_TABLE:
                for number, row in sorted(plain_tables[table_key].items()):
                    cells = [row[column] for column in sorted(row) if row[column].text]
                    if cells:
                        add_line(" ".join(cell.text for cell in cells), " ".join(mask_personal_info(cell) for cell in cells),
                                 [index_of[id(cell)] for cell in cells], cells[0].location, f"T{table_key}-{number}")
                continue
            last_was_line = False
            if view.shape == HEADING_TABLE:
                cells = [cell for cell in next(iter(view.rows.values())).values() if cell.text]
                if marker_kind(cells[0].text)[0] or re.match(r"^\d{1,2}(\s|$)", cells[0].text.strip()):
                    content_started = True   # 번호가 붙은 장 제목 (예: "1 | 입찰에 부치는 사항". "2026년 …" 같은 연도는 아님)
                heading = add(OutlineNode(
                    node_id=f"T{table_key}", kind=HEADING, depth=0,
                    text=" ".join(mask_personal_info(cell) for cell in cells),
                    block_indexes=[index_of[id(cell)] for cell in cells], location=cells[0].location,
                ))
                stack = [(HEADING, heading)]
            elif view.shape == FORM_TABLE:
                first_row = view.rows[min(view.rows)]
                cells = [first_row[column] for column in sorted(first_row) if first_row[column].text]
                title = " ".join(mask_personal_info(cell) for cell in cells)
                nodes.append(OutlineNode(
                    node_id=f"T{table_key}", kind="서식", text=f"서식: {short_text(title)}",
                    block_indexes=[index_of[id(cell)] for cell in cells], location=cells[0].location, **parent_fields(),
                ))
            elif view.shape == PAIR_TABLE:
                nodes.extend(pair_table_nodes(view, table_key, index_of, parent_fields(), rules))
            else:
                nodes.extend(table_nodes(view, table_key, index_of, parent_fields(), rules, is_proposal))
            continue

        if block.text:
            add_line(block.text, mask_personal_info(block), [index], block.location, f"N{index}")
    return Outline(nodes, removed)


def short_text(text: str, length: int = 60) -> str:
    """긴 글자의 앞부분."""
    return text if len(text) <= length else text[:length] + "…"


def pair_table_nodes(
    view: TableView, table_key: str | int, index_of: dict[int, int], placement: dict, rules: Rules,
) -> list[OutlineNode]:
    """항목 표를 항목들로 바꾼다: 표 항목 1개 + 이름 칸마다 "이름: 값" 행 항목 (숫자 조건은 값 글자에서)."""
    table_id = f"T{table_key}"
    first_row = view.rows[min(view.rows)]
    first_cells = [first_row[column] for column in sorted(first_row) if first_row[column].text]
    has_header_row = first_cells[0] not in [label for label, _ in view.pairs]
    title = " | ".join(mask_personal_info(cell) for cell in first_cells) if has_header_row else "항목 표"
    table = OutlineNode(
        node_id=table_id, kind="표", text=title,
        block_indexes=[index_of[id(cell)] for cell in first_cells] if has_header_row else [],
        location=first_cells[0].location, **placement,
    )
    nodes = [table]
    for number, (label, value) in enumerate(view.pairs, start=1):
        value_text = mask_personal_info(value) if value is not None and value.text else ""
        if not value_text:
            continue
        cells = [label] + ([value] if value is not None else [])
        nodes.append(OutlineNode(
            node_id=f"{table_id}-{number}", kind="행", depth=placement["depth"] + 1, parent_id=table_id,
            path=placement["path"] + [short_title(table)], text=f"{mask_personal_info(label)}: {value_text}",
            block_indexes=[index_of[id(cell)] for cell in cells], location=label.location,
            conditions=find_conditions(value_text, rules),
        ))
    return nodes


def find_column(header_by_column: dict[int, str], words: list[str]) -> int | None:
    """머리글에 words 가운데 하나가 든 첫 열 (띄어쓰기 무시). 없으면 None."""
    return next((column for column, header in sorted(header_by_column.items())
                 if any(compact(word) in compact(header) for word in words)), None)


def column_groups(name_by_column: dict[int, str]) -> list[tuple[str, list[int]]]:
    """머리글이 같은 이웃 열을 묶는다: [(머리글, 열 번호들)].

    가로로 병합된 머리글 아래의 열들은 한 묶음이다 (예: "배점: 30 70"). 떨어져 있는 같은 이름 머리글은 따로다
    (예: "계약금액 | 수입인지 금액 | 계약금액 | 수입인지 금액"처럼 좌우로 반복되는 표).
    """
    groups: list[tuple[str, list[int]]] = []
    for column in sorted(name_by_column):
        name = name_by_column[column]
        if groups and groups[-1][0] == name and groups[-1][1][-1] == column - 1:
            groups[-1][1].append(column)
        else:
            groups.append((name, [column]))
    return groups


def table_nodes(
    view: TableView,
    table_key: str | int,
    index_of: dict[int, int],
    placement: dict,
    rules: Rules,
    is_proposal: bool,
) -> list[OutlineNode]:
    """표 하나를 항목들로 바꾼다: 표 항목 1개(제목과 머리글) + 아래 행마다 "머리글: 값" 행 항목.

    값 행이 없는 표는 칸 글자를 표 항목에 담는다. 행의 숫자 조건은 값 글자에서만 뽑는다
    (머리글의 숫자가 행마다 되풀이되지 않게). 지난 제안서의 요구 → 대응 표는 행마다 요구와 대응을 짝으로 담는다.
    """
    rows, header = view.rows, view.header
    groups = column_groups(header.name_by_column)
    title_rows = header.caption_rows + header.header_rows
    data_row_numbers = [number for number in sorted(rows) if number not in title_rows]
    header_cells = list({id(cell): cell for number in title_rows for cell in rows[number].values()}.values())
    table_id = f"T{table_key}"
    header_text = " | ".join(name for name, _ in groups)
    caption = " ".join(mask_personal_info(cell) for number in header.caption_rows for cell in rows[number].values())
    if caption:
        header_text = f"{caption} — {header_text}"
    requirement_column = find_column(header.name_by_column, rules.outline.requirement_column_words)
    response_column = find_column(header.name_by_column, rules.outline.response_column_words)
    requirement_table = is_proposal and requirement_column is not None and response_column is not None
    table = OutlineNode(
        node_id=table_id, kind="표", text=header_text,
        block_indexes=[index_of[id(cell)] for cell in header_cells], location=header_cells[0].location,
        requirement_hint="요구 표" if requirement_table else "", **placement,
    )
    nodes = [with_conditions(table, rules, is_proposal) if not data_row_numbers else table]
    for number, row_number in enumerate(data_row_numbers, start=1):
        row = rows[row_number]

        def group_text(columns: list[int]) -> str:
            """이 행에서 한 묶음 열들의 글자."""
            return " ".join(mask_personal_info(row[column])
                            for column in columns if column in row and row[column].text)

        pairs = [f"{name}: {group_text(columns)}" for name, columns in groups if group_text(columns)]
        if not pairs:
            continue
        cells = [row[column] for column in sorted(row)]
        values = " ".join(group_text(columns) for _, columns in groups)

        def column_text(column: int | None) -> str:
            """이 행에서 한 열이 든 묶음의 글자 (요구 → 대응 표가 아니면 "")."""
            if not requirement_table:
                return ""
            return next(group_text(columns) for _, columns in groups if column in columns)

        nodes.append(OutlineNode(
            node_id=f"{table_id}-{number}", kind="행", depth=placement["depth"] + 1, parent_id=table_id,
            path=placement["path"] + [short_title(table)], text=" | ".join(pairs),
            block_indexes=[index_of[id(cell)] for cell in cells], location=cells[0].location,
            conditions=find_conditions(values, rules),
            requirement_hint="요구 표" if requirement_table else "",
            requirement=column_text(requirement_column), response=column_text(response_column),
        ))
    return nodes


def short_title(node: OutlineNode) -> str:
    """경로에 보일 항목의 앞부분 (30자)."""
    return node.text if len(node.text) <= 30 else node.text[:30] + "…"


def with_conditions(node: OutlineNode, rules: Rules, is_proposal: bool) -> OutlineNode:
    """항목 글자에서 숫자 조건을 뽑아 붙이고, 지난 제안서에서 요구 말이 있으면 요구 언급으로 표시한다."""
    hint = node.requirement_hint
    if (is_proposal and not hint and node.kind == "항목"
            and any(word in node.text for word in rules.outline.requirement_words)):
        hint = "요구 언급"
    return node.model_copy(update={"conditions": find_conditions(node.text, rules), "requirement_hint": hint})


# ---------------------------------------------------------------- 숫자 조건

def find_conditions(text: str, rules: Rules) -> list[Condition]:
    """글자에서 숫자 조건을 모두 뽑는다. 겹치는 자리는 먼저 뽑은 것(최근 N년, 등급, 날짜, 금액, 수치 순)이 앞선다."""
    conditions: list[Condition] = []
    taken: list[tuple[int, int]] = []

    def free(start: int, end: int) -> bool:
        """아직 다른 조건이 쓰지 않은 자리인지."""
        return all(end <= other_start or start >= other_end for other_start, other_end in taken)

    def take(start: int, end: int, condition: Condition) -> None:
        """조건 하나를 자리와 함께 기록한다."""
        taken.append((start, end))
        conditions.append(condition)

    for match in RECENT_PERIOD_PATTERN.finditer(text):
        take(match.start(), match.end(), Condition(
            kind="기간", value=float(match.group(1)), unit=match.group(2), comparator="최근", quote=match.group(0),
        ))
    for match in CREDIT_GRADE_PATTERN.finditer(text):
        if free(match.start(), match.end()):
            take(match.start(), match.end(), Condition(
                kind="등급", grade=match.group(1), comparator=match.group(2), quote=match.group(0),
            ))
    comparators = "|".join(re.escape(word) for word in rules.outline.comparators)
    # 날짜 (카드와 같은 DATE_PATTERN, 일까지 있어야 함) 뒤에 요일 괄호, 시각, 비교 말이 붙어도 된다.
    # 예: "2026.11.02.(월) 11:00 까지". 묶음 1~3은 DATE_PATTERN의 연·월·일, 묶음 4는 비교 말이다.
    date_pattern = re.compile(
        DATE_PATTERN.pattern + r"(?:\s*일|\.)?(?:\s*\([^)]*\))?(?:\s*\d{1,2}:\d{2})?\s*(" + comparators + r")?"
    )
    for match in date_pattern.finditer(text):
        if match.group(3) is None or not free(match.start(), match.end()):
            continue
        try:
            day, _, _ = date_range(match)
        except ValueError:   # 있을 수 없는 날짜 (13월 등)
            continue
        take(match.start(), match.end(), Condition(
            kind="날짜", date=day.isoformat(), comparator=match.group(4) or "", quote=match.group(0).strip(),
        ))
    unit_names = [unit for unit, _ in units_longest_first(rules)]
    money_units = "|".join(re.escape(unit).replace("원", r"\s*원") for unit in unit_names)
    # 앞에 "1억 "이 붙은 복합 금액("1억 2천만 원")도 한 덩어리로 잡는다. parse_amount가 숫자 2개를 거절하므로
    # 조건이 되지 않는다 (뒷부분만 "2천만 원"으로 잘못 읽지 않게)
    money_pattern = re.compile(
        r"(?:" + NUMBER_PATTERN.pattern + r"\s*억\s*)?" + NUMBER_PATTERN.pattern
        + r"\s*(?:" + money_units + r")(?:\s*\([^)]*\))?\s*(" + comparators + r")?"
    )
    for match in money_pattern.finditer(text):
        amount = parse_amount(match.group(0), rules)
        if amount and free(match.start(), match.end()):
            take(match.start(), match.end(), Condition(
                kind="금액", value=float(amount.won), unit="원", comparator=match.group(1) or "", quote=match.group(0).strip(),
            ))
    units = "|".join(re.escape(unit) for unit in sorted(rules.outline.units, key=len, reverse=True))
    count_pattern = re.compile(r"(" + NUMBER_PATTERN.pattern + r")\s*(" + units + r")\s*(" + comparators + r")?")
    for match in count_pattern.finditer(text):
        if free(match.start(), match.end()):
            take(match.start(), match.end(), Condition(
                kind="기간" if match.group(2) in ("개월", "년", "주", "일") else "수치",
                value=float(match.group(1).replace(",", "")), unit=match.group(2),
                comparator=match.group(3) or "", quote=match.group(0).strip(),
            ))
    order = {id(condition): start for (start, _), condition in zip(taken, conditions)}
    return sorted(conditions, key=lambda condition: order[id(condition)])


# ---------------------------------------------------------------- 보여 주기, LLM에 넘기기

def display_condition(condition: Condition) -> str:
    """조건을 짧게 보여 준다. 예: "30시간 이상", "10,000,000원 이상", "등급 e-3- 이상", "2026-11-02 까지"."""
    if condition.kind == "등급":
        return f"등급 {condition.grade} {condition.comparator}".strip()
    if condition.kind == "날짜":
        return f"{condition.date} {condition.comparator}".strip()
    if condition.comparator == "최근":
        return f"최근 {condition.value:g}{condition.unit}"
    value = f"{condition.value:,.0f}" if condition.unit == "원" else f"{condition.value:g}"
    return f"{value}{condition.unit} {condition.comparator}".strip()


def render_outline(nodes: list[OutlineNode]) -> str:
    """항목 나무를 한 줄에 항목 하나인 글자로 만든다 (화면, LLM 입력). 단계만큼 들여 쓰고 숫자 조건을 붙인다."""
    lines = []
    for node in nodes:
        conditions = f"  {{{', '.join(display_condition(c) for c in node.conditions)}}}" if node.conditions else ""
        hint = f"  <{node.requirement_hint}>" if node.requirement_hint else ""
        lines.append(f"{'  ' * node.depth}[{node.node_id}] {node.text}{conditions}{hint}")
    return "\n".join(lines)


def requirement_pairs(nodes: list[OutlineNode]) -> list[OutlineNode]:
    """요구 → 대응 표의 행들 (지난 제안서에서 "이 요구에 이렇게 대응했다"는 사례)."""
    return [node for node in nodes if node.kind == "행" and node.requirement]
