"""블록 다루는 도구: 파일 읽기(개인정보 표시)와 카드 만들기·공고 구조가 같이 쓰는 바닥 함수.

- 글자 정리: 비교용 글자 (띄어쓰기 무시, 괄호 빼기)
- 개인정보 가리기: 화면·LLM·로그로 나가는 지점에서 쓴다
- 이름표가 붙은 값: 표의 "항목 | 값" 칸, "항목: 값" 줄
- 표 읽기: 셀 블록을 표 → 행 → 열로 묶기, 목록 표의 머리글 읽기(list_header, 카드와 공고 구조가 같이 씀),
  행의 칸을 항목별로 모으기
- 표 모양: 표마다 제목 / 목록 / 항목 / 배치 / 서식을 정하고 모양에 맞게 읽기 (read_table, config의 tables)
- 값 해석: 날짜·기간·유효기간, 금액(단위, VAT), 개수

설정(Rules)은 받아서 쓰기만 한다. 설정 읽기와 문서 분류는 config.py에 있다.
"""
from __future__ import annotations

import calendar
import datetime
import re
from typing import TYPE_CHECKING, NamedTuple

from ..schemas import Amount, Block, Period, PersonalInfo, Validity, VatStatus

if TYPE_CHECKING:
    from ..config import Rules


# ---------------------------------------------------------------- 글자 정리 (비교용)


def compact(text: str) -> str:
    """비교용으로 띄어쓰기를 지우고 영문을 소문자로 바꾼다."""
    return "".join(text.split()).lower()

PARENTHESES_PATTERN = re.compile(r"\((.*?)\)")       # 괄호와 그 안의 글자. 예: 머리글 "금액(천원, VAT포함)", 사업명 "교육(5일 40시간)"


def compact_without_parentheses(text: str | None) -> str:
    """괄호와 그 안의 글자를 빼고 비교용으로 정리한다(띄어쓰기 제거, 소문자).

    예: 머리글 "금액(천원)" → "금액", 사업명 "교육(5일 40시간)" → "교육". 없으면 "".
    """
    return compact(PARENTHESES_PATTERN.sub("", text or ""))


def has_any_word(text: str | None, words) -> bool:
    """글자에 words 가운데 하나라도 들어 있는지 (띄어쓰기·대소문자 무시)."""
    target = compact(text or "")
    return any(compact(word) in target for word in words)


def same_or_contained(first: str | None, second: str | None, ignore_parentheses: bool = False) -> bool:
    """띄어쓰기를 무시하고 같거나 한쪽이 다른 쪽을 포함하는지. 한쪽이 비어 있으면 False.

    예: 경력 "6년"과 "6년(교육과정 운영)", 사업명 "AI 교육"과 "AI 교육 위탁" (ignore_parentheses면 괄호 안은 빼고 비교).
    """
    normalize = compact_without_parentheses if ignore_parentheses else compact
    first, second = normalize(first or ""), normalize(second or "")
    return bool(first and second) and (first in second or second in first)


# ---------------------------------------------------------------- 개인정보 가리기 (LLM에 보낼 때만 쓴다. 화면에는 그대로 보여 줌)


def mask_personal_info(block: Block) -> str:
    """블록 글자에서 개인정보 자리를 "[종류]"로 바꾼 글자를 돌려준다. 밖으로 내보낼 때 쓴다."""
    return mask_text(block.text, block.personal_info)


def mask_text(text: str, personal_info: list[PersonalInfo]) -> str:
    """글자에서 개인정보 자리를 "[종류]"로 바꾼다. 블록이든 카드의 근거 인용이든 같이 쓴다."""
    for info in sorted(personal_info, key=lambda info: info.start, reverse=True):
        text = text[: info.start] + f"[{info.kind}]" + text[info.end :]
    return text


def mask_with_evidence(text: str, evidence: list) -> str:
    """카드 글자(여러 블록을 이은 글자 등)에서, 근거 인용에 표시된 개인정보 글자를 "[종류]"로 바꾼다 (LLM에 보낼 때)."""
    for item in evidence:
        for info in item.personal_info:
            secret = item.quote[info.start:info.end]
            if secret.strip():
                text = text.replace(secret, f"[{info.kind}]")
    return text


# ---------------------------------------------------------------- 이름표가 붙은 값 찾기 (표 칸, "항목: 값" 줄)

