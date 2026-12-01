"""한글 문서(hwpx, hwp) 읽기.

두 형식은 저장 방식만 다르고 문서 구조는 같다: 구역 → 문단 → (문단 안의) 표 → 셀 → 셀 안의 문단.
- hwpx: ZIP 파일 안의 XML (Contents/section0.xml ...)
- hwp: OLE 파일 안의 바이너리 레코드 (BodyText/Section0 ...)
여기서는 파일을 읽어 문서 구조(TextItem, Table, TableCell)까지만 만들고,
Block과 위치는 common.make_document_blocks()가 만든다.

- 두 형식 모두 셀마다 행·열 주소가 적혀 있어서, 병합된 셀도 주소 하나로 한 번만 읽힌다.
- 표 안에 표가 또 있으면 따로 나누지 않고 바깥 셀의 글자에 포함한다.
- 본문만 읽는다. 머리말·꼬리말·각주·글상자 안의 글자는 아직 읽지 않는다.
"""
from __future__ import annotations

import re
import zipfile
import zlib
from pathlib import Path
from typing import NamedTuple
from xml.etree import ElementTree

import olefile

from ...schemas import Block
from .common import Table, TableCell, TextItem, make_document_blocks

# ---------------------------------------------------------------- hwpx (ZIP + XML)

# hwpx 문단 관련 태그의 XML 이름공간.
# 접속하는 주소가 아니라 태그를 구분하는 이름표다. hwpx 파일 안에 이 문자열이 그대로 적혀 있어서
# 글자 하나까지 같아야 태그를 찾을 수 있다. 페이지가 없어져도 동작에는 영향이 없다.
HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
SECTION_FILE_PATTERN = re.compile(r"Contents/section(\d+)\.xml")


def read_hwpx(file: Path) -> list[Block]:
    """hwpx 파일을 구역 순서대로 읽어 Block 목록으로 돌려준다."""
    with zipfile.ZipFile(file) as archive:
        sections = [
            read_hwpx_section(ElementTree.fromstring(archive.read(section_file)))
            for section_file in list_section_files(archive)
        ]
    return make_document_blocks(sections)


def list_section_files(archive: zipfile.ZipFile) -> list[str]:
    """ZIP 안의 본문 파일(Contents/sectionN.xml)을 번호순으로 돌려준다."""
    section_files = [name for name in archive.namelist() if SECTION_FILE_PATTERN.fullmatch(name)]
    return sorted(section_files, key=lambda name: int(SECTION_FILE_PATTERN.fullmatch(name).group(1)))


def read_hwpx_section(section: ElementTree.Element) -> list[TextItem]:
    """구역 XML 하나를 문단 목록으로 읽는다. 문단 안에 든 표도 함께 읽는다."""
    return [
        TextItem(
            text=paragraph_text(paragraph),
            tables=[read_hwpx_table(table) for table in paragraph.findall(f"{HP}run/{HP}tbl")],
        )
        for paragraph in section.findall(f"{HP}p")
    ]


def read_hwpx_table(table: ElementTree.Element) -> Table:
    """표 XML 하나를 읽는다. 셀마다 적힌 행·열 주소(hp:cellAddr)와 병합 수(hp:cellSpan)를 그대로 쓴다."""
    cells = []
    for cell in table.findall(f"{HP}tr/{HP}tc"):
        address = cell.find(f"{HP}cellAddr")
        span = cell.find(f"{HP}cellSpan")
        cells.append(TableCell(
            row=int(address.get("rowAddr")),
            column=int(address.get("colAddr")),
            text=cell_text(cell),
            row_span=int(span.get("rowSpan", 1)) if span is not None else 1,
            column_span=int(span.get("colSpan", 1)) if span is not None else 1,
        ))
    return Table(cells)


def paragraph_text(paragraph: ElementTree.Element) -> str:
    """문단 하나의 글자를 이어 붙인다. 문단 안에 든 표의 글자는 포함하지 않는다."""
    return "".join(character_run_text(text) for text in paragraph.findall(f"{HP}run/{HP}t"))


def character_run_text(text_element: ElementTree.Element) -> str:
    """글자 요소(hp:t) 하나의 텍스트를 돌려준다. 안에 든 탭·줄바꿈·특수 공백은 공백 한 칸으로 바꾼다."""
    parts = [text_element.text or ""]
    for child in text_element:  # hp:tab, hp:lineBreak, hp:nbSpace 등
        parts.append(" ")
        parts.append(child.tail or "")
    return "".join(parts)


