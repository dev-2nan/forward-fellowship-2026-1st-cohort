"""데이터 모양(스키마) 정의.

다른 파일들이 주고받는 기록의 칸만 정한다. 동작 코드는 두지 않는다.
pydantic 모델이라 저장된 JSON을 다시 읽을 때 값이 검증된다.
"""
from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class Status(StrEnum):
    """파일 하나의 처리 결과."""
    PROCESSED = "처리됨"
    EXCLUDED = "제외"             # 대외비 등 규칙에 걸려 저장하지 않음
    NO_ROLE = "역할 없음"         # 다섯 입력 폴더(config의 input_folders) 밖이라 읽지 않음
    UNSUPPORTED = "미지원"
    DUPLICATE = "중복"
    ERROR = "오류"


class Record(BaseModel):
    """모든 기록의 공통 부모. 정의에 없는 칸이 들어오면 오류를 낸다."""
    model_config = ConfigDict(extra="forbid")


class Location(Record):
    """블록이 원본 파일의 어디에 있었는지. 형식마다 해당하는 칸만 채운다."""
    line: int | None = None        # 줄 번호 (1부터). TXT는 파일 안, PDF는 쪽 안의 줄
    page: int | None = None        # PDF 쪽 번호 (1부터)
    section: int | None = None     # HWP/HWPX 구역 번호 (0부터)
    paragraph: int | None = None   # 문단 번호 (0부터). DOCX·HWP·HWPX
    table: int | None = None       # 표 번호 (0부터)
    row: int | None = None         # 표·XLSX 시트의 행 번호 (0부터. XLSX 2행 → 1)
    column: int | None = None      # 표·XLSX 시트의 열 번호 (0부터. XLSX D열 → 3)
    sheet: str | None = None       # XLSX 시트 이름
    cell: str | None = None        # XLSX 셀 주소 (예: D2)


class PersonalInfo(Record):
    """블록 글자 안의 개인정보 하나가 있는 자리. 가리지 않고 위치만 표시한다(가리기는 밖으로 나갈 때)."""
    kind: str                      # 종류 (예: 전화번호, 주소, 이메일)
    start: int                     # 블록 글자 안의 시작 위치 (0부터)
    end: int                       # 끝 위치 (이 위치의 글자는 포함하지 않음)


class Block(Record):
    """추출의 최소 단위: 문단 하나, 줄 하나, 또는 표 셀 하나."""
    kind: str                      # "paragraph"(문단: docx·hwp·hwpx), "line"(줄: txt·pdf), "cell"(표 셀)
    text: str                      # 정리한 텍스트 (숫자·날짜 표기는 원문 그대로)
    location: Location
    personal_info: list[PersonalInfo] = []   # 이 블록 안의 개인정보 자리
    # 표 셀만: 병합된 셀이 차지하는 행·열 수. 병합된 셀은 왼쪽 위 칸(location의 행·열)에 한 번만 있다.
    row_span: int = 1
    column_span: int = 1


class FileRecord(Record):
    """입력 파일 하나에 대한 정보."""
    file_id: str                   # 파일 내용의 SHA-256 해시
    original_name: str             # 자료 폴더 기준 상대 경로 (한글, NFC)
    original_path: str             # 원본 파일의 절대 경로
    stored_path: str | None = None  # store 폴더 안의 사본 경로 (영문). 처리됨일 때만 있다
    file_format: str               # 확장자로 정한 형식 (txt, hwp, hwpx, pdf, docx, xlsx, unknown)
    source_role: str = ""          # 입력 역할 키 (sample_notices, company_records, past_proposals, past_results, target_notices)
    document_type: str             # 문서 유형 (예: 실적증명서, 이력서). 역할과 본문으로 정한다
    classification_note: str = ""  # 문서 유형을 정하며 사람이 확인할 점 (예: 증명 문서 모양이 아님)
    size_bytes: int


class ManifestEntry(Record):
    """처리 결과를 기록하는 manifest.jsonl의 한 줄"""
    file: FileRecord
    status: Status
    reason: str = ""               # 제외·미지원·중복·오류일 때 사유
    block_count: int = 0
    personal_info_count: int = 0   # 개인정보가 표시된 자리의 수
    duplicate_of: str | None = None  # 중복일 때 먼저 처리된 파일의 원본 이름


class Document(Record):
    """파일 하나의 추출 결과 (store/docs/<file_id>.json)."""
    file: FileRecord
    blocks: list[Block] = []