# "항목: 값" 줄. 첫 콜론에서 나눈다 ("인증 규격: ISO 9001:2015" → 항목 "인증 규격", 값 "ISO 9001:2015").
LABELED_LINE_PATTERN = re.compile(r"^\s*([^:：]{1,30}?)\s*[:：]\s*(.+?)\s*$")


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


def find_labeled_cells(blocks: list[Block], field_by_label: dict[str, str]) -> dict[int, str]:
    """표에서 항목 이름 칸의 바로 오른쪽 칸을 찾는다. 돌려주는 값: 오른쪽 칸의 블록 순번 → 항목.

    오른쪽 칸은 이름 칸이 덮는 열 바로 다음 열의 칸이다 (추출기가 적은 병합 수를 쓴다.
    예: 이름 칸이 열 5~6을 합친 칸이면 값 칸은 열 7).
    엑셀 시트는 보지 않는다. 시트는 머리글 행이 있는 목록이라, "휴대전화" 머리글의 오른쪽 칸은 값이 아니라 다른 머리글이다.
    """
    index_of = {id(block): index for index, block in enumerate(blocks)}
    labeled_cells = {}
    for table_key, rows in group_cells_by_table(blocks).items():
        if isinstance(table_key, str):   # 엑셀 시트
            continue
        for row in rows.values():
            for column, block in row.items():
                field = field_by_label.get(compact(block.text))
                right_block = row.get(column + block.column_span)
                if field and right_block is not None:
                    labeled_cells[index_of[id(right_block)]] = field
    return labeled_cells


# ---------------------------------------------------------------- 표 읽기


# 번호 기호 → 기호 종류. 같은 종류면 같은 단계다 (공고 구조). 위에서부터 차례로 맞춰 본다.
MARKER_KINDS = [
    (re.compile(r"^[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]+\.\s*"), "Ⅰ."),
    (re.compile(r"^표\s*\d+\.\s*"), "표 n."),
    (re.compile(r"^\d+(?:-\d+)+\.?\s+"), "n-n"),
    (re.compile(r"^\d{1,2}\.(?!\d)\s*"), "n."),   # 연도("2026. 10.")는 번호가 아니다
    (re.compile(r"^\d+\)\s*"), "n)"),
    (re.compile(r"^\(\d+\)\s*"), "(n)"),
    (re.compile(r"^[가-하]\.\s*"), "가."),
    (re.compile(r"^[가-하]\)\s*"), "가)"),
    (re.compile(r"^\([가-하]\)\s*"), "(가)"),
    (re.compile(r"^[①-⑳]\s*"), "①"),
    (re.compile(r"^[□■]\s*"), "□"),
    (re.compile(r"^[ㅇ○◦●]\s*"), "ㅇ"),
    (re.compile(r"^[-–·•]\s*"), "-"),
    (re.compile(r"^\*\s*"), "*"),
    (re.compile(r"^※\s*"), "※"),
]


def marker_kind(text: str) -> tuple[str, str]:
    """글자 앞의 번호 기호 종류와, 기호를 뺀 글자. 기호가 없으면 ("", 글자)."""
    for pattern, kind in MARKER_KINDS:
        match = pattern.match(text)
        if match:
            return kind, text[match.end():]
    return "", text


def table_key_of(block: Block) -> str | int | None:
    """셀 블록이 든 표: 엑셀은 시트 이름, 문서는 표 번호. 표 셀이 아니면 None."""
    return block.location.sheet if block.location.sheet is not None else block.location.table


