"""2단계 카드의 데이터 모양: 근거가 붙은 값, 기간, 금액, 실적·인증·수상·회사 수치·커리큘럼·인력 카드, 과거 입찰 결과.

카드의 값은 모두 "값 + 근거(어느 파일의 어느 위치, 원문 글자)"로 둔다.
근거가 없는 값은 빈칸이고, 글자는 있는데 해석하지 못한 값은 근거와 함께 문제를 남긴다.
동작 코드는 두지 않는다 (records.py와 같은 원칙). 금액의 VAT 포함 계산만 예외로 둔다.
"""
from __future__ import annotations

import datetime
from enum import StrEnum
from typing import Generic, Literal, TypeVar

from .records import Location, PersonalInfo, Record

ValueType = TypeVar("ValueType")


class Evidence(Record):
    """값의 근거 하나: 1단계 추출 결과의 블록 하나."""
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
    """카드의 근거 등급. 증명 문서(config.toml의 proof_documents)가 출처에 있는지로 정한다."""
    PROVEN = "증명됨"              # 원본 증명 문서가 있음 → 평가 반영 예상
    UNPROVEN = "미증명"            # 정리 엑셀·소개서·제안서에만 있음 → 자료로는 씀


class DifferenceKind(StrEnum):
    """채택한 값과 다른 출처 값의 차이 종류."""
    MISMATCH = "불일치"            # 값이 실제로 다름 (예: 기간이 1년 어긋남)
    VAT_BASIS = "VAT 기준 차이"    # 한쪽이 다른 쪽의 VAT 포함 금액 (예: 2,400만 별도 ↔ 2,640만)
    WORDING = "표기 차이"          # 글자 항목의 표기만 다름 (예: 사업명 끝의 "위탁")


class Difference(Record):
    """채택하지 않은 출처 값 하나와, 채택한 값과의 차이."""
    field: str                     # 항목 이름 (예: period)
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


class PerformanceCard(Record):
    """같은 실적의 후보들을 합친 실적 카드 하나 (자동으로 만든 것. 사람 편집은 2-C에서 따로 적용).

    항목마다 원본 우선으로 값을 하나 채택하고, 채택하지 않은 다른 값은 differences에 남긴다.
    """
    card_id: str
    grade: Grade
    client: SourcedValue[str] = SourcedValue()
    title: SourcedValue[str] = SourcedValue()
    period: SourcedValue[Period] = SourcedValue()
    amount: SourcedValue[Amount] = SourcedValue()
    participants: SourcedValue[int] = SourcedValue()
    content: SourcedValue[str] = SourcedValue()
    note: SourcedValue[str] = SourcedValue()
    sources: list[CardSource]
    differences: list[Difference] = []
    problems: list[str] = []       # 사람이 확인해야 할 점 (예: 어느 실적인지 하나로 정할 수 없음)


class Validity(Record):
    """유효기간. 끝 날짜만 적힌 경우("2026년 5월 14일까지")는 시작이 없다."""
    start: datetime.date | None = None
    end: datetime.date


class CertificationCard(Record):
    """인증·수상 원문 하나로 만든 카드 (인증서, 인정서, 확인서, 상장).

    유효한지는 공고 기준일에 따라 달라지므로 저장하지 않고 판정할 때 계산한다.
    """
    card_id: str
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
    sources: list[CardSource]
    differences: list[Difference] = []
    problems: list[str] = []


class ItemOpinion(Record):
    """평가의견 표의 한 행: 평가 항목과 그 의견 (원문 그대로)."""
    item: str                      # 평가 항목 (예: 수행 실적, 차별성)
    opinion: SourcedValue[str]     # 의견. 근거에 의견 칸과 항목 칸이 함께 들어간다


class BidResult(Record):
    """과거 입찰 결과 하나: 결과 통보와, 같은 사업의 평가의견을 이은 것.

    진입 판단의 기준이 아니라 사람이 읽는 참고 정보다. 카드와 섞지 않고 판정 계산에도 쓰지 않는다.
    """
    result_id: str
    project_key: str               # 두 문서를 잇는 사업 이름 (파일명의 마지막 "_" 뒤, 예: 이러닝플랫폼구축)
    notice_date: SourcedValue[datetime.date] = SourcedValue()   # 결과 통보 날짜
    subject: SourcedValue[str] = SourcedValue()                 # 결과 통보 제목
    outcome: SourcedValue[str] = SourcedValue()                 # 선정 / 탈락 (근거는 그 표현이 있는 본문 줄)
    evaluation_result: SourcedValue[str] = SourcedValue()       # 평가의견의 "평가 결과" 원문 (예: 71.5점 / 100점)
    opinions: list[ItemOpinion] = []
    sources: list[CardSource]
    problems: list[str] = []