def cell_text(cell: ElementTree.Element) -> str:
    """셀 안의 모든 문단을 줄바꿈으로 이어 붙인다. 셀 안에 표가 또 있으면 그 글자도 포함한다."""
    return "\n".join(paragraph_text(paragraph) for paragraph in cell.iter(f"{HP}p"))


# ---------------------------------------------------------------- hwp (바이너리)

# 아래 값들은 모두 한컴이 공개한 "한글 문서 파일 형식 5.0" 문서에 정해진 고정값이다.
# hwp 파일이 이 번호로 저장되어 있으므로, 읽는 쪽도 같은 값을 써야 하고 바꾸면 안 된다.
#
# hwp 본문은 "레코드"라는 작은 조각이 이어진 것이고, 조각마다 종류 번호가 붙어 있다.
# 레코드 종류 번호 (문서의 시작번호 16 + 정해진 차이. 예: 문단 머리 = 16 + 50 = 66)
PARAGRAPH_HEADER = 66        # 문단의 시작
PARAGRAPH_TEXT = 67          # 문단의 글자
CONTROL_HEADER = 71          # 표·머리말 같은 개체의 시작
LIST_HEADER = 72             # 문단 묶음의 시작. 표 안에서는 셀 하나의 시작
TABLE_CONTROL_ID = b" lbt"   # 개체 이름 'tbl '(표). 숫자 저장 방식 때문에 파일에는 글자 순서가 거꾸로 들어 있다

# 셀 머리(LIST_HEADER) 레코드 안에서 열 주소, 행 주소, 열 병합 수, 행 병합 수가 있는 자리 (각 2바이트)
CELL_COLUMN_BYTES = slice(8, 10)
CELL_ROW_BYTES = slice(10, 12)
CELL_COLUMN_SPAN_BYTES = slice(12, 14)
CELL_ROW_SPAN_BYTES = slice(14, 16)

# 파일 맨 앞 정보(FileHeader)의 36번째 바이트에 압축·암호·배포용 여부가 비트로 표시된다.
FILE_HEADER_FLAGS_POSITION = 36
COMPRESSED_FLAG = 0b001
PASSWORD_OR_DISTRIBUTION_FLAGS = 0b110  # 암호 문서, 배포용 문서

# 글자 사이에 섞인 0~31번 코드는 탭·줄바꿈·"여기에 표가 있음" 같은 제어 문자다.
# 아래 코드만 1칸(2바이트)이고, 나머지는 8칸(16바이트)을 차지한다.
ONE_UNIT_CONTROL_CODES = {0, 10, 13, 24, 25, 26, 27, 28, 29, 30, 31}
# 공백 한 칸으로 바꿀 제어 문자: 탭, 줄바꿈, 묶음 빈칸, 고정폭 빈칸
SPACE_CONTROL_CODES = {9, 10, 30, 31}


class HwpRecord(NamedTuple):
    """hwp 본문을 이루는 레코드 하나. hangul.py 안에서만 쓰는 중간 값이다."""
    kind: int     # 레코드 종류 번호
    level: int    # 깊이. 본문 문단은 0, 그 문단의 글자와 개체는 1, 표의 셀은 2 ...
    data: bytes


def read_hwp(file: Path) -> list[Block]:
    """hwp 파일을 구역 순서대로 읽어 Block 목록으로 돌려준다. 암호·배포용 문서는 ValueError."""
    with olefile.OleFileIO(str(file)) as ole:
        flags = ole.openstream("FileHeader").read()[FILE_HEADER_FLAGS_POSITION]
        if flags & PASSWORD_OR_DISTRIBUTION_FLAGS:
            raise ValueError("암호가 걸렸거나 배포용인 hwp는 읽을 수 없음")
        sections = []
        for stream_name in list_body_streams(ole):
            data = ole.openstream(stream_name).read()
            if flags & COMPRESSED_FLAG:
                data = zlib.decompress(data, -15)  # -15: 머리 정보 없이 압축된 데이터
            sections.append(read_hwp_section(parse_records(data)))
    return make_document_blocks(sections)