def group_cells_by_table(
    blocks: list[Block], fill_merged_rows: bool = False,
) -> dict[str | int, dict[int, dict[int, Block]]]:
    """셀 블록을 표(엑셀 시트 이름 또는 문서 표 번호) → 행 번호 → 열 번호 → 블록으로 묶는다.

    행·열 번호는 추출기가 위치에 적어 둔 것이다(0부터). 행·열 번호가 없는 블록은 건너뛴다(한 칸 때문에 멈추지 않게).
    fill_merged_rows이면 세로로 병합된 셀(row_span > 1)을 그 셀이 덮는 아래 행들의 같은 열에도 넣는다
    (예: "기술평가 (80)"이 세 행을 덮으면 세 행 모두 그 값을 가진다). 넣는 것은 같은 블록이라 근거 위치는 원래 셀이다.
    자기 셀이 하나도 없는 행(모든 칸이 위에서 병합된 행)은 새로 만들지 않는다. 한글 표는 칸 나눔 때문에
    행 번호가 이렇게 비는 일이 흔하고, 그런 행에는 새 정보가 없다.
    """
    tables: dict[str | int, dict[int, dict[int, Block]]] = {}
    for block in blocks:
        table_key = table_key_of(block)
        if table_key is None or block.location.row is None or block.location.column is None:
            continue
        tables.setdefault(table_key, {}).setdefault(block.location.row, {})[block.location.column] = block
    if fill_merged_rows:
        for rows in tables.values():
            # 행마다 이미 찬 열 (가로로 병합된 셀이 덮는 열 포함). 이미 찬 자리에는 위의 값을 넣지 않는다.
            occupied = {
                row_number: {covered for column, block in row.items()
                             for covered in range(column, column + block.column_span)}
                for row_number, row in rows.items()
            }
            for row_number, row in sorted(rows.items()):
                for column, block in list(row.items()):
                    for covered_row in range(row_number + 1, row_number + block.row_span):
                        if covered_row in rows and column not in occupied[covered_row]:
                            rows[covered_row][column] = block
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


def row_blocks_by_field(row_cells: dict[int, Block], field_by_column: dict[int, str]) -> dict[str, list[Block]]:
    """표 한 행의 칸을 머리글 항목별로 모은다."""
    blocks_by_field: dict[str, list[Block]] = {}
    for column, field in field_by_column.items():
        if column in row_cells:
            blocks_by_field.setdefault(field, []).append(row_cells[column])
    return blocks_by_field


class TableRecord(NamedTuple):
    """알려진 머리글 행 아래의 행 하나."""
    header_cells: dict[int, Block]              # 머리글 행의 칸 (열 번호 → 블록). 머리글의 단위·VAT 표기를 볼 때 쓴다
    cells: dict[int, Block]                     # 이 행의 칸 (열 번호 → 블록)
    field_by_column: dict[int, str]             # 열 번호 → 항목
    blocks_by_field: dict[str, list[Block]]     # 항목 → 이 행의 칸들


class TableHeader(NamedTuple):
    """목록 표의 머리글 읽은 결과."""
    caption_rows: list[int]          # 머리글 위의 제목 줄 (표 제목 칸, 알려진 머리글 위의 줄)
    header_rows: list[int]           # 머리글 행들 (두 줄 머리글이면 둘)
    name_by_column: dict[int, str]   # 열 번호 → 머리글 이름 (두 줄이면 위아래를 붙임, 가로 병합은 덮는 열 모두)
    field_by_column: dict[int, str]  # 열 번호 → 알려진 항목 (field_by_header를 준 경우만)


def list_header(
    rows: dict[int, dict[int, Block]],
    field_by_header: dict[str, str] | None = None,
    required_field: str | None = None,
) -> TableHeader | None:
    """목록 표의 머리글을 읽는다. 카드(알려진 머리글)와 공고 구조(모르는 머리글)가 같이 쓰는 한 가지 방법.

    - field_by_header를 주면: 알려진 머리글이 2개 이상인 첫 행(find_header_row)이 머리글이고, 그 위의 줄은 제목 줄이다.
      없으면 None (이 표는 그 카드가 읽을 표가 아님).
    - 주지 않으면: 맨 위에서 모든 열을 덮는 칸 하나뿐인 행은 표 제목이고, 그다음 행이 머리글이다.
    - 머리글 행에 세로로 병합된 칸이 있으면 그 칸이 덮는 행까지 머리글이다 (두 줄 머리글).
      아래 줄의 알려진 머리글도 항목으로 받는다 (위 줄에서 정해지지 않은 열만).
    """
    row_numbers = sorted(rows)
    if not row_numbers:
        return None
    if field_by_header is not None:
        found = find_header_row(rows, field_by_header, required_field)
        if found is None:
            return None
        first_row, field_by_column = found
        caption_rows = [number for number in row_numbers if number < first_row]
    else:
        width = table_width(rows)
        caption_rows = []
        for number in row_numbers[:-1]:
            cells = list(rows[number].values())
            if len(cells) == 1 and cells[0].column_span >= width > 1:
                caption_rows.append(number)
            else:
                break
        first_row = row_numbers[len(caption_rows)]
        field_by_column = {}
    header_end = first_row + max((cell.row_span for cell in rows[first_row].values()), default=1)
    header_rows = [number for number in row_numbers if first_row <= number < header_end]
    names_by_column: dict[int, list[str]] = {}
    for number in header_rows:
        for column, cell in sorted(rows[number].items()):
            text = cell.text
            for covered_column in range(column, column + cell.column_span):
                names = names_by_column.setdefault(covered_column, [])
                if text and text not in names:
                    names.append(text)
            if field_by_header is not None and number != first_row and column not in field_by_column:
                field = field_by_header.get(compact_without_parentheses(cell.text))
                if field:
                    field_by_column[column] = field
    return TableHeader(
        caption_rows=caption_rows,
        header_rows=header_rows,
        name_by_column={column: " ".join(names) or f"열{column + 1}" for column, names in names_by_column.items()},
        field_by_column=field_by_column,
    )


