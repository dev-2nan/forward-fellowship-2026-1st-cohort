"""데이터 모양(스키마): 파일로 저장하거나 밖(LLM, 프론트)과 주고받는 기록의 칸을 한곳에 둔다.

- 파일 읽기 결과 (파일 기록, 블록, 문서, manifest 항목)
- 회사 정보 카드 (근거가 붙은 값, 카드 공통 칸(Card), 실적·인증·수상·필수 정보·커리큘럼·인적 정보·진입 요구 조건 카드, 결과 피드백)
- LLM 답의 모양 (항목 목록 감싸개 Items 하나, 연혁, B2 요구 종류, A2 지난 제안서 정리, C 진입 판정)
- 진입 판정 보고서, 분석 기록과 사람의 검토, 환경세팅 정보
- 진행 알림 (단계 이름, 이벤트, 알림을 보내는 쪽의 약속 Reporter)

안에서만 잠깐 쓰는 작업용 모양(카드 후보, 표 보기, 공고 구조 노드 등)은 그것을 쓰는 파일에 둔다.
동작 코드는 두지 않는다 (금액의 VAT 포함 계산, JSON 파일 읽기·쓰기 도움 함수만 예외).
pydantic 모델이라 저장된 JSON을 다시 읽을 때 값이 검증된다. 설정 파일의 모양(config.toml, 작업 폴더 설정)은 config.py에 있다.
"""
from __future__ import annotations

import datetime
import os
import threading
from collections.abc import Callable
from enum import StrEnum
from pathlib import Path
from typing import ClassVar, Generic, Literal, Protocol, TypeVar

from pydantic import BaseModel, ConfigDict, computed_field, model_validator

ModelType = TypeVar("ModelType", bound=BaseModel)
SCHEMA_VERSION = 6  # 저장하는 카드·보고서의 모양이 바뀌면 올린다 (환경세팅이 오래됐는지 볼 때 함께 본다)


def timestamp(precision: str = "seconds") -> str:
    """지금 시각 (ISO 글자). 기록·보고서·진행 알림의 시각에 쓴다."""
    return datetime.datetime.now().isoformat(timespec=precision)


def read_model(path: Path | str, model: type[ModelType]) -> ModelType | None:
    """JSON 파일 하나를 모델로 읽는다. 없으면 None."""
    path = Path(path)
    if not path.exists():
        return None
    return model.model_validate_json(path.read_text(encoding="utf-8"))


def unique_path(path: Path) -> Path:
    """없는 파일 이름: 이미 있으면 "이름 (2).확장자", "이름 (3).확장자" … (다른 폴더의 같은 이름 파일, 같은 시각의 저장)."""
    candidate, number = path, 2
    while candidate.exists():
        candidate = path.with_name(f"{path.stem} ({number}){path.suffix}")
        number += 1
    return candidate


