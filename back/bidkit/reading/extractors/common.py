"""모든 추출기가 같이 쓰는 처리: 텍스트 정리, Block 만들기, 문서 구조를 Block으로 바꾸기.

형식별 추출기는 파일을 읽어 아래의 문서 구조(TextItem, Table, TableCell)까지만 만들고,
Block과 위치(Location)는 make_document_blocks()가 한곳에서 만든다.
그래서 docx, hwpx, hwp, pdf가 같은 위치 규칙을 쓰고, 새 형식도 구조만 만들면 같은 규칙을 따른다.

이 구조들은 추출기 안에서만 잠깐 쓰고 저장하지 않으므로 schemas.py가 아니라 여기에 둔다.
"""
from __future__ import annotations

import unicodedata
from typing import Literal, NamedTuple

from ...schemas import Block, Location

# 글자 덩어리의 단위. 문단 정보가 있는 형식(docx, hwp, hwpx)은 문단, 없는 형식(txt, pdf)은 줄이다.
TextUnit = Literal["paragraph", "line"]


# ---------------------------------------------------------------- 텍스트 정리, Block 하나 만들기

def clean_text(text: str) -> str:
    """텍스트를 정리한다: 한글 NFC 통일, 제어문자 제거, 공백을 한 칸으로 줄이기.

    숫자와 날짜 표기는 건드리지 않는다.
    """
    text = unicodedata.normalize("NFC", text)
    # 제어문자(눈에 안 보이는 특수 문자)는 지우되, 탭·줄바꿈 같은 공백은 남긴다.
    text = "".join(
        character for character in text
        if unicodedata.category(character) != "Cc" or character.isspace()
    )
    # split()은 모든 종류의 공백(탭, 전각 공백 등)으로 나누므로, 다시 한 칸 띄어 붙이면 정리된다.
    return " ".join(text.split())


def make_text_block(kind: TextUnit, text: str, location: Location) -> Block | None:
    """문단 또는 줄 Block을 만든다. 정리한 뒤 비어 있으면 None을 돌려준다(빈 문단·빈 줄은 간격용이라 남기지 않는다)."""
    cleaned_text = clean_text(text)
    if not cleaned_text:
        return None
    return Block(kind=kind, text=cleaned_text, location=location)


def make_cell_block(text: str, location: Location, row_span: int = 1, column_span: int = 1) -> Block:
    """표 셀 Block을 만든다. 빈 셀도 text가 ""인 Block으로 남긴다(입력란이나 값이 빠진 칸을 알아볼 수 있게).

    병합된 셀은 차지하는 행·열 수(row_span, column_span)를 함께 남긴다.
    """
    return Block(kind="cell", text=clean_text(text), location=location, row_span=row_span, column_span=column_span)


# ---------------------------------------------------------------- 문서 구조

class TableCell(NamedTuple):
    """표 셀 하나: 행·열 주소(0부터)와 글자. 병합된 셀은 왼쪽 위 칸의 주소로 한 번만 넣고, 차지하는 행·열 수를 적는다."""
    row: int
    column: int
    text: str
    row_span: int = 1
    column_span: int = 1


class Table(NamedTuple):
    """표 하나: 셀 목록."""
    cells: list[TableCell]


class TextItem(NamedTuple):
    """글자 덩어리 하나: 형식에 따라 문단(docx, hwp, hwpx) 또는 줄(pdf)이다.

    한글 문서는 표가 문단 안에 들어 있어서 tables를 쓴다. docx·pdf처럼 표가 글자와 나란히 있는 형식은
    tables를 비워 두고 Table을 목록에 바로 넣는다.
    """
    text: str
    tables: list[Table]


def make_document_blocks(
    sections: list[list[TextItem | Table]],
    unit: Literal["section", "page"] | None = "section",
    text_unit: TextUnit = "paragraph",
) -> list[Block]:
    """문서 구조를 Block 목록으로 바꾼다. 모든 문서 형식이 이 함수로 같은 위치 규칙을 쓴다.

    sections는 문서를 나누는 단위(구역 또는 쪽)마다 글자 덩어리·표 목록을 담는다.
    unit은 그 나누는 단위의 종류다.
    - "section": 한글 문서의 구역. 위치의 section 칸에 0부터 적는다.
    - "page": PDF의 쪽. 위치의 page 칸에 1부터 적는다.
    - None: 나누는 단위가 없는 형식(docx). 둘 다 비워 둔다.
    text_unit은 글자 덩어리의 단위다.
    - "paragraph": Block 종류는 문단, 위치의 paragraph 칸에 0부터 적는다.
    - "line": Block 종류는 줄, 위치의 line 칸에 1부터 적는다.

    위치 규칙
    - 문단·줄 번호: 나누는 단위마다 새로 센다. 빈 문단·빈 줄도 번호는 차지한다(Block은 만들지 않는다).
    - 표 번호: 문서 전체에서 0부터 이어서 센다.
    - 문단 안에 든 표의 셀은 그 문단 번호를 함께 남긴다.
    """
    blocks = []
    table_number = 0
    for unit_index, items in enumerate(sections):
        unit_location = Location(
            section=unit_index if unit == "section" else None,
            page=unit_index + 1 if unit == "page" else None,
        )
        text_index = -1
        for item in items:
            if isinstance(item, Table):  # 글자와 나란히 있는 표
                blocks.extend(make_table_blocks(item, unit_location, table_number))
                table_number += 1
                continue
            text_index += 1
            if text_unit == "paragraph":
                text_location = unit_location.model_copy(update={"paragraph": text_index})
            else:
                text_location = unit_location.model_copy(update={"line": text_index + 1})
            block = make_text_block(text_unit, item.text, text_location)
            if block:
                blocks.append(block)
            for table in item.tables:  # 문단 안에 든 표
                blocks.extend(make_table_blocks(table, text_location, table_number))
                table_number += 1
    return blocks


def make_table_blocks(table: Table, base_location: Location, table_number: int) -> list[Block]:
    """표 하나를 셀 Block 목록으로 바꾼다.

    위치는 base_location(구역·쪽·문단 번호)에 표 번호와 셀의 행·열 주소를 더한 것이다.
    """
    return [
        make_cell_block(
            cell.text,
            base_location.model_copy(update={"table": table_number, "row": cell.row, "column": cell.column}),
            cell.row_span,
            cell.column_span,
        )
        for cell in table.cells
    ]