def header_records(
    rows: dict[int, dict[int, Block]], field_by_header: dict[str, str], required_field: str | None = None,
) -> list[TableRecord] | None:
    """표 하나에서 알려진 머리글(list_header)을 찾고, 그 아래 행마다 항목별 칸을 돌려준다.

    머리글 행이 없으면 None (머리글은 있는데 아래 행이 없으면 []).
    """
    header = list_header(rows, field_by_header, required_field)
    if header is None:
        return None
    header_cells = rows[header.header_rows[0]]
    last_header_row = header.header_rows[-1]
    return [
        TableRecord(header_cells, rows[number], header.field_by_column,
                    row_blocks_by_field(rows[number], header.field_by_column))
        for number in sorted(rows) if number > last_header_row
    ]


def table_records(
    blocks: list[Block],
    field_by_header: dict[str, str],
    required_field: str | None = None,
    shape_rules: Rules | None = None,
) -> list[TableRecord]:
    """문서의 모든 표에서 header_records를 모은다 (실적 표, 수치 표, 커리큘럼 회차 표처럼 머리글 이름을 아는 표).

    shape_rules를 주면 표 모양이 목록 표인 표만 읽는다 (공고·지난 제안서처럼 한 문서에 여러 모양의 표가 섞인 문서).
    """
    outside = count_outside_paragraphs(blocks)
    return [
        record
        for rows in group_cells_by_table(blocks).values()
        if shape_rules is None or read_table(rows, shape_rules, outside).shape == LIST_TABLE
        for record in header_records(rows, field_by_header, required_field) or []
    ]


# ---------------------------------------------------------------- 표 모양 (목록 / 항목 / 배치 / 서식 / 제목)
# 한 문서에 여러 모양의 표가 섞인 공고·지난 제안서는 표마다 모양을 보고 읽는 방법을 고른다.
# 회사 자료(엑셀, 증빙, 이력서)는 문서 유형으로 읽는 방법이 정해져 있다.

HEADING_TABLE = "제목"   # 번호와 제목만 있는 한 줄 표 (예: "3 | | 입찰일정")
LIST_TABLE = "목록"      # 머리글 행 + 행마다 같은 열 (실적 표, 배점 표)
PAIR_TABLE = "항목"      # "이름 칸 | 값 칸" (이력서, 증명서, 회사 개요)
LAYOUT_TABLE = "배치"    # 글을 담으려고 쓴 표 (문서 전체가 표 안, 글 상자)
FORM_TABLE = "서식"      # 채워 낼 양식 (빈 칸이 대부분)


class TableView(NamedTuple):
    """표 하나를 모양에 따라 읽은 결과."""
    shape: str                                   # 제목, 목록, 항목, 배치, 서식
    reason: str                                  # 그 모양으로 본 이유 (확인용)
    rows: dict[int, dict[int, Block]]            # 글자가 있는 행만
    header: TableHeader | None                   # 목록 표의 머리글
    pairs: list[tuple[Block, Block | None]]      # 항목 표의 (이름 칸, 값 칸). 값 칸이 없으면 None


def table_width(rows: dict[int, dict[int, Block]]) -> int:
    """표의 열 수 (병합된 칸이 덮는 열 포함)."""
    return max((column + cell.column_span for row in rows.values() for column, cell in row.items()), default=0)