def list_body_streams(ole: olefile.OleFileIO) -> list[list[str]]:
    """OLE 안의 본문 스트림(BodyText/Section0, Section1 ...)을 번호순으로 돌려준다."""
    streams = [entry for entry in ole.listdir() if entry[0] == "BodyText"]
    return sorted(streams, key=lambda entry: int(entry[1].removeprefix("Section")))


def parse_records(data: bytes) -> list[HwpRecord]:
    """본문 바이트를 레코드 목록으로 나눈다.

    레코드마다 4바이트 머리가 있다: 종류(10비트), 깊이(10비트), 크기(12비트).
    크기가 4095(0xFFF)면 실제 크기가 다음 4바이트에 따로 적혀 있다.
    """
    records = []
    position = 0
    while position < len(data):
        header = int.from_bytes(data[position:position + 4], "little")
        position += 4
        kind = header & 0x3FF
        level = (header >> 10) & 0x3FF
        size = header >> 20
        if size == 0xFFF:
            size = int.from_bytes(data[position:position + 4], "little")
            position += 4
        records.append(HwpRecord(kind, level, data[position:position + size]))
        position += size
    return records


def read_hwp_section(records: list[HwpRecord]) -> list[TextItem]:
    """구역 하나의 레코드를 문단 목록으로 읽는다. 레코드의 깊이로 본문 문단과 표 셀을 가린다.

    - 깊이 0의 문단 머리마다 새 본문 문단을 시작하고, 깊이 1의 글자가 그 문단의 글자다.
    - 깊이 1의 표 개체를 만나면 그 문단에 표를 하나 더하고, 깊이 1 이하의 레코드가 나올 때까지를 표 안으로 본다.
    - 표 안에서는 깊이 2의 셀 머리마다 새 셀을 시작하고, 그 뒤의 글자를 모두 그 셀에 모은다.
    """
    paragraphs: list[TextItem] = []
    inside_table = False

    for record in records:
        if inside_table and record.level <= 1:  # 본문 깊이의 레코드가 나오면 표가 끝난 것이다
            inside_table = False

        if not inside_table:
            if record.kind == PARAGRAPH_HEADER and record.level == 0:
                paragraphs.append(TextItem(text="", tables=[]))
            elif record.kind == PARAGRAPH_TEXT and record.level == 1:
                paragraphs[-1] = paragraphs[-1]._replace(text=decode_paragraph_text(record.data))
            elif record.kind == CONTROL_HEADER and record.level == 1 and record.data[:4] == TABLE_CONTROL_ID:
                paragraphs[-1].tables.append(Table(cells=[]))
                inside_table = True
            continue

        cells = paragraphs[-1].tables[-1].cells
        if record.kind == LIST_HEADER and record.level == 2:
            cells.append(TableCell(
                row=int.from_bytes(record.data[CELL_ROW_BYTES], "little"),
                column=int.from_bytes(record.data[CELL_COLUMN_BYTES], "little"),
                text="",
                row_span=max(1, int.from_bytes(record.data[CELL_ROW_SPAN_BYTES], "little")),
                column_span=max(1, int.from_bytes(record.data[CELL_COLUMN_SPAN_BYTES], "little")),
            ))
        elif record.kind == PARAGRAPH_TEXT and cells:
            text = decode_paragraph_text(record.data)
            cells[-1] = cells[-1]._replace(text=f"{cells[-1].text}\n{text}" if cells[-1].text else text)

    return paragraphs


def decode_paragraph_text(data: bytes) -> str:
    """문단 글자 레코드를 문자열로 바꾼다.

    글자는 UTF-16(2바이트씩)으로 저장된다. 0~31번 코드는 제어 문자라서 글자로 쓰지 않고,
    탭·줄바꿈 같은 공백류만 공백 한 칸으로 바꾼다. 표·그림 위치 표시 같은 나머지 제어 문자는 버린다.
    """
    text_bytes = bytearray()
    position = 0
    while position < len(data):
        code = int.from_bytes(data[position:position + 2], "little")
        if code >= 32:
            text_bytes += data[position:position + 2]
            position += 2
            continue
        if code in SPACE_CONTROL_CODES:
            text_bytes += " ".encode("utf-16-le")
        position += 2 if code in ONE_UNIT_CONTROL_CODES else 16
    return text_bytes.decode("utf-16-le", errors="replace")