class FigureCard(Record):
    """회사 수치 하나 (직원 수, 누적 수강생, 설립일 등). 같은 항목의 출처들 가운데 기준일이 가장 최근인 값을 채택한다(Q14).

    수치에는 증명 문서가 없으므로 등급 대신 값마다 기준일과 출처를 보여 준다.
    """
    card_id: str
    item: str                      # 항목 이름 (config.toml의 company_figures.items 이름, 없으면 표에 적힌 이름)
    value: SourcedValue[str] = SourcedValue()      # 적힌 그대로 (예: 42명, 31억 원(2025년))
    as_of: SourcedValue[Period] = SourcedValue()   # 기준일 (값 옆에 적힌 날짜, 없으면 문서 기준일)
    sources: list[CardSource]
    differences: list[Difference] = []
    problems: list[str] = []


class CurriculumSession(Record):
    """커리큘럼의 한 회차."""
    number: str                    # 회차 (적힌 그대로)
    topic: SourcedValue[str] = SourcedValue()
    content: SourcedValue[str] = SourcedValue()
    hours: SourcedValue[float] = SourcedValue()


class CurriculumCard(Record):
    """커리큘럼 한 판 (문서 하나). 개정일이 가장 최근인 판을 최신판으로 표시한다(Q07)."""
    card_id: str
    title: SourcedValue[str] = SourcedValue()
    revised: SourcedValue[Period] = SourcedValue()   # 개정일 (문서 기준일)
    sessions: list[CurriculumSession] = []
    total_hours: float | None = None   # 회차 시간의 합. 읽지 못한 시간이 있으면 None
    is_latest: bool = False
    sources: list[CardSource]
    problems: list[str] = []


class StaffCard(Record):
    """인력 한 사람. 이력서와 제안서 인력 표의 값을 사람별·항목별로 합치고, 기준일이 가장 최근인 값을 채택한다(Q14, Q22).

    휴대전화·주소 같은 개인정보 칸은 읽지 않는다. 연령도 서식이 요구할 때만 쓰므로 읽지 않는다(Q17).
    """
    card_id: str
    name: str
    affiliation: SourcedValue[str] = SourcedValue()      # 소속
    position: SourcedValue[str] = SourcedValue()         # 직위·직책
    specialty: SourcedValue[str] = SourcedValue()        # 전문 분야
    career: SourcedValue[str] = SourcedValue()           # 경력
    education: SourcedValue[str] = SourcedValue()        # 학력·학위
    lecture_career: SourcedValue[str] = SourcedValue()   # 강의 경력
    employment: SourcedValue[str] = SourcedValue()       # 근무 유형 (정규·외부, 상근·비상근)
    sources: list[CardSource]
    differences: list[Difference] = []
    problems: list[str] = []


class EditAction(StrEnum):
    """사람 편집의 종류."""
    SET = "수정"                   # 항목 값을 정한다 (판단 불가 해결, 틀린 값 바로잡기)
    NOTE = "메모"                  # 카드에 메모를 붙인다 (예: 갱신은 담당자 확인)
    IGNORE = "무시"                # 카드를 쓰지 않는다 (지우지 않고 숨김)
    RESTORE = "되살리기"           # 무시를 취소한다
    ADD = "추가"                   # 자료에 없는 카드를 사람이 만든다 (예: 신용등급, 원본 없는 실적)


class EditRecord(Record):
    """사람 편집 하나. data/edits.jsonl에 한 줄씩 쌓기만 하고 고치거나 지우지 않는다.

    자동 카드는 언제든 다시 만들 수 있고, 편집은 그 위에 차례로 다시 적용된다.
    """
    edit_id: str
    action: EditAction
    collection: str                # 실적 / 인증·수상 / 과거 결과
    target_id: str                 # 편집할 카드 ID (추가면 새로 만들 카드 ID)
    field: str = ""                # 수정할 항목 (수정일 때)
    value: str = ""                # 수정할 값 또는 메모 내용 (사람이 쓴 글자 그대로)
    values: dict[str, str] = {}    # 추가할 카드의 항목 → 값 (추가일 때)
    original_value: str = ""       # 수정할 때 그 항목의 값 (사람이 읽는 형태). 나중에 원본이 바뀌었는지 알아보는 데 쓴다
    reason: str = ""
    editor: str                    # 편집한 사람
    edited_at: datetime.datetime


class PerformanceCandidate(Record):
    """문서 하나에서 나온 실적 후보 하나 (엑셀 한 행, 또는 실적증명서 한 장).

    같은 실적의 후보들을 합쳐 카드로 만드는 일은 다음 단계(2-B)에서 한다.
    """
    file_id: str                   # 후보가 나온 파일
    original_name: str
    document_type: str             # 예: "실적 정리", "실적증명서"
    client: SourcedValue[str] = SourcedValue()        # 고객·발주처
    title: SourcedValue[str] = SourcedValue()         # 사업명
    period: SourcedValue[Period] = SourcedValue()
    amount: SourcedValue[Amount] = SourcedValue()
    participants: SourcedValue[int] = SourcedValue()  # 인원
    content: SourcedValue[str] = SourcedValue()       # 교육 내용
    note: SourcedValue[str] = SourcedValue()          # 비고