def count_outside_paragraphs(blocks: list[Block]) -> int:
    """표 밖의 글자 있는 문단·줄 수 (문서 전체가 표 안에 있는지 볼 때)."""
    return sum(block.kind != "cell" and bool(block.text) for block in blocks)


def known_pair_labels(rules: Rules) -> set[str]:
    """항목 표의 이름 칸으로 아는 이름 (회사 수치, 인력, 증명서 항목 이름). 4열 항목 표를 알아볼 때 쓴다."""
    labels: dict[str, str] = {}
    for labels_by_field in (
        rules.company_figures.items, rules.staff.labels.model_dump(),
        rules.performance.certificate_labels.model_dump(), rules.certification.labels.model_dump(),
    ):
        labels.update(labels_to_fields(labels_by_field))
    return set(labels)


def read_table(
    rows: dict[int, dict[int, Block]],
    rules: Rules,
    outside_paragraphs: int,
    filled_rows: dict[int, dict[int, Block]] | None = None,
) -> TableView:
    """표 하나의 모양을 정하고, 모양에 맞게 읽는다 (config의 tables).

    모양은 언제나 병합 칸을 채우지 않은 표(rows)로 정한다 (카드와 공고 구조가 같은 표를 같은 모양으로 보게).
    filled_rows(병합 칸을 채운 같은 표)를 주면 목록 표의 머리글과 행은 그것으로 읽는다.
    outside_paragraphs는 문서에서 표 밖의 글자 있는 문단 수다 (문서 전체가 표 안에 있는지 볼 때).
    """
    rows = {number: row for number, row in rows.items() if any(cell.text for cell in row.values())}
    if not rows:
        return TableView(LAYOUT_TABLE, "글자가 없는 표", rows, None, [])
    shape, reason = table_shape(rows, rules, outside_paragraphs)
    if shape == LIST_TABLE and filled_rows is not None:
        rows = {number: row for number, row in filled_rows.items() if any(cell.text for cell in row.values())}
    if shape == LIST_TABLE:
        return TableView(shape, reason, rows, list_header(rows), [])
    if shape == PAIR_TABLE:
        return TableView(shape, reason, rows, None, pair_cells(rows, rules) or [])
    return TableView(shape, reason, rows, None, [])


# 고르는 칸: "□ 동의 / □ 거부", "□ 예 □ 아니오"처럼 □ 뒤에 짧은 선택지가 둘 이상. 서식에서 사람이 체크할 칸이다
CHOICE_CELL_PATTERN = re.compile(r"(?:[□☐]\s*[^□☐/]{1,15}?\s*/?\s*){2,}")


def is_fill_in_cell(text: str) -> bool:
    """사람이 채울 칸인지: 비었거나, 고르는 칸(□ 선택지 둘 이상). 서식 표를 알아볼 때 빈 칸으로 센다."""
    return not text or bool(CHOICE_CELL_PATTERN.fullmatch(text.strip()))


def table_shape(rows: dict[int, dict[int, Block]], rules: Rules, outside_paragraphs: int) -> tuple[str, str]:
    """표 모양과 그렇게 본 이유. 위에서부터 차례로 본다 (빈 행은 미리 뺀 표)."""
    settings = rules.tables
    row_numbers = sorted(rows)
    first = [rows[row_numbers[0]][column] for column in sorted(rows[row_numbers[0]]) if rows[row_numbers[0]][column].text]
    width = table_width(rows)
    if len(rows) == 1 and 1 <= len(first) <= 2 and sum(len(cell.text) for cell in first) <= settings.heading_max_length:
        return HEADING_TABLE, "한 줄에 글자 칸 1~2개"
    if len(rows) >= settings.layout_min_rows and outside_paragraphs <= settings.layout_max_outside_paragraphs:
        return LAYOUT_TABLE, "문서의 글이 거의 다 표 안에 있음"
    if width == 1:
        return LAYOUT_TABLE, "한 열짜리 표 (글 상자)"
    if width <= 2 and first and (marker_kind(first[0].text)[0] or max(len(cell.text) for cell in first) >= settings.box_min_length):
        return LAYOUT_TABLE, "두 열 이하이고 첫 행이 번호 글이나 긴 글 (글 상자)"
    cells = [cell for row in rows.values() for cell in row.values()]
    empty_share = sum(is_fill_in_cell(cell.text) for cell in cells) / len(cells)
    marker_share = sum(any(not is_fill_in_cell(cell.text) and marker_kind(cell.text)[0] for cell in row.values())
                       for row in rows.values()) / len(rows)
    if empty_share >= settings.form_min_empty and marker_share < 0.5:
        return FORM_TABLE, f"빈 칸이 {empty_share:.0%}"
    if pair_cells(rows, rules) is not None:
        return PAIR_TABLE, "이름 칸 | 값 칸"
    return LIST_TABLE, "머리글 행 + 같은 열의 행"


