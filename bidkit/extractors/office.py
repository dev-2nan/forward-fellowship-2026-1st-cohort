"""txt, docx, xlsx 읽기."""
from __future__ import annotations

from datetime import datetime, time
from pathlib import Path

import docx
import openpyxl
from docx.table import Table as DocxTable

from ..records import Block, Location
from .common import (
    TextItem,
    Table,
    TableCell,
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

    병합된 셀은 python-docx가 칸마다 같은 셀을 반복해서 돌려주므로, 처음 나온 칸에서만 셀을 만든다.
    """
    cells = []
    seen_cells = set()
    for row_number, row in enumerate(table.rows):
        for column_number, cell in enumerate(row.cells):
            cell_id = id(cell._tc)  # 병합된 칸들은 같은 셀 요소(_tc)를 가리킨다
            if cell_id in seen_cells:
                continue
            seen_cells.add(cell_id)
            cells.append(TableCell(row=row_number, column=column_number, text=cell.text))
    return Table(cells)


# ---------------------------------------------------------------- xlsx

def read_xlsx(file: Path) -> list[Block]:
    """xlsx 파일의 모든 시트를 읽는다. 시트가 쓰는 범위(예: A1:G14) 안의 셀마다 셀 Block을 만든다.

    범위 안의 빈 셀은 text가 ""인 Block으로 남긴다(값이 빠진 칸을 알아볼 수 있게).
    수식은 엑셀에 마지막으로 저장된 계산 결과를 읽는다. 셀 메모는 읽지 않는다.
    """
    workbook = openpyxl.load_workbook(str(file), data_only=True)
    blocks = []
    for sheet in workbook.worksheets:
        for row in sheet.iter_rows():  # 시트가 쓰는 범위만 돈다
            for cell in row:
                text = "" if cell.value is None else excel_value_to_text(cell.value)
                # 행·열 번호는 표와 같이 0부터 센다. 셀 주소(D2)는 사람이 알아보는 표기로 함께 남긴다.
                location = Location(sheet=sheet.title, cell=cell.coordinate, row=cell.row - 1, column=cell.column - 1)
                blocks.append(make_cell_block(text, location))
    workbook.close()
    return blocks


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