def write_model(path: Path | str, value: BaseModel, exclude_defaults: bool = False) -> None:
    """모델을 JSON 파일로 쓴다. 임시 파일에 쓴 뒤 이름을 바꾼다
    (공유 폴더에서 여러 사람·여러 묶음이 동시에 써도 반쯤 쓴 파일이 남지 않게)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    temporary.write_text(value.model_dump_json(indent=1, exclude_defaults=exclude_defaults), encoding="utf-8")
    os.replace(temporary, path)


# ================================================================ 파일 읽기 결과

class Status(StrEnum):
    """파일 하나의 처리 결과."""
    PROCESSED = "처리됨"
    EXCLUDED = "제외"             # 대외비 등 규칙에 걸려 저장하지 않음
    NO_ROLE = "역할 없음"         # 다섯 입력 폴더(config의 input_folders) 밖이라 읽지 않음
    RUN_INPUT = "실행 입력"       # 검토할 공고 폴더: 환경세팅에서는 읽지 않고 실행 때 묶음마다 읽음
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

    @model_validator(mode="before")
    @classmethod
    def drop_text(cls, data):
        """저장된 파일의 text는 읽지 않는다 (위 칸들로 늘 다시 만든다)."""
        if isinstance(data, dict) and "text" in data:
            data = {key: value for key, value in data.items() if key != "text"}
        return data

    @computed_field
    @property
    def text(self) -> str:
        """사람이 읽는 위치 (화면·보고서에 그대로 씀). 예: "3쪽 12줄", "시트 공공 F4", "구역 1 문단 21", "표 2 3행 1열".
        번호는 사람이 세는 대로 1부터 (줄·쪽은 원래 1부터, 구역·문단·표·행·열은 0부터 저장)."""
        parts = []
        if self.sheet is not None:
            parts.append(f"시트 {self.sheet} {self.cell or ''}".strip())
        if self.page is not None:
            parts.append(f"{self.page}쪽")
        if self.section is not None:
            parts.append(f"구역 {self.section + 1}")
        if self.paragraph is not None:
            parts.append(f"문단 {self.paragraph + 1}")
        if self.table is not None:
            cell = f" {self.row + 1}행 {self.column + 1}열" if self.row is not None and self.column is not None else ""
            parts.append(f"표 {self.table + 1}{cell}")
        if self.line is not None:
            parts.append(f"{self.line}줄")
        return " ".join(parts)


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
    file_id: str                   # 파일 내용의 SHA-256 해시 (읽지 않는 파일(역할 없음·실행 입력)은 빈칸)
    original_name: str             # 자료 폴더 기준 상대 경로 (한글, NFC)
    original_path: str             # 원본 파일의 절대 경로
    file_format: str               # 확장자로 정한 형식 (txt, hwp, hwpx, pdf, docx, xlsx, unknown)
    source_role: str = ""          # 입력 역할 키 (sample_notices, company_records, past_proposals, past_results, target_notices)
    document_type: str             # 문서 유형 (예: 실적증명서, 이력서). 역할과 본문으로 정한다
    classification_note: str = ""  # 문서 유형을 정하며 사람이 확인할 점 (예: 증명 문서 모양이 아님)
    size_bytes: int
    modified_ns: int = 0           # 원본 파일의 수정 시각 (바뀌지 않은 파일은 다시 읽지 않으려고)


class ManifestEntry(Record):
    """처리 결과를 기록하는 manifest.jsonl의 한 줄"""
    file: FileRecord
    status: Status
    reason: str = ""               # 제외·미지원·중복·오류일 때 사유
    block_count: int = 0
    personal_info_count: int = 0   # 개인정보가 표시된 자리의 수
    duplicate_of: str | None = None  # 중복일 때 먼저 처리된 파일의 원본 이름
    read_key: str = ""                 # 처리할 때의 추출기 판·규칙 (같으면 다시 처리하지 않고 이 결과를 쓴다)
    extract_reused: bool = False   # 추출을 다시 하지 않고 저장된 추출 결과(파일 해시)를 썼는지


class Document(Record):
    """파일 하나의 추출 결과 (store/docs/<file_id>.json)."""
    file: FileRecord
    blocks: list[Block] = []


# ================================================================ 회사 정보 카드

ValueType = TypeVar("ValueType")


class Evidence(Record):
    """값의 근거 하나: 파일 읽기 결과의 블록 하나."""
    file_id: str                   # 원본 파일의 해시 (store/docs/<file_id>.json)
    original_name: str             # 사람이 알아보는 원본 이름
    document_type: str = ""        # 문서 유형 (예: 실적증명서, 실적 정리, 지난 제안서). 값이 어느 종류의 문서에서 왔는지 보여 줄 때 쓴다
    location: Location             # 블록 위치 (셀, 쪽, 문단 등)
    quote: str                     # 그 블록의 글자 그대로
    personal_info: list[PersonalInfo] = []   # quote 안의 개인정보 자리 (밖으로 보낼 때 가리기 위해 블록에서 복사)


class SourcedValue(Record, Generic[ValueType]):
    """근거가 붙은 값.

    - 값과 근거가 모두 없으면: 빈칸 (원본에 없음)
    - 근거는 있는데 값이 없으면: 원문은 있으나 해석하지 못함. problem에 이유를 적는다
    """
    value: ValueType | None = None
    evidence: list[Evidence] = []
    problem: str = ""


class Period(Record):
    """기간. 원본이 월이나 연까지만 적었으면 그 단위의 첫날과 마지막 날로 채우고 정밀도를 남긴다."""
    start: datetime.date
    end: datetime.date
    precision: Literal["day", "month", "year"]   # 원본 표기의 단위 (예: "2025-11"이면 month)


class VatStatus(StrEnum):
    """원본 금액 표기가 부가가치세를 포함하는지."""
    INCLUDED = "포함"
    EXCLUDED = "별도"
    EXEMPT = "면세"
    UNKNOWN = "모름"               # 원본에 표기가 없음


class Amount(Record):
    """금액. 원본 표기를 원 단위로 바꾼 값과 VAT 구분을 그대로 둔다."""
    won: int                       # 원 단위 (천원 단위 표기는 1000을 곱함)
    vat: VatStatus

    def vat_included_won(self) -> int | None:
        """VAT 포함 금액. 원본이 "별도"면 10%를 더한 계산값이고, 표기가 없으면 None(환산하지 않음)."""
        if self.vat is VatStatus.EXCLUDED:
            return (self.won * 11 + 5) // 10   # 10% 가산, 원 단위 반올림
        if self.vat is VatStatus.UNKNOWN:
            return None
        return self.won


class Grade(StrEnum):
    """실적·인증·수상 카드의 근거 등급 (카테고리 ①~④). 출처 가운데 가장 강한 문서 유형으로 정한다."""
    ORIGINAL = "원본 증빙"          # ① 원본 증빙 문서가 있음 → 평가 반영 예상
    SUMMARY = "엑셀 정리"           # ② 원본 없이 실적 정리 엑셀에 있음
    PROPOSAL = "지난 제안서"        # ③ 원본·엑셀에 없고 지난 제안서에만 있음
    OTHER = "기타 문서"             # ④ 그 밖의 문서(소개서 등)나 사람 입력에만 있음


class DifferenceKind(StrEnum):
    """채택한 값과 다른 출처 값의 차이 종류."""
    MISMATCH = "불일치"            # 값이 실제로 다름 (예: 기간이 1년 어긋남)
    VAT_BASIS = "VAT 기준 차이"    # 한쪽이 다른 쪽의 VAT 포함 금액 (예: 2,400만 별도 ↔ 2,640만)
    WORDING = "표기 차이"          # 글자 항목의 표기만 다름 (예: 사업명 끝의 "위탁")


FIELD_NAMES = {   # 차이 항목의 화면 이름 (카드 종류마다 다르면 그 카드의 FIELD_NAMES가 덮음)
    "client": "발주처", "title": "사업명", "period": "기간", "amount": "금액", "participants": "인원",
    "content": "내용", "note": "비고", "name": "이름", "holder": "보유 기업", "scope": "인증 범위", "rank": "수상 등급",
    "first_certified": "최초 인증일", "issued": "발급일", "validity": "유효기간", "issuer": "발급 기관", "when": "시기",
    "value": "값", "as_of": "기준일", "affiliation": "소속", "position": "직위", "specialty": "전문 분야",
    "career": "경력", "education": "학력", "lecture_career": "강의 경력", "employment": "근무 유형",
}


class Difference(Record):
    """채택하지 않은 출처 값 하나와, 채택한 값과의 차이."""
    field: str                     # 항목 키 (예: period). 화면에는 field_name을 쓴다
    field_name: str = ""           # 화면에 쓸 항목 이름 (예: 기간, 소속). 카드가 채운다
    kind: DifferenceKind
    other_value: str               # 사람이 읽는 형태의 다른 값 (예: "2023-11 ~ 2024-08")
    evidence: list[Evidence]


class CardSource(Record):
    """카드에 합쳐진 후보 하나의 출처."""
    file_id: str
    original_name: str
    document_type: str
    location: Location | None = None   # 후보의 대표 위치 (엑셀 행이면 사업명 셀)
    as_of: Period | None = None        # 이 출처의 기준일 (회사 수치·인력처럼 최신값을 고를 때)
    extracted_by: str = "코드"         # 이 출처의 값을 읽은 방법: "코드" 또는 "LLM:<모델>"


class Card(Record):
    """카드 공통 칸: 카드 ID, 합쳐진 후보들의 출처, 사람이 확인해야 할 점."""
    card_id: str
    sources: list[CardSource]
    problems: list[str] = []       # 사람이 확인해야 할 점 (예: 어느 실적인지 하나로 정할 수 없음)


class ComparedCard(Card):
    """여러 출처의 값 가운데 하나를 채택하는 카드: 채택하지 않은 다른 값은 차이로 남긴다."""
    FIELD_NAMES: ClassVar[dict[str, str]] = {}   # 이 카드 종류에서 이름이 다른 항목 (나머지는 schemas.FIELD_NAMES)
    differences: list[Difference] = []

    @model_validator(mode="after")
    def name_differences(self) -> ComparedCard:
        """차이마다 화면 이름을 채운다 (저장된 예전 카드를 읽을 때도)."""
        for difference in self.differences:
            if not difference.field_name:
                difference.field_name = self.screen_name(difference.field)
        return self

    def screen_name(self, field: str) -> str:
        """항목 키의 화면 이름."""
        return self.FIELD_NAMES.get(field) or FIELD_NAMES.get(field, field)


class PerformanceValues(Record):
    """실적 하나의 값 칸 (실적 카드와 실적 후보가 같이 쓴다)."""
    client: SourcedValue[str] = SourcedValue()        # 고객·발주처
    title: SourcedValue[str] = SourcedValue()         # 사업명
    period: SourcedValue[Period] = SourcedValue()
    amount: SourcedValue[Amount] = SourcedValue()
    participants: SourcedValue[int] = SourcedValue()  # 인원
    content: SourcedValue[str] = SourcedValue()       # 교육 내용
    note: SourcedValue[str] = SourcedValue()          # 비고


class PerformanceCard(PerformanceValues, ComparedCard):
    """같은 실적의 후보들을 합친 실적 카드 하나 (자동으로 만든 것).

    항목마다 원본 우선으로 값을 하나 채택하고, 채택하지 않은 다른 값은 differences에 남긴다.
    """
    grade: Grade


class Validity(Record):
    """유효기간. 끝 날짜만 적힌 경우("2026년 5월 14일까지")는 시작이 없다."""
    start: datetime.date | None = None
    end: datetime.date


class CertificationCard(ComparedCard):
    """인증·수상 원문 하나로 만든 카드 (인증서, 인정서, 확인서, 상장).

    유효한지는 공고 기준일에 따라 달라지므로 저장하지 않고 판정할 때 계산한다.
    """
    FIELD_NAMES: ClassVar[dict[str, str]] = {"title": "문서 제목", "name": "인증·수상 이름"}
    grade: Grade
    kind: str                      # 인증 / 인정 / 확인 / 수상 / 미분류 (config.toml의 certification.kinds)
    title: SourcedValue[str] = SourcedValue()            # 문서 제목, 띄어쓰기를 뺀 것 (예: 벤처기업확인서)
    name: SourcedValue[str] = SourcedValue()             # 인증 규격·연구소명 등 (예: ISO 9001:2015)
    holder: SourcedValue[str] = SourcedValue()           # 보유 기업
    scope: SourcedValue[str] = SourcedValue()            # 인증 범위
    rank: SourcedValue[str] = SourcedValue()             # 수상 등급 (예: 최우수상(2위))
    first_certified: SourcedValue[datetime.date] = SourcedValue()
    issued: SourcedValue[datetime.date] = SourcedValue()  # 발급·인정·수여일
    validity: SourcedValue[Validity] = SourcedValue()
    issuer: SourcedValue[str] = SourcedValue()           # 발급 기관
    when: SourcedValue[Period] = SourcedValue()          # 연혁에 적힌 시기 (원문이 없는 미증명 카드에서 씀)


class ItemOpinion(Record):
    """평가의견 표의 한 행: 평가 항목과 그 의견 (원문 그대로)."""
    item: str                      # 평가 항목 (예: 수행 실적, 차별성)
    opinion: SourcedValue[str]     # 의견. 근거에 의견 칸과 항목 칸이 함께 들어간다


class BidResult(Card):
    """과거 입찰 결과 하나: 결과 통보와, 같은 사업의 평가의견을 이은 것.

    진입 판단의 기준이 아니라 사람이 읽는 참고 정보다. 카드와 섞지 않고 판정 계산에도 쓰지 않는다.
    """
    project_key: str               # 두 문서를 잇는 사업 이름 (파일명의 마지막 "_" 뒤, 예: 이러닝플랫폼구축)
    notice_date: SourcedValue[datetime.date] = SourcedValue()   # 결과 통보 날짜
    subject: SourcedValue[str] = SourcedValue()                 # 결과 통보 제목
    outcome: SourcedValue[str] = SourcedValue()                 # 선정 / 탈락 (근거는 그 표현이 있는 본문 줄)
    evaluation_result: SourcedValue[str] = SourcedValue()       # 평가의견의 "평가 결과" 원문 (예: 71.5점 / 100점)
    opinions: list[ItemOpinion] = []


class FigureCard(ComparedCard):
    """회사 수치 하나 (직원 수, 누적 수강생, 설립일 등). 같은 항목의 출처들 가운데 기준일이 가장 최근인 값을 채택한다(Q14).

    수치에는 증명 문서가 없으므로 등급 대신 값마다 기준일과 출처를 보여 준다.
    """
    item: str                      # 항목 이름 (config.toml의 company_figures.items 이름, 없으면 표에 적힌 이름)
    value: SourcedValue[str] = SourcedValue()      # 적힌 그대로 (예: 42명, 31억 원(2025년))
    as_of: SourcedValue[Period] = SourcedValue()   # 기준일 (값 옆에 적힌 날짜, 없으면 문서 기준일)

    def screen_name(self, field: str) -> str:
        """값의 차이는 항목 이름으로 (예: 직원 수)."""
        return self.item if field == "value" else super().screen_name(field)


class CurriculumSession(Record):
    """커리큘럼의 한 회차."""
    number: str                    # 회차 (적힌 그대로)
    topic: SourcedValue[str] = SourcedValue()
    content: SourcedValue[str] = SourcedValue()
    hours: SourcedValue[float] = SourcedValue()


class CurriculumCard(Card):
    """커리큘럼 한 판 (문서 하나). 개정일이 가장 최근인 판을 최신판으로 표시한다(Q07)."""
    title: SourcedValue[str] = SourcedValue()
    revised: SourcedValue[Period] = SourcedValue()   # 개정일 (문서 기준일)
    sessions: list[CurriculumSession] = []
    total_hours: float | None = None   # 회차 시간의 합. 읽지 못한 시간이 있으면 None
    is_latest: bool = False


class StaffCard(ComparedCard):
    """인력 한 사람. 이력서와 제안서 인력 표의 값을 사람별·항목별로 합치고, 기준일이 가장 최근인 값을 채택한다(Q14, Q22).

    휴대전화·주소 같은 개인정보 칸은 읽지 않는다. 연령도 서식이 요구할 때만 쓰므로 읽지 않는다(Q17).
    """
    name: str
    affiliation: SourcedValue[str] = SourcedValue()      # 소속
    position: SourcedValue[str] = SourcedValue()         # 직위·직책
    specialty: SourcedValue[str] = SourcedValue()        # 전문 분야
    career: SourcedValue[str] = SourcedValue()           # 경력
    education: SourcedValue[str] = SourcedValue()        # 학력·학위
    lecture_career: SourcedValue[str] = SourcedValue()   # 강의 경력
    employment: SourcedValue[str] = SourcedValue()       # 근무 유형 (정규·외부, 상근·비상근)


class Condition(Record):
    """글자에서 뽑은 숫자 조건 하나 (공고 구조 파서가 뽑음). 예: 30시간 이상, 47,200,000원, 2026-11-02 까지."""
    kind: Literal["수치", "금액", "기간", "날짜", "등급"]
    value: float | None = None     # 수치·금액(원)·기간의 숫자
    unit: str = ""                 # 시간, 명, 개월, %, 원 ...
    comparator: str = ""           # 이상, 이하, 이내, 미만, 초과, 까지, 최근
    grade: str = ""                # 등급 조건의 등급 (예: e-3-)
    date: str = ""                 # 날짜 조건의 날짜 (ISO)
    quote: str                     # 조건을 뽑은 글자 부분


class RequirementCard(Card):
    """⑥ 진입 요구 조건 하나: 공고·제안서의 항목 하나 (공고 구조 파서의 항목 나무에서 만든다).

    - 요구: 샘플 공고(공고문, 제안요청서)의 항목. "이런 공고에 보통 이런 조건이 붙는다"는 진입 사례
    - 대응 사례: 지난 제안서의 요구 → 대응 표의 행. "이 요구에 이렇게 대응했다"
    - 요구 언급: 지난 제안서에서 요구 말(과업지시서 등)이 있는 문장. 요구와 대응을 코드로 나누지 않고 문장 그대로 둔다
    """
    kind: Literal["요구", "대응 사례", "요구 언급"]
    group: str = ""                # 공고 묶음 이름 (요구만. 예: "01_예시공고", "06_성능테스트/1")
    classified_by: str = "코드"    # 요구 종류를 정한 방법: "코드" 또는 "LLM:<모델>" (글자는 늘 코드가 원문에서 읽음)
    category: SourcedValue[str] = SourcedValue()   # 요구 종류 (config의 requirements.categories). 못 정하면 판단 불가
    subjects: list[str] = []       # 무엇에 대한 요구인지 (실적, 인력, 신용, 금액, 기간 등. 여러 개)
    path: list[str] = []           # 위 단계 항목들 (예: ["1 입찰에 부치는 사항", "2. 입찰참가자격"])
    requirement: SourcedValue[str] = SourcedValue()   # 요구 글자 (원문 그대로. LLM에 보낼 때만 가린다)
    response: SourcedValue[str] = SourcedValue()      # 대응 글자 (대응 사례만)
    conditions: list[Condition] = []                  # 요구 글자의 숫자 조건


# ================================================================ LLM 답의 모양 (값마다 블록 번호와 원문 인용)

class QuotedValue(Record):
    """LLM이 돌려주는 값 하나: 값, 그 값이 있는 블록 번호, 그 블록의 원문 인용."""
    value: str
    block: int
    quote: str
ItemType = TypeVar("ItemType")
CertificationKind = Literal["인증", "인정", "확인", "수상", "등록"]


class Items(Record, Generic[ItemType]):
    """LLM 답의 바깥 모양: 항목 목록 (구조화된 답은 객체여야 하므로 목록을 감싼다)."""
    items: list[ItemType] = []


class HistoryItem(Record):
    """LLM이 연혁에서 고른 인증·수상 기록 하나 (LLM 답의 모양)."""
    kind: CertificationKind
    name: QuotedValue                         # 기록 내용 (원문 그대로)
    when: QuotedValue                         # 시기 칸 (원문 그대로)
    rank: QuotedValue | None = None           # 수상 등급이 적혀 있을 때만
    original_card_id: str | None = None       # 같은 대상을 가리키는 원문 카드 ID, 없으면 None



HistoryExtraction = Items[HistoryItem]          # 연혁 문서 하나에 대한 LLM 답


class RequirementLabel(Record):
    """LLM이 요구 항목 하나에 붙인 종류 (LLM 답의 모양)."""
    number: int
    category: str
    subjects: list[str] = []


RequirementLabels = Items[RequirementLabel]

class ProposalItem(Record):
    """LLM이 고른 항목 하나 (LLM 답의 모양). 카테고리에 맞는 칸만 채운다."""
    category: Literal["실적", "인증·수상", "인적 정보", "대응 사례"]
    client: QuotedValue | None = None
    title: QuotedValue | None = None
    period: QuotedValue | None = None
    amount: QuotedValue | None = None
    content: QuotedValue | None = None
    certification_kind: CertificationKind | None = None
    name: QuotedValue | None = None
    when: QuotedValue | None = None
    rank: QuotedValue | None = None
    person: QuotedValue | None = None
    affiliation: QuotedValue | None = None
    position: QuotedValue | None = None
    specialty: QuotedValue | None = None
    career: QuotedValue | None = None
    topic: QuotedValue | None = None
    response: QuotedValue | None = None


ProposalExtraction = Items[ProposalItem]

# ================================================================ 진입 판정 보고서

CODE = "코드"


class RequirementStatus(StrEnum):
    """요구 하나의 상태."""
    MET_PROVEN = "충족·증명"         # 원본 증빙(①), 필수 정보(⑤), 인적 정보(⑦) 카드로 충족
    MET_UNPROVEN = "충족·미증명"     # 엑셀(②), 지난 제안서(③), 기타 문서(④), 대응 사례(⑥)로만 충족
    NOT_MET = "미충족"               # 회사 자료에 그 정보가 있는데 기준에 못 미침
    NEEDS_CHECK = "확인 필요"        # 회사가 갖춰야 할 자격·서류인데 회사 자료로 판단할 수 없음 (또는 LLM 미실행)
    PREPARE = "제출 준비"            # 회사 자료로 판단할 것이 아니라 제출 때 할 일 (서약서, 서식 작성, 등록, 기한 안 제출 등)
    NOT_APPLICABLE = "해당 없음"     # 회사가 할 일이 아님 (안내, 총괄 조항, 해당할 때만 적용되는 의무)


class Verdict(StrEnum):
    """진입 판정."""
    RECOMMENDED = "권장"
    CONDITIONAL = "조건부 권장"
    NOT_RECOMMENDED = "비권장"


class UsefulCard(Record):
    """이 공고에 쓰이거나 쓸 만한 회사 카드 하나 (활용 정보). 카드 내용 전체를 함께 담아, 환경세팅이 바뀌어도
    기록만으로 다시 볼 수 있게 한다."""
    card_id: str
    collection: str                # 카드 묶음 (실적, 인증·수상, 필수 정보 …)
    category: str                  # 활용 정보 분류 (검증된 문서 / 비검증 문서 / 지난 제안서 결과 피드백 / 기본 필수 문서 / 추천 인력 / 기타 정보)
    origin: str                    # 원래 8가지 분류 표시 (예: "① 원본 증빙", "③ 지난 제안서", "⑦ 인적 정보")
    label: str                     # 화면의 카드 제목줄: 카드 내용만 (분류·등급·출처는 category, origin, card.sources에 따로 있음)
    reasons: list[str] = []        # 이 카드를 고른 이유 (예: "R3 근거", "E2 정성 평가 근거", "공고와 비슷한 실적", "AI 추천: …")
    card: dict = {}                # 카드 내용 전체 (값, 근거, 출처)


class ReasonItem(Record):
    """판정 이유 하나: 걸린 규칙, 무엇에 대한 것인지, 공고 쪽과 회사 쪽 근거 출처, 설명."""
    rule: str                      # 예: 자격 요구 미충족, 사업 영역 부적합, 증빙 필요, 확인 필요, 유사 실적 없음
    subject: str = ""              # 예: R18, 사업 영역, 유사 실적
    notice_sources: list[Evidence] = []     # 공고 원문 블록 (파일, 위치, 원문)
    company_cards: list[str] = []           # 회사 카드 ID
    company_sources: list[CardSource] = []  # 회사 쪽 근거 자료 (카드의 출처 파일과 위치)
    explanation: str = ""
    decided_by: str = ""           # "코드" 또는 "LLM:<모델>"


class RequirementResult(Record):
    """요구 하나의 판정."""
    card_id: str                   # 요구 카드 ID
    number: str                    # 보고서 안 번호 (R1, R2 …)
    kind: str                      # 자격 / 평가 / 기타
    category: str
    text: str
    status: RequirementStatus
    decided_by: str = CODE         # "코드" 또는 "LLM:<모델>"
    card_ids: list[str] = []       # 근거 회사 카드
    reason: str = ""
    notice_sources: list[Evidence] = []   # 공고 원문 위치 (요구 카드의 원문 블록: 파일, 위치, 원문)


class EvaluationItem(Record):
    """평가 항목 하나 (평가 기준 요구 하나): 종류와 이은 근거."""
    card_id: str                   # 요구 카드 ID
    number: str                    # 보고서 안 번호 (E1, E2 …)
    text: str
    type: EvaluationType
    original_type: str = ""        # 기타로 보낸 항목의 원래 종류 (근거를 잇지 못한 정량·정성)
    type_decided_by: str = CODE
    other_reason: str = ""         # 기타로 보낸 이유
    links: list[str] = []          # 이은 근거 카드 묶음
    card_ids: list[str] = []       # 이은 근거 카드 (LLM이 고르고 코드가 확인)
    reason: str = ""
    max_points: float | None = None        # 정량: 배점 (LLM이 읽음)
    expected_points: float | None = None   # 정량: 예상 점수 (LLM 추정, 배점 안인지 코드가 확인)
    strengths: list[str] = []      # 정성: 강점
    gaps: list[str] = []           # 정성: 부족한 점
    questions: list[str] = []      # 정성: 사람이 확인할 질문
    past_opinions: list[str] = []  # 정성: 같은 이름의 지난 평가의견 (⑧, 참고)
    feedback_ids: list[str] = []   # 그 평가의견이 든 결과 피드백 카드 ID
    repeated_in: list[str] = []    # 같은 평가 항목이 공고의 다른 곳(본문 표, 별표, 요약표)에 또 나온 글자들
    notice_sources: list[Evidence] = []   # 공고 원문 위치 (요구 카드의 원문 블록: 파일, 위치, 원문)


class EvaluationType(StrEnum):
    """평가 항목 종류."""
    PRICE = "가격"
    QUANTITATIVE = "정량"
    QUALITATIVE = "정성"
    OTHER = "기타"                 # 종류를 못 정했거나 근거 카드와 잇지 못한 정량·정성
    NOTICE = "안내"                # 점수 항목이 아닌 줄 (평가 절차·산식·주석·소계)


class TopicFit(StrEnum):
    """공고 주제가 회사의 사업 영역(config judgment.business_domains)에 맞는지."""
    FIT = "적합"
    PARTIAL = "일부 적합"
    UNFIT = "부적합"
    UNKNOWN = "확인 필요"          # LLM 판정 전이고 키워드도 맞지 않음


class TopicJudgment(Record):
    """공고 주제가 회사 사업 영역(config judgment.business_domains)에 맞는지."""
    fit: TopicFit = TopicFit.UNKNOWN
    domains: list[str] = []        # 맞는 사업 영역
    reason: str = ""
    decided_by: str = ""           # "코드" 또는 "LLM:<모델>"


class StageTiming(Record):
    """흐름의 단계 하나에 걸린 시간 (진행 알림의 시각으로 잰다)."""
    stage: str                     # 단계 키 (진행 알림과 같음)
    stage_name: str
    started_at: str                # 앞 단계가 끝난 때 (첫 단계는 흐름이 시작한 때)
    finished_at: str               # 이 단계의 마지막 진행 알림
    seconds: int
    reused: bool = False           # 저장된 결과를 썼는지 (진행 알림 상태가 "저장된 결과 사용"인 것이 있었음)


class Timing(Record):
    """흐름 하나(환경세팅, 분석 기록 하나)에 걸린 시간."""
    started_at: str
    finished_at: str
    seconds: int
    stages: list[StageTiming] = []


class LLMUsage(Record):
    """LLM을 어떻게 썼는지 (환경세팅, 분석 기록 하나)."""
    pending: list[str] = []        # LLM 미실행으로 남은 작업
    refused: list[str] = []        # 거절된 요청
    calls: list[str] = []          # 요청마다 "작업 대상: 상태" (저장된 결과 사용 / 완료 / LLM 미실행 / 거절)


class JudgmentReport(Record):
    """공고 묶음 하나의 판정 보고서."""
    group_id: str
    group_name: str
    notice_date: str | None = None
    verdict: Verdict
    verdict_reasons: list[ReasonItem]   # 어느 규칙으로 정해졌는지 (항목마다 근거 출처)
    conditions: list[ReasonItem] = []   # 조건부 권장일 때 할 일 (항목마다 근거 출처)
    topic: TopicJudgment = TopicJudgment()   # 공고 주제와 회사 사업 영역
    requirements: list[RequirementResult]    # 자격 요구와 기타 요구 (평가 요구는 evaluations)
    evaluations: list[EvaluationItem] = []
    quantitative_expected: float | None = None   # 정량 항목 예상 점수 합 (점수를 낸 항목만)
    quantitative_max: float | None = None        # 그 항목들의 배점 합
    similar_performance: list[UsefulCard] = []
    useful: dict[str, list[UsefulCard]] = {}   # 활용 정보 6개 분류 (판정과 상관없이, 이 공고에 필요한 것만 선별)
    feedback_all: list[UsefulCard] = []        # 결과 피드백 전체 (선별과 따로, 함께 참고하도록)
    judgment_memo: str = ""                    # LLM 판정에 붙인 팀 판단 기준 메모 (없으면 빈칸)
    llm: LLMUsage = LLMUsage()
    problems: list[str] = []
    environment_built_at: str = ""
    environment_notes: list[str] = []   # 분석 전 환경세팅 자동 갱신 등
    timing: Timing | None = None        # 걸린 시간 (이 칸이 생기기 전에 만든 보고서는 없음)
    created_at: str


class RequirementJudgment(Record):
    """요구 하나에 대한 LLM 답."""
    number: str
    status: Literal["충족", "미충족", "확인 필요", "제출 준비", "해당 없음"]
    card_ids: list[str] = []
    reason: str = ""


class EvaluationJudgment(Record):
    """평가 항목 하나에 대한 LLM 답."""
    number: str
    type: EvaluationType | None = None
    card_ids: list[str] = []
    max_points: float | None = None
    expected_points: float | None = None
    strengths: list[str] = []
    gaps: list[str] = []
    questions: list[str] = []
    reason: str = ""


class CardPick(Record):
    """LLM이 고른 카드 하나."""
    card_id: str
    reason: str = ""


class GroupJudgment(Record):
    """공고 묶음 하나에 대한 LLM 답."""
    requirements: list[RequirementJudgment] = []
    evaluations: list[EvaluationJudgment] = []
    topic_fit: TopicFit | None = None
    topic_domains: list[str] = []      # 공고 주제에 맞는 사업 영역 (목록에 있는 것만)
    topic_reason: str = ""
    similar_performance: list[CardPick] = []
    useful_cards: list[CardPick] = []


# ================================================================ 분석 기록과 사람의 검토

class HistoryRecord(Record):
    """분석 기록 하나 (넣은 공고 묶음)."""
    record_id: str
    name: str                      # 묶음 이름
    files: list[str]               # upload 안의 파일 이름
    added_by: str = ""
    added_at: str
    source_record: str = ""        # 다시 분석한 기록이면 원래 기록 ID


class QualitativeRating(Record):
    """정성평가 항목 하나에 대한 사람의 판단."""
    rating: Literal["상", "중", "하"] | None = None
    memo: str = ""


class Review(Record):
    """사람의 검토 한 번: 최종 판정(자동과 다르면 이유), 정성평가 판단, 메모."""
    reviewer: str
    saved_at: str                  # 저장 시각 (마이크로초까지: 가장 최근 검토를 정할 때)
    automatic_verdict: Verdict     # 검토할 때의 자동 판정
    final_verdict: Verdict
    reason: str = ""               # 자동 판정과 다르면 꼭 있어야 함
    ratings: dict[str, QualitativeRating] = {}   # 정성평가 항목 번호(E3 등) → 판단
    memo: str = ""


class RecordSummary(Record):
    """기록 목록의 한 줄."""
    record: HistoryRecord
    status: str
    progress: str = ""             # 실행 중이면 마지막 진행 알림 ("4/9 요구 분류: …")
    automatic_verdict: Verdict | None = None
    final_verdict: Verdict | None = None
    reviewed_by: str = ""
    seconds: int | None = None     # 분석에 걸린 시간 (보고서의 timing)


class FolderRecord(Record):
    """폴더의 공고 하나로 이미 넣은 기록."""
    record_id: str
    status: str                    # 기록 상태 (대기, 실행 중, 취소됨, 사람 판단 대기, 검토 완료 …)


class FolderGroup(Record):
    """폴더 안의 공고 하나: 하위 폴더 하나 (폴더 바로 아래 파일들은 폴더 이름의 공고 하나). 고르기 전이라 아직 기록이 아니다."""
    name: str                      # 공고 이름 (넣을 때 고르는 이름이자 기록 이름. 예: "검토할 공고/AI 교육 운영 용역")
    files: list[str]               # 들어 있는 파일 (공고 폴더 기준 경로)
    unsupported: list[str] = []    # 그 가운데 읽지 못하는 형식의 파일
    modified_at: str               # 가장 최근에 바뀐 파일의 시각 (새로 받은 공고 알아보기)
    records: list[FolderRecord] = []   # 같은 이름으로 이미 넣은 기록 (넣은 순서). 비었으면 아직 넣지 않은 공고


# ================================================================ 처음 실행 확인

LOGIN_CHECK, SOURCE_CHECK, SETTINGS_CHECK, ENVIRONMENT_CHECK = "AI 로그인", "자료 폴더", "팀 설정", "회사 자료 기초 정리"


class StartupCheck(Record):
    """처음 실행 때 확인하는 것 하나."""
    name: str                      # LLM 로그인 / 자료 폴더 / 팀 설정 / 회사 자료 기초 정리 (이 순서)
    ok: bool
    message: str                   # 화면에 그대로 보여 줄 설명 (안 됐으면 할 일)


class StartupStatus(Record):
    """처음 실행 확인 결과. ready면 공고를 올려 분석할 수 있다."""
    ready: bool
    checks: list[StartupCheck]
    next_step: str                 # 지금 할 일 한 줄
    needs_build: bool = False      # 앞의 셋은 됐고 기초 정리만 필요함 (자동으로 시작할 수 있음)


# ================================================================ 환경세팅 정보

class EnvironmentInfo(Record):
    """저장한 카드를 무엇으로 언제 만들었는지."""
    built_at: str
    built_by: str = ""
    source_dir: str
    source_fingerprint: str       # 자료 파일들(이름·크기·수정 시각)의 해시
    rules_fingerprint: str        # 규칙(config + 사용자 설정)의 해시
    card_counts: dict[str, int]
    llm: LLMUsage = LLMUsage()
    timing: Timing | None = None   # 환경세팅에 걸린 시간


# ================================================================ 진행 알림

# 진행 알림의 단계 (화면·프론트와 맞춘 말). 흐름마다 어떤 순서로 도는지는 workflows.FLOW_STAGES.
FLOW_ENVIRONMENT = "환경세팅"
FLOW_RUN = "실행"

EVIDENCE = "evidence"
READ_FILES = "read_files"
CODE_CARDS = "code_cards"
LLM_CARDS = "llm_cards"
SAVE_CARDS = "save_cards"
READ_REQUIREMENTS = "requirements"
LABELS = "labels"
CODE_CHECK = "code_check"
LLM_JUDGMENT = "llm_judgment"
VERDICT = "verdict"
USEFUL_INFO = "useful_info"
FINISHED = "finished"

STAGE_NAMES = {
    EVIDENCE: "근거 준비",
    READ_FILES: "파일 읽기",
    CODE_CARDS: "코드 정리",
    LLM_CARDS: "AI 정리",
    SAVE_CARDS: "카드 저장",
    READ_REQUIREMENTS: "요구 뽑기",
    LABELS: "요구 분류",
    CODE_CHECK: "코드 판정",
    LLM_JUDGMENT: "AI 판정",
    VERDICT: "판정 규칙",
    USEFUL_INFO: "활용 정보",
    FINISHED: "완료",
}
PROGRESS_FILE = "progress.jsonl"                     # 기록 폴더마다 (실행 흐름)
ENVIRONMENT_PROGRESS_FILE = "environment_progress.jsonl"   # 작업 폴더에 (환경세팅 흐름, 마지막 실행분만)


class State(StrEnum):
    """단계나 대상 하나의 상태."""
    RUNNING = "진행"
    DONE = "완료"
    CACHED = "저장된 결과 사용"   # LLM을 부르지 않고 저장해 둔 결과를 씀
    WAITING = "AI 미실행"         # AI를 부르지 않는 실행이라 결과가 없음 (예전 기록의 "LLM 미실행"도 이것으로 읽음)
    REFUSED = "거절"
    FAILED = "오류"
    CANCELLED = "취소"            # 사람이 분석을 취소함 (마지막 줄, 단계 finished)

    @classmethod
    def _missing_(cls, value: object) -> State | None:
        """예전 이름으로 저장된 상태 (진행 알림 파일)."""
        return cls.WAITING if value == "LLM 미실행" else None


class ProgressEvent(Record):
    """진행 이벤트 하나."""
    flow: str                      # 환경세팅 / 실행
    group_id: str = ""             # 실행 묶음 ID (환경세팅은 "")
    group_name: str = ""
    stage: str                     # 단계 키 (FLOW_STAGES)
    stage_name: str                # 화면에 띄울 단계 이름
    stage_number: int              # 흐름 안의 몇 번째 단계 (1부터)
    stage_count: int               # 흐름의 단계 수
    current: int = 0               # 단계 안의 몇 번째 대상 (0이면 대상 없음)
    total: int = 0
    target: str = ""               # 파일 이름, 묶음 이름 등
    message: str                   # 화면에 띄울 한 줄
    state: State = State.RUNNING
    time: str                      # ISO 시각


Sink = Callable[[ProgressEvent], None]


class Reporter(Protocol):
    """진행을 알리는 쪽의 약속 (구현은 workflows.Progress). 파일 읽기·LLM 실행·판정이 이것만 알고 쓴다."""

    def emit(self, stage: str, message: str, state: State = State.RUNNING,
             current: int = 0, total: int = 0, target: str = "") -> None:
        """이벤트 하나."""

    def step(self, stage: str, current: int, total: int, target: str, message: str,
             state: State = State.RUNNING) -> None:
        """단계 안의 대상 하나."""

    def done(self, stage: str, message: str, state: State = State.DONE) -> None:
        """단계 하나가 끝남."""


def read_lines(path: Path | str, model: type[ModelType]) -> list[ModelType]:
    """한 줄에 하나씩 JSON인 파일(manifest.jsonl, progress.jsonl)을 모델 목록으로 읽는다. 없으면 빈 목록."""
    path = Path(path)
    if not path.exists():
        return []
    return [model.model_validate_json(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
