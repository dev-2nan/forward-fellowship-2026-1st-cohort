"""pdf 읽기 (pdfplumber 사용, MIT 라이선스).

쪽마다 글자 줄과 표를 읽어 문서 구조(TextItem, Table)로 만들고,
Block과 위치는 common.make_document_blocks()가 만든다. 위치에는 쪽 번호(1부터)가 들어간다.
pdf에는 문단 정보가 없으므로 줄 단위로 읽는다(Block 종류는 줄, 위치는 쪽 번호와 쪽 안의 줄 번호).
기울어진 글자(워터마크, 도장, 세로 글자)는 같은 방향끼리 모아 그 방향을 따라 한 줄로 잇는다.

한계
- pdf에는 "여기가 표"라는 정보가 없어서, 선과 배치를 보고 표를 짐작한다.
  글자는 정확하지만 표의 행·열 번호는 실제와 다를 수 있다.
- 글자가 없는 pdf(스캔 이미지 등)는 읽을 수 없다. 조용히 넘어가지 않도록 오류로 알린다(OCR 필요).
"""
from __future__ import annotations

from pathlib import Path

import pdfplumber
from pdfplumber.page import Page
from pdfplumber.table import Table as PdfTable

from ...schemas import Block
from .common import Table, TableCell, TextItem, make_document_blocks

# 글자의 회전 행렬(matrix)에서 기울기 성분이 이보다 크면 기울어진 글자로 본다.
ROTATION_TOLERANCE = 0.01


def read_pdf(file: Path) -> list[Block]:
    """pdf 파일을 쪽 순서대로 읽어 Block 목록으로 돌려준다. 글자가 하나도 없으면 ValueError."""
    with pdfplumber.open(str(file)) as document:
        if not any(page.chars for page in document.pages):
            raise ValueError("글자가 없는 pdf (스캔 이미지일 수 있음, OCR 필요)")
        pages = [read_pdf_page(page) for page in document.pages]
    return make_document_blocks(pages, unit="page", text_unit="line")


def read_pdf_page(page: Page) -> list[TextItem | Table]:
    """쪽 하나를 줄·표 목록으로 읽는다. 위에서 아래, 왼쪽에서 오른쪽 순서로 놓는다.

    - 표 안의 글자는 표에서 읽으므로, 줄로 읽을 때는 표 영역 밖의 글자만 남긴다.
    - 곧은 글자는 줄 단위로, 기울어진 글자는 방향별로 따로 모아 읽는다.
    """
    tables = page.find_tables()
    table_areas = [table.bbox for table in tables]

    def is_outside_tables(page_object: dict) -> bool:
        """글자 같은 쪽 안의 요소가 어느 표 영역에도 들어 있지 않은지 확인한다."""
        return not any(is_inside(page_object, area) for area in table_areas)

    def is_straight_and_outside_tables(page_object: dict) -> bool:
        """표 밖에 있고, 기울어진 글자가 아닌 요소인지 확인한다. (선·그림 같은 글자 아닌 요소도 남긴다)"""
        is_rotated_char = page_object.get("object_type") == "char" and is_rotated(page_object)
        return is_outside_tables(page_object) and not is_rotated_char

    items_with_position = []  # (위쪽 좌표, 왼쪽 좌표, 줄 또는 표)
    for line in page.filter(is_straight_and_outside_tables).extract_text_lines():
        items_with_position.append((line["top"], line["x0"], TextItem(text=line["text"], tables=[])))
    rotated_chars = [char for char in page.chars if is_rotated(char) and is_outside_tables(char)]
    for top, left, text in join_rotated_chars(rotated_chars):
        items_with_position.append((top, left, TextItem(text=text, tables=[])))
    for table in tables:
        left, top, _right, _bottom = table.bbox
        items_with_position.append((top, left, read_pdf_table(table)))

    items_with_position.sort(key=lambda entry: (entry[0], entry[1]))
    return [item for _top, _left, item in items_with_position]


def is_rotated(char: dict) -> bool:
    """글자가 기울어져 있는지 확인한다. 회전 행렬 (a, b, c, d, e, f)에서 b와 c가 기울기 성분이다."""
    _a, b, c, _d, _e, _f = char["matrix"]
    return abs(b) > ROTATION_TOLERANCE or abs(c) > ROTATION_TOLERANCE


def join_rotated_chars(chars: list[dict]) -> list[tuple[float, float, str]]:
    """기울어진 글자를 같은 방향끼리 모아, 그 방향을 따라 순서대로 이어 붙인다.

    회전 행렬의 (a, b)가 글자가 나아가는 방향이고 (e, f)가 글자의 시작점이므로,
    시작점을 방향에 비춘 값(e·a + f·b)이 작은 글자부터 놓으면 글자 순서가 된다.
    돌려주는 값: 방향마다 (가장 위쪽 좌표, 가장 왼쪽 좌표, 이어 붙인 글자)
    """
    chars_by_direction: dict[tuple[float, float], list[dict]] = {}
    for char in chars:
        a, b = char["matrix"][0], char["matrix"][1]
        chars_by_direction.setdefault((round(a, 2), round(b, 2)), []).append(char)

    joined = []
    for (a, b), same_direction_chars in chars_by_direction.items():
        ordered = sorted(same_direction_chars, key=lambda char: char["matrix"][4] * a + char["matrix"][5] * b)
        text = "".join(char["text"] for char in ordered)
        top = min(char["top"] for char in ordered)
        left = min(char["x0"] for char in ordered)
        joined.append((top, left, text))
    return joined


def is_inside(page_object: dict, area: tuple[float, float, float, float]) -> bool:
    """요소의 가운데 점이 영역 안에 있는지 확인한다. area는 (왼쪽, 위, 오른쪽, 아래) 좌표다."""
    left, top, right, bottom = area
    center_x = (page_object["x0"] + page_object["x1"]) / 2
    center_y = (page_object["top"] + page_object["bottom"]) / 2
    return left <= center_x <= right and top <= center_y <= bottom


def read_pdf_table(table: PdfTable) -> Table:
    """찾아낸 표 하나를 읽는다. 병합으로 가려진 칸(None)은 건너뛰고, 빈 칸("")은 남긴다.

    병합 수는 셀 영역이 표의 열 경계(셀 왼쪽 끝들)와 행 경계(셀 위쪽 끝들)를 몇 개 덮는지로 센다.
    """
    cell_areas = [area for row in table.rows for area in row.cells if area is not None]
    column_edges = sorted({round(area[0], 1) for area in cell_areas})
    row_edges = sorted({round(area[1], 1) for area in cell_areas})

    def covered_edges(edges: list[float], start: float, end: float) -> int:
        """start 이상 end 미만에 드는 경계 수 (최소 1)."""
        return max(1, sum(start - 0.5 <= edge < end - 0.5 for edge in edges))

    cells = []
    for row_number, (row, texts) in enumerate(zip(table.rows, table.extract())):
        for column_number, (area, text) in enumerate(zip(row.cells, texts)):
            if area is None or text is None:
                continue
            left, top, right, bottom = area
            cells.append(TableCell(
                row=row_number, column=column_number, text=text,
                row_span=covered_edges(row_edges, top, bottom),
                column_span=covered_edges(column_edges, left, right),
            ))
    return Table(cells)