def is_label_text(text: str, rules: Rules) -> bool:
    """항목 표의 이름 칸처럼 보이는지: 짧고, 번호 기호로 시작하지 않고, 날짜·숫자가 아니다."""
    stripped = text.strip()
    return (
        0 < len(stripped) <= rules.tables.header_max_length
        and not marker_kind(stripped)[0]
        and not NUMBER_PATTERN.fullmatch(stripped)
        and parse_period(stripped) is None
    )


def pair_cells(rows: dict[int, dict[int, Block]], rules: Rules) -> list[tuple[Block, Block | None]] | None:
    """항목 표면 (이름 칸, 값 칸) 목록, 아니면 None.

    - 두 열 표: 첫 열이 이름 칸처럼 보이는 행이 pair_min_label_share 이상. 첫 행 칸이 pair_header_words로 끝나면
      머리글 행이라 뺀다 (예: "항목 | 내용", "추진 전략 | 주요 내용").
      첫 열이 날짜인 표(연혁)는 목록 표다.
    - 세 열 이상 표: "이름 | 값 | 이름 | 값 …" 격자 (예: 회사 기본사항 4열, 제안서의 사람별 이력 표 9열).
      아는 이름(known_pair_labels)이 있는 행이 2개 이상이고, 아는 이름이 두 개 이상 나란히 있는 행이 있을 때만
      (모양만으로는 목록 표와 구별할 수 없으므로). 이름 칸의 열은 아는 이름이 나온 열이고, 그 열의 모르는 이름도 이름 칸이다.
      머리글 한 행에만 아는 이름이 되풀이되면 목록 표다 (예: "계약금액 | 인지 | 계약금액 | 인지"),
      한 행에 아는 이름이 하나뿐인 표는, 머리글 행 없이 첫 행부터 아는 이름으로 시작할 때만 항목 표다
      (예: "임직원 | 42명 | 2025-11". "항목 | 수치 | 기준" 머리글이 있으면 목록 표).
    """
    settings = rules.tables
    width = table_width(rows)
    row_numbers = sorted(rows)
    header_words = {compact(word) for word in settings.pair_header_words}
    if width == 2:
        first_row = rows[row_numbers[0]]
        if any(compact(cell.text).endswith(word) for cell in first_row.values() if cell.text for word in header_words):
            row_numbers = row_numbers[1:]   # 머리글 행 (예: "항목 | 내용", "추진 전략 | 주요 내용")
        label_columns = [0]
    elif width >= 3:
        known = known_pair_labels(rules)

        def is_known_pair(row: dict[int, Block], column: int) -> bool:
            """이 칸이 아는 이름이고, 바로 오른쪽 칸이 글자가 있는 값(다른 아는 이름이 아님)인지.
            목록 표의 머리글("연번 | 성명 | 직위 …")은 이름 오른쪽이 또 이름이라 짝이 아니다."""
            right = row.get(column + row[column].column_span)
            return (compact(row[column].text) in known and right is not None and bool(right.text)
                    and compact(right.text) not in known)

        labels_by_row = [[column for column in row if is_known_pair(row, column)] for row in rows.values()]
        rows_with_label = sum(bool(columns) for columns in labels_by_row)
        label_columns = sorted({column for columns in labels_by_row for column in columns})
        first_row = rows[row_numbers[0]]
        side_by_side = max(len(columns) for columns in labels_by_row) >= 2        # 한 행에 이름 칸이 둘 이상 (격자)
        first_column_only = label_columns == [0] and 0 in first_row and is_known_pair(first_row, 0)   # 머리글 없는 "이름 | 값 | 기준일"
        if rows_with_label < 2 or not (side_by_side or first_column_only):
            return None
    else:
        return None
    pairs, labels = [], 0
    for number in row_numbers:
        row = rows[number]
        for column in label_columns:
            label = row.get(column)
            if label is None or not label.text:
                continue
            pairs.append((label, row.get(column + label.column_span)))
            labels += is_label_text(label.text, rules)
    if not pairs or labels / len(pairs) < settings.pair_min_label_share:
        return None
    return pairs


