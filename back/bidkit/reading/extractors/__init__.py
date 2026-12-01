"""형식별 추출기 연결표.

새 형식을 지원하려면 추출 함수를 만들고 EXTRACTORS에 한 줄 추가한다.
연결표에 없는 형식은 "미지원"으로 기록된다.
"""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from ...schemas import Block
from . import hangul, office, pdf

# 형식 이름 → 추출 함수(파일 경로를 받아 Block 목록을 돌려줌)
EXTRACTORS: dict[str, Callable[[Path], list[Block]]] = {
    "txt": office.read_txt,
    "docx": office.read_docx,
    "xlsx": office.read_xlsx,
    "hwpx": hangul.read_hwpx,
    "hwp": hangul.read_hwp,
    "pdf": pdf.read_pdf,
}
