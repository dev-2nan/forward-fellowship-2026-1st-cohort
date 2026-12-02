"""txt, docx, xlsx 읽기."""
from __future__ import annotations

from datetime import datetime, time
from pathlib import Path

import docx
import openpyxl
from docx.table import Table as DocxTable

from ...schemas import Block, Location
from .common import (
    Table,
    TableCell,
    TextItem,
    make_cell_block,
    make_document_blocks,
    make_text_block,
)

# 한국어 txt 파일에서 흔한 인코딩. 앞에서부터 차례로 시도한다.
TEXT_ENCODINGS = ("utf-8-sig", "cp949")


# ---------------------------------------------------------------- txt

def decode_korean_text(raw_bytes: bytes) -> str:
    """바이트를 UTF-8, CP949 순서로 읽어 문자열로 바꾼다. 둘 다 안 되면 ValueError."""
    for encoding in TEXT_ENCODINGS:
        try:
            return raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("인코딩을 알 수 없음 (UTF-8, CP949 아님)")


def read_txt(file: Path) -> list[Block]:
    """txt 파일을 줄 Block 목록으로 읽는다. 위치는 줄 번호(1부터)이고, 빈 줄은 건너뛴다."""
    text = decode_korean_text(file.read_bytes())
    blocks = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        block = make_text_block("line", line, Location(line=line_number))
        if block:
            blocks.append(block)
    return blocks


# ---------------------------------------------------------------- docx

def read_docx(file: Path) -> list[Block]:
    """docx 파일을 문서 순서대로 읽어 Block 목록으로 돌려준다.

    docx는 표가 문단과 나란히 있으므로, 표를 문단 목록에 바로 넣는다. 구역 번호는 쓰지 않는다.
    """
    document = docx.Document(str(file))
    items: list[TextItem | Table] = []
    for item in document.iter_inner_content():  # 문단과 표를 문서에 나온 순서대로 돌려준다
        if isinstance(item, DocxTable):
            items.append(read_docx_table(item))
        else:
            items.append(TextItem(text=item.text, tables=[]))
    return make_document_blocks([items], unit=None)


def read_docx_table(table: DocxTable) -> Table:
    """docx 표 하나를 읽는다. 셀 주소는 행·열 순서로 센다.

    병합된 셀은 python-docx가 칸마다 같은 셀을 반복해서 돌려주므로, 처음 나온 칸에서만 셀을 만들고
    같은 셀이 나온 행·열의 수를 병합 수로 적는다.
    """
    # 셀 요소(_tc)를 열쇠로 쓴다. id()는 쓰지 않는다: lxml은 요소 객체를 그때그때 새로 만들 수 있어
    # 같은 셀이라도 id가 달라질 수 있다. 요소를 dict에 넣어 두면 같은 객체가 유지된다.
    first_position: dict[object, tuple[int, int]] = {}
    rows_of: dict[object, set[int]] = {}
    columns_of: dict[object, set[int]] = {}
    text_of: dict[object, str] = {}
    for row_number, row in enumerate(table.rows):
        for column_number, cell in enumerate(row.cells):
            cell_id = cell._tc  # 병합된 칸들은 같은 셀 요소(_tc)를 가리킨다
            if cell_id not in first_position:
                first_position[cell_id] = (row_number, column_number)
                text_of[cell_id] = cell.text
            rows_of.setdefault(cell_id, set()).add(row_number)
            columns_of.setdefault(cell_id, set()).add(column_number)
    return Table([
        TableCell(row=row, column=column, text=text_of[cell_id],
                  row_span=len(rows_of[cell_id]), column_span=len(columns_of[cell_id]))
        for cell_id, (row, column) in first_position.items()
    ])


# ---------------------------------------------------------------- xlsx

def read_xlsx(file: Path) -> list[Block]:
    """xlsx·xlsm 파일의 모든 시트를 읽는다. 값이 있는 칸을 모두 담는 범위(예: A1:G14) 안의 셀마다 셀 Block을 만든다.

    범위 안의 빈 셀은 text가 ""인 Block으로 남긴다(값이 빠진 칸을 알아볼 수 있게).
    범위 밖의 빈 칸은 읽지 않는다: 서식만 칠한 칸까지 시트가 쓰는 범위로 잡혀 빈 칸이 수십만 개가 되는 파일이 있다.
    xlsm의 매크로는 읽지 않는다 (셀 값만).
    병합된 셀은 다른 형식과 같이 왼쪽 위 칸에만 Block을 만들고 병합 수를 적는다(병합으로 가려진 칸은 뺀다).
    수식은 엑셀에 마지막으로 저장된 계산 결과를 읽는다. 셀 메모는 읽지 않는다.
    """
    workbook = openpyxl.load_workbook(str(file), data_only=True)
    blocks = []
    for sheet in workbook.worksheets:
        span_of = {}       # 병합 범위의 왼쪽 위 칸 (행, 열) → (행 수, 열 수)
        covered = set()    # 병합으로 가려진 칸 (행, 열)
        for merged in sheet.merged_cells.ranges:
            span_of[(merged.min_row, merged.min_col)] = (merged.max_row - merged.min_row + 1,
                                                         merged.max_col - merged.min_col + 1)
            covered |= {(row, column) for row in range(merged.min_row, merged.max_row + 1)
                        for column in range(merged.min_col, merged.max_col + 1)} - {(merged.min_row, merged.min_col)}
        box = filled_box(sheet)
        if box is None:   # 값이 하나도 없는 시트
            continue
        first_row, last_row, first_column, last_column = box
        for row in sheet.iter_rows(min_row=first_row, max_row=last_row, min_col=first_column, max_col=last_column):
            for cell in row:
                if (cell.row, cell.column) in covered:
                    continue
                text = "" if cell.value is None else excel_value_to_text(cell.value)
                # 행·열 번호는 표와 같이 0부터 센다. 셀 주소(D2)는 사람이 알아보는 표기로 함께 남긴다.
                location = Location(sheet=sheet.title, cell=cell.coordinate, row=cell.row - 1, column=cell.column - 1)
                row_span, column_span = span_of.get((cell.row, cell.column), (1, 1))
                blocks.append(make_cell_block(text, location, row_span, column_span))
    workbook.close()
    return blocks


def filled_box(sheet) -> tuple[int, int, int, int] | None:
    """값이 있는 칸을 모두 담는 범위 (첫 행, 끝 행, 첫 열, 끝 열; 1부터). 값이 있는 병합 칸은 병합 범위 끝까지.
    값이 없으면 None."""
    rows, columns = [], []
    for row in sheet.iter_rows():   # values_only=True는 큰 시트에서 몇 분이 걸려 칸으로 돈다
        filled = [cell.column for cell in row if cell.value not in (None, "")]
        if filled:
            rows.append(row[0].row)
            columns += [filled[0], filled[-1]]
    for merged in sheet.merged_cells.ranges:
        if sheet.cell(merged.min_row, merged.min_col).value not in (None, ""):
            rows.append(merged.max_row)
            columns.append(merged.max_col)
    rows.sort()
    if not rows:
        return None
    return rows[0], rows[-1], min(columns), max(columns)


def excel_value_to_text(value: object) -> str:
    """엑셀 셀 값을 문자열로 바꾼다.

    날짜는 2025-11-03 형식, 소수점 없는 실수(24000000.0)는 정수(24000000)로 적는다. 나머지는 그대로 문자열로 바꾼다.
    """
    if isinstance(value, datetime):
        if value.time() == time(0, 0):
            return value.date().isoformat()
        return value.isoformat(sep=" ")
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)