# ---------------------------------------------------------------- 값 해석 (날짜, 기간, 금액, 개수)

# 날짜 하나: "2025", "2025-11", "2025.11.03", "2025년 11월 3일". 앞뒤에 숫자가 붙은 큰 수(금액 등)는 날짜로 보지 않는다.
DATE_PATTERN = re.compile(
    r"(?<!\d)(\d{4})(?!\d)"
    r"(?:\s*[.\-/년]\s*(\d{1,2})(?!\d))?"
    r"(?:\s*[.\-/월]\s*(\d{1,2})(?!\d))?"
)

# 날짜만 있는 줄 (증명서 아래쪽의 발급일). 예: "2023년 5월 15일", "2023.05.15."
STANDALONE_DATE_PATTERN = re.compile(r"^\s*\d{4}\s*[.\-/년]\s*\d{1,2}\s*[.\-/월]\s*\d{1,2}\s*[일.]?\s*$")

# 범위 표시. 이것이 있으면 날짜가 정확히 2개여야 한다 ("2025.11.03 ~ 11.07"처럼 줄여 쓴 끝 날짜를 하루로 잘못 읽지 않게).
RANGE_MARKER_PATTERN = re.compile(r"[~∼〜]|부터|까지")

OPEN_RANGE_PATTERN = re.compile(r"[~∼〜]|부터")     # 시작만 있고 끝이 빠진 범위 ("2025.09.22 ~")

NUMBER_PATTERN = re.compile(r"\d[\d,]*(?:\.\d+)?")

PRECISION_ORDER = ["day", "month", "year"]           # 뒤로 갈수록 거친 단위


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


def parse_amount(
    text: str, rules: Rules, default_unit: int = 1, default_vat: VatStatus = VatStatus.UNKNOWN
) -> Amount | None:
    """금액 글자를 원 단위로 해석한다. 예: "24,000,000원(부가세 별도)", "14500"(천원 머리글 아래).

    숫자 바로 뒤에 단위(원, 천원, 천만 원 등. 띄어쓰기 무시)가 있으면 그 단위를, 없으면 default_unit(머리글의 단위)을 쓴다.
    VAT 표기도 금액 글자에 있으면 그것을, 없으면 default_vat(머리글의 표기)을 쓴다.
    숫자가 없거나 2개 이상이면(예: "1억 2천만원") 잘못 읽지 않도록 None을 돌려준다.
    """
    numbers = NUMBER_PATTERN.findall(text)
    if len(numbers) != 1:
        return None
    number_match = NUMBER_PATTERN.search(text)
    after_number = "".join(text[number_match.end():].split())   # "1천만 원"처럼 단위 사이 띄어쓰기를 무시한다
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
    for status, words in [
        (VatStatus.INCLUDED, keywords.included),
        (VatStatus.EXCLUDED, keywords.excluded),
        (VatStatus.EXEMPT, keywords.exempt),
    ]:
        if has_any_word(text, words):
            return status
    return VatStatus.UNKNOWN


def parse_single_number(text: str) -> float | None:
    """글자 안의 숫자 하나. 예: "1.5시간" → 1.5, "1,200명" → 1200. 숫자가 정확히 하나가 아니면 None."""
    numbers = NUMBER_PATTERN.findall(text)
    return float(numbers[0].replace(",", "")) if len(numbers) == 1 else None


def parse_count(text: str) -> int | None:
    """인원 같은 개수를 해석한다. 예: "210", "30명". 숫자가 정확히 하나가 아니거나 소수면 None."""
    number = parse_single_number(text)
    return int(number) if number is not None and number.is_integer() else None


def first_keyword_match(text: str, keywords_by_name: dict[str, list[str]]) -> str | None:
    """글자에 키워드가 들어 있는 첫 이름을 돌려준다. 띄어쓰기·대소문자는 무시한다. 없으면 None.

    keywords_by_name의 순서가 우선순위다 (위의 것을 먼저 본다).
    문서 유형(파일 경로), 인증·수상 종류(제목, 파일명)를 정할 때 같이 쓴다.
    """
    for name, keywords in keywords_by_name.items():
        if has_any_word(text, keywords):
            return name
    return None
