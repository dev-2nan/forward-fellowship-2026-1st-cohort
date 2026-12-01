"""설정: config.toml의 모양(설정 스키마)과 불러오기, 작업 폴더 설정·내 컴퓨터 설정, 설정된 폴더 경로의 해석.

- 규칙의 내용(키워드, 패턴, 폴더 이름)은 config.toml에 두고, 그 모양은 여기의 Settings 클래스들이 정한다.
  저장하거나 주고받는 데이터의 모양은 schemas.py에 있다 (설정 스키마와 데이터 스키마를 나눔).
- 설정 두 가지: 작업 폴더 설정(settings.json: 팀 공통, 역할마다 폴더 경로·원본 증빙 폴더·사업 영역 키워드.
  읽을 때 config.toml 위에 덮어씀)과 내 컴퓨터 설정(local.json, 사용자 폴더의 .bidkit 아래: 자료 폴더 위치,
  작업 폴더 위치, 내 이름. 공유 드라이브는 컴퓨터마다 드라이브 문자가 다를 수 있어서 따로 둔다).
  저장하기 전에 check_settings로 확인한다.
- 폴더 경로의 해석: 파일이 어느 입력 역할 폴더에 드는지(source_role_of), 원본 증빙 폴더인지(proof_folder_kind).
규칙을 실제로 적용하는 일(대외비, 개인정보 표시, 문서 유형)은 reading/read_files.py에 있다.
"""
from __future__ import annotations

import getpass
import os
from pathlib import Path
from typing import Any, Literal

import tomllib
from pydantic import BaseModel, ConfigDict, Field

from .reading.block_tools import compact
from .schemas import read_model, write_model

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[1] / "config.toml"

# 입력 폴더 역할 (config.toml의 input_folders 키). 코드에서는 이 키로만 역할을 부른다.
SAMPLE_NOTICES = "sample_notices"
COMPANY_RECORDS = "company_records"
PAST_PROPOSALS = "past_proposals"
PAST_RESULTS = "past_results"
TARGET_NOTICES = "target_notices"
# 문서 유형 이름 (역할과 본문으로 정한다). config.toml의 [[document_types]] name과 같은 글자여야 한다.
PERFORMANCE_PROOF = "실적증명서"
CERTIFICATION_PROOF = "인증·수상"
PERFORMANCE_SUMMARY = "실적 정리"
STAFF_LIST = "인력 현황"
CURRICULUM_DOCUMENT = "커리큘럼"
PAST_PROPOSAL = "지난 제안서"
EVALUATION_OPINION = "평가의견"
RESULT_NOTICE = "결과 통보"
NOTICE_PARTS = ("입찰공고문", "제안요청서", "제출서식")   # 샘플 공고 폴더의 공고 종류
# config에 없는, 코드가 정하는 문서 유형
OTHER_DOCUMENT = "기타 문서"
NOTICE = "공고"                    # 샘플 공고 폴더에서 종류를 모르는 공고


# ---------------------------------------------------------------- 설정

class Settings(BaseModel):
    """설정 공통 부모. 설정 파일에 모르는 항목이 있으면 오류를 낸다(오타를 바로 알 수 있게)."""
    model_config = ConfigDict(extra="forbid")


class ConfidentialRules(Settings):
    """대외비 판정 규칙."""
    keywords: list[str]
    check_first_blocks: int


class PersonalInfoRules(Settings):
    """개인정보 표시 규칙."""
    labels: dict[str, list[str]]     # 종류 → 표의 항목 이름들
    patterns: dict[str, str]         # 종류 → 정규식


class DocumentTypeRule(Settings):
    """문서 유형 하나와 그 유형으로 볼 파일 경로 키워드."""
    name: str
    keywords: list[str]


class TableColumns(Settings):
    """실적 표(엑셀 시트, 문서 안의 표)의 항목별 머리글 이름들. 기간은 period, start·end, year 가운데 있는 것을 쓴다."""
    client: list[str] = []
    title: list[str] = []
    period: list[str] = []
    start: list[str] = []
    end: list[str] = []
    year: list[str] = []
    amount: list[str] = []
    participants: list[str] = []
    content: list[str] = []
    note: list[str] = []


class CertificateLabels(Settings):
    """실적증명서 표의 항목별 이름들."""
    client: list[str] = []
    title: list[str] = []
    period: list[str] = []
    amount: list[str] = []
    participants: list[str] = []
    content: list[str] = []
    note: list[str] = []


class VatKeywords(Settings):
    """금액 옆의 부가가치세 표기."""
    included: list[str] = []
    excluded: list[str] = []
    exempt: list[str] = []


class PerformanceRules(Settings):
    """실적 후보를 뽑을 때 쓰는 이름표."""
    table_document_types: list[str]
    source_priority: list[str]       # 증명 문서 다음으로 값을 채택하는 문서 유형 순서
    table_columns: TableColumns
    certificate_labels: CertificateLabels
    amount_units: dict[str, int]     # 단위 → 원으로 바꿀 때 곱하는 수
    vat_keywords: VatKeywords


class CertificationLabels(Settings):
    """인증·수상 원문의 항목별 이름들."""
    name: list[str] = []
    holder: list[str] = []
    scope: list[str] = []
    rank: list[str] = []
    first_certified: list[str] = []
    issued: list[str] = []
    validity: list[str] = []
    issuer: list[str] = []


class CertificationHistoryRules(Settings):
    """연혁 표에서 인증·수상 기록을 찾는 규칙 (코드가 먼저 읽고, LLM 결과가 저장돼 있으면 그것을 씀)."""
    document_types: list[str]
    min_date_rows: int               # 날짜 칸(몇 번째 열이든)이 있는 행이 이만큼 있으면 연혁 표로 본다
    kind_keywords: dict[str, list[str]]   # 기록 종류 → 칸 글자의 말 (위의 종류부터)


class CertificationRules(Settings):
    """인증·수상 카드를 만들 때 쓰는 이름표."""
    award_ranks: list[str]           # 상장 등급 단어
    kinds: dict[str, list[str]]      # 종류 → 제목·파일명 키워드
    history: CertificationHistoryRules
    labels: CertificationLabels


class LLMRules(Settings):
    """LLM 설정."""
    provider: Literal["api", "claude_code"]
    max_tokens: int
    max_chars_per_call: int          # 한 번에 보낼 글자 상한 (넘으면 나눠 부름)
    claude_code_command: str         # claude_code 제공자가 부를 명령
    models: dict[str, str]           # 작업 → 모델 (history, requirements, proposals, judgment)


class JudgmentRules(Settings):
    """진입 판정 규칙 (config의 judgment 설명)."""
    qualification_categories: list[str]
    evaluation_categories: list[str]
    topic_categories: list[str]
    topic_max_chars: int
    similar_performance_years: int
    max_parallel_groups: int
    notice_date_words: list[str]
    qualitative_default_links: list[str]
    business_domains: list[str]              # 회사의 사업 영역 키워드 (공고 주제 적합성)
    judgment_memo: str = ""                  # 팀 판단 기준 메모 (작업 폴더 설정에서만 씀. 비면 쓰지 않음)
    judgment_memo_max_chars: int
    credit_grades: list[str]
    evaluation_types: dict[str, list[str]]   # 가격 / 정량 / 정성 → 키워드
    evaluation_links: dict[str, list[str]]   # 근거 카드 묶음 → 키워드


class ExportRules(Settings):
    """내보내기 (PDF·HWP)."""
    font_paths: list[str]            # PDF 글꼴 (처음 있는 것)
    bold_font_paths: list[str] = []  # PDF 굵은 글꼴 (없으면 보통 글꼴)
    hwpx_font: str                   # HWP 문서에 적을 글꼴 이름


class BidResultLabels(Settings):
    """결과 통보·평가의견의 "항목: 값" 줄 항목 이름들."""
    notice_date: list[str] = []
    subject: list[str] = []
    evaluation_result: list[str] = []


class BidResultRules(Settings):
    """과거 입찰 결과를 정리할 때 쓰는 이름표."""
    notice_document_types: list[str]
    evaluation_document_types: list[str]
    opinion_table_headers: list[str]
    outcome_keywords: dict[str, list[str]]   # 결과 → 본문 표현 (위의 것을 먼저 봄)
    labels: BidResultLabels


class DocumentDateRules(Settings):
    """문서 기준일을 찾는 규칙."""
    cover_blocks: int                # 앞부분으로 볼 문단·줄 수 (표지의 날짜)
    keywords: list[str]              # 이 말이 있는 줄의 날짜를 기준일로 본다 (예: 개정)


class FigureTableColumns(Settings):
    """회사 수치 표의 머리글 이름들."""
    item: list[str] = []
    value: list[str] = []
    as_of: list[str] = []


class CompanyFigureRules(Settings):
    """회사 수치를 읽을 때 쓰는 이름표."""
    document_types: list[str]
    # 항목 → 그 항목의 증빙 문서 유형. 증빙 문서가 없으면 최신 날짜의 지난 제안서 값을 쓴다 (신용평가등급, 매출액, 자본금)
    proposal_trusted_items: dict[str, list[str]]
    min_known_labels: int            # 공고·제안서에서 아는 항목 이름이 이만큼 있는 항목 표는 회사 정보 표 (모르는 이름도 새 항목으로 읽음)
    items: dict[str, list[str]]      # 항목 → "항목 → 값" 칸의 이름들
    table_columns: FigureTableColumns


class CurriculumColumns(Settings):
    """커리큘럼 표의 머리글 이름들."""
    session: list[str] = []
    topic: list[str] = []
    content: list[str] = []
    hours: list[str] = []


class CurriculumRules(Settings):
    """커리큘럼 카드를 만들 때 쓰는 이름표."""
    document_types: list[str]
    table_columns: CurriculumColumns


class StaffLabels(Settings):
    """인력의 항목별 이름들 (이력서의 "항목 → 값" 칸, 제안서 인력 표의 머리글에 같이 쓴다)."""
    name: list[str] = []
    affiliation: list[str] = []
    position: list[str] = []
    specialty: list[str] = []
    career: list[str] = []
    education: list[str] = []
    lecture_career: list[str] = []
    employment: list[str] = []


class StaffRules(Settings):
    """인력 카드를 만들 때 쓰는 이름표."""
    document_types: list[str]
    name_line_labels: list[str]      # "이력서: 길태오"처럼 이름이 붙은 줄의 항목 이름
    title_words: list[str]           # "표하람 이력서"처럼 제목에서 빼면 이름이 남는 말
    labels: StaffLabels


class InputFolders(Settings):
    """입력 폴더 역할 키 → 자료 폴더 기준 경로 ("/"로 하위 폴더도 쓸 수 있음. 화면의 사용자 설정으로 바꿀 수 있음)."""
    sample_notices: str
    company_records: str
    past_proposals: str
    past_results: str
    target_notices: str


class CompanyRules(Settings):
    """회사 정보."""
    name: str


class ProofRules(Settings):
    """회사 자료 안의 원본 증빙 판정 규칙."""
    proof_folders: dict[str, str]     # 회사 자료 기준 폴더 경로 → 원본 증빙 종류. 이 폴더의 파일은 판정 없이 원본 증빙
    performance_title_words: list[str]
    certification_title_words: list[str]
    negative_title_words: list[str]
    closing_phrases: list[str]
    min_labeled_fields: int
    min_body_signals: int


class GradeRules(Settings):
    """근거 등급을 정할 문서 유형들 (① 원본 증빙은 proof_documents)."""
    summary_document_types: list[str]     # ② 엑셀 정리
    proposal_document_types: list[str]    # ③ 지난 제안서


class OutlineRules(Settings):
    """공고 구조(항목 나무, 숫자 조건) 규칙."""
    units: list[str]
    comparators: list[str]
    requirement_words: list[str]
    requirement_column_words: list[str]
    response_column_words: list[str]
    toc_words: list[str]              # 목차 제목 말 (이 말로 시작하는 짧은 줄 아래, 끝이 쪽 번호인 줄들이 목차)
    running_line_min_pages: int       # 이만큼 많은 쪽의 맨 위·맨 아래에 되풀이되는 줄은 머리말·꼬리말


class TableRules(Settings):
    """표 모양 판별 규칙 (목록 / 항목 / 배치 / 서식 / 제목)."""
    shape_document_types: list[str]   # 표 모양을 보고 읽는 방법을 고르는 문서 유형 (공고, 지난 제안서)
    heading_max_length: int           # 제목 표: 한 줄 표의 글자 칸 1~2개가 이 길이 이하
    header_max_length: int            # 머리글·이름 칸의 최대 길이
    box_min_length: int               # 두 열 이하 표의 첫 행에 이보다 긴 글이 있으면 글 상자 (배치 표)
    layout_min_rows: int              # 행이 이만큼 이상이고 ...
    layout_max_outside_paragraphs: int   # ... 표 밖 문단이 이 이하면 문서 전체가 표 안 (배치 표)
    form_min_empty: float             # 빈 칸 비율이 이 이상이면 서식 표 (번호 칸이 많은 일정표는 뺌)
    pair_min_label_share: float       # 항목 표: 이름 칸처럼 보이는 행의 비율
    pair_header_words: list[str]      # 두 열 항목 표의 첫 행 칸이 이 말로 끝나면 머리글 행 (예: "항목 | 내용")


class CoverageRules(Settings):
    """읽힘 보고서 규칙."""
    expected: dict[str, list[str]]   # 카드 묶음 → 절 이름에 이 말이 있으면 그 묶음의 카드가 나와야 함


class NoticeGroupRules(Settings):
    """공고 묶음 규칙."""
    format_priority: list[str]   # 같은 묶음에 이름이 같은 파일이 여러 형식으로 있으면 이 순서로 하나만 읽는다


class RequirementRules(Settings):
    """⑥ 진입 요구 조건 규칙 (공고 구조의 항목을 요구 종류로 나누기)."""
    notice_document_types: list[str]          # 요구를 읽을 공고 문서 유형 (샘플 공고)
    proposal_document_types: list[str]        # 대응 사례를 읽을 문서 유형 (지난 제안서)
    heading_max_length: int                   # 아래 항목이 있고 글자가 이보다 짧으면 제목일 뿐이라 카드로 만들지 않는다
    excluded_category: str                    # 이 종류의 항목은 카드로 만들지 않는다 (문의처, 목차 등)
    label_items_per_call: int                 # B2 한 번에 보낼 요구 항목 수 상한 (넘으면 나눠 부름)
    mention_skip_prefixes: list[str]          # 지난 제안서에서 이 말로 시작하는 요구 언급은 뺀다 (예: "출처: … 과업지시서")
    categories: dict[str, list[str]]          # 요구 종류 → 위 단계 제목의 키워드 (위에서부터 먼저 본다)
    subjects: dict[str, list[str]]            # 무엇에 대한 요구인지 → 항목 글자의 키워드


class Rules(Settings):
    """config.toml 전체."""
    input_folders: InputFolders
    company: CompanyRules
    proof_rules: ProofRules
    confidential: ConfidentialRules
    personal_info: PersonalInfoRules
    document_types: list[DocumentTypeRule]
    proof_documents: dict[str, list[str]]
    grades: GradeRules   # 카드 종류 → 증명 문서로 보는 문서 유형들
    performance: PerformanceRules
    certification: CertificationRules
    bid_results: BidResultRules
    document_dates: DocumentDateRules
    company_figures: CompanyFigureRules
    curriculum: CurriculumRules
    staff: StaffRules
    llm: LLMRules
    judgment: JudgmentRules
    export: ExportRules
    outline: OutlineRules
    tables: TableRules
    notice_groups: NoticeGroupRules
    coverage: CoverageRules
    requirements: RequirementRules


def load_rules(config_path: Path = DEFAULT_CONFIG_PATH, store_dir: Path | str | None = None) -> Rules:
    """설정 파일을 읽어 검증된 규칙으로 돌려준다. 형식이 틀리면 오류를 낸다.

    store_dir(작업 폴더)를 주면 그 작업 폴더 설정(settings.json: 역할마다 폴더 경로)을 위에 덮어쓴다.
    """
    with open(config_path, "rb") as config_file:
        rules = Rules.model_validate(tomllib.load(config_file))
    if store_dir is None:
        return rules
    return apply_settings(rules, load_settings(store_dir))


# ---------------------------------------------------------------- 대외비


# ---------------------------------------------------------------- 개인정보


# ---------------------------------------------------------------- 키워드로 분류하기


# ---------------------------------------------------------------- 문서 유형


# ---------------------------------------------------------------- 입력 역할과 문서 유형

def path_parts(path: str) -> list[str]:
    """비교용 경로 조각들 ("/"와 "\\"로 나누고, 조각마다 띄어쓰기를 지움)."""
    return [compact(part) for part in path.replace("\\", "/").split("/") if part.strip()]


def folder_rest(relative_name: str, folder: str) -> list[str] | None:
    """파일이 folder 아래에 있으면 folder 뒤의 경로 조각들(원래 글자), 아니면 None. 폴더 바로 아래 파일이면 [파일 이름]."""
    folder_parts = path_parts(folder)
    name_parts = [part for part in relative_name.split("/") if part]
    if not folder_parts or len(name_parts) <= len(folder_parts):
        return None
    if [compact(part) for part in name_parts[:len(folder_parts)]] != folder_parts:
        return None
    return name_parts[len(folder_parts):]


def source_role_of(relative_name: str, rules: Rules) -> str | None:
    """파일의 입력 역할 키: input_folders의 어느 폴더 아래에 있는지로 정한다 (여러 폴더에 들면 가장 깊은 폴더). 아니면 None."""
    matches = [(len(path_parts(folder)), role) for role, folder in rules.input_folders.model_dump().items()
               if folder_rest(relative_name, folder) is not None]
    return max(matches)[1] if matches else None


def proof_folder_kind(relative_name: str, rules: Rules) -> str | None:
    """회사 자료 안의 원본 증빙 폴더(proof_folders, 회사 자료 기준 경로) 아래 파일이면 그 원본 증빙 종류.

    예: "03_회사자료/실적증명/A.pdf" → 실적증명서.
    """
    rest = folder_rest(relative_name, rules.input_folders.company_records)
    if rest is None:
        return None
    inner_name = "/".join(rest)
    return next((kind for folder, kind in rules.proof_rules.proof_folders.items()
                 if folder_rest(inner_name, folder) is not None), None)


SETTINGS_FILE = "settings.json"
LOCAL_SETTINGS_VARIABLE = "BIDKIT_LOCAL_SETTINGS"   # 내 컴퓨터 설정 파일 위치를 바꿀 때 (테스트 등)
DEFAULT_WORKSPACE = "store"
ROLE_NAMES = {
    SAMPLE_NOTICES: "샘플 공고",
    PAST_PROPOSALS: "지난 제안서",
    COMPANY_RECORDS: "회사 자료",
    PAST_RESULTS: "결과 자료",
    TARGET_NOTICES: "검토할 공고 (성능 테스트)",
}


class WorkspaceSettings(BaseModel):
    """팀 설정 (작업 폴더의 settings.json). 비어 있는 항목은 config.toml의 기본값을 쓴다 (바꾼 항목만 저장)."""
    model_config = ConfigDict(extra="forbid")
    input_folders: dict[str, str] = Field({}, description="역할 키 → 자료 폴더 기준 경로. 준 역할만 바뀜")
    proof_folders: dict[str, str] = Field({}, description="회사 자료 기준 경로 → 원본 증빙 종류. 주면 목록 전체가 바뀜")
    business_domains: list[str] = Field([], description="회사의 사업 영역 키워드. 주면 목록 전체가 바뀜")
    judgment_memo: str = Field("", description="팀 판단 기준 메모. LLM 판정에 참고로 붙음 (비면 쓰지 않음)")
    company_name: str = Field("", description="회사 이름 (원본 증빙의 보유자 확인). 비면 기본값")
    confidential_keywords: list[str] = Field([], description="대외비 말. 주면 목록 전체가 바뀜")
    similar_performance_years: int | None = Field(None, description="유사 실적으로 보는 햇수 (1 이상). 비면 기본값")
    evaluation_links: dict[str, list[str]] = Field({}, description="카드 묶음 → 평가 항목 키워드. 준 묶음만 바뀜")


class LocalSettings(BaseModel):
    """내 컴퓨터 설정 (사용자 폴더의 .bidkit/local.json)."""
    model_config = ConfigDict(extra="forbid")
    source_dir: str = Field("", description="자료 폴더 (회사 자료 원문, 이 컴퓨터에서의 위치)")
    workspace_dir: str = Field("", description="작업 폴더 (이 컴퓨터에서의 위치). 비면 현재 폴더의 store")
    user_name: str = Field("", description="기록·판정의 작성자 이름. 비면 컴퓨터 로그인 이름")
    max_parallel_groups: int = Field(0, description="동시에 분석하는 묶음 수 (내 구독 한도에 맞춤). 0이면 기본값")


# ---------------------------------------------------------------- 설정 화면용 정보
# 프론트가 항목 이름·설명·입력 종류·고를 값을 하드코딩하지 않고, 이 목록을 돌면서 입력칸을 그리게 한다.

SettingInput = Literal["text", "long_text", "number", "text_list", "folder", "role_folders", "proof_folders",
                       "keyword_groups"]


class SettingChoice(BaseModel):
    """고를 수 있는 값 하나."""
    value: str                     # 저장하는 값 (예: 역할 키 company_records, 증빙 종류 실적증명서)
    label: str                     # 화면 문구


class SettingField(BaseModel):
    """설정 항목 하나: 화면에 입력칸 하나."""
    key: str = Field(description="저장할 때의 칸 이름 (WorkspaceSettings·LocalSettings의 칸)")
    label: str = Field(description="화면에 보일 항목 이름")
    description: str = Field(description="화면에 보일 설명")
    input: SettingInput = Field(description=(
        "입력칸 종류. text: 한 줄 글자 / long_text: 여러 줄 글자(max_length) / number: 숫자(minimum) / "
        "text_list: 글자 여러 개(추가·삭제) / folder: 이 컴퓨터의 폴더 경로 / "
        "role_folders: 역할(choices, 고정)마다 경로 하나 / proof_folders: 경로 → 종류(choices에서 고름) 짝 여러 개 / "
        "keyword_groups: 카드 묶음(choices, 고정)마다 키워드 여러 개"))
    choices: list[SettingChoice] = Field([], description="고를 수 있는 값 (역할, 증빙 종류, 카드 묶음). 없으면 빈 목록")
    list_mode: Literal["", "replace_all", "per_key"] = Field("", description=(
        "여러 값 항목의 저장 방식. replace_all: 준 목록이 전체가 됨 (기본값에 더해지지 않음) / "
        "per_key: 준 키만 바뀌고 나머지는 기본값"))
    minimum: int | None = None
    max_length: int | None = None
    default: Any = Field(description="기본값 (config.toml, 내 컴퓨터 설정은 정하지 않았을 때 쓰는 값)")
    current: Any = Field(description="지금 쓰는 값 (기본값 위에 바꾼 값을 덮은 것). 입력칸에 채울 값")
    changed: bool = Field(description="기본값에서 바꿨는지 (저장된 설정에 이 항목이 있음)")
    effect: str = Field("", description="바꾸면 생기는 일 (화면에 안내로 보여 줌)")


class SettingProblem(BaseModel):
    """설정 문제 하나 (어느 항목인지와 설명). 입력칸 옆에 보여 준다."""
    field: str                     # 항목 키 (SettingField.key)
    message: str


class TeamSettingsView(BaseModel):
    """팀 설정 화면: 저장된 것(바꾼 항목만), 지금 쓰는 값, 기본값, 항목 설명, 항목별 문제."""
    saved: WorkspaceSettings
    current: WorkspaceSettings
    defaults: WorkspaceSettings
    fields: list[SettingField]
    problems: list[SettingProblem]


class LocalSettingsView(BaseModel):
    """내 컴퓨터 설정 화면: 저장된 것, 항목 설명, 항목별 문제."""
    saved: LocalSettings
    fields: list[SettingField]
    problems: list[SettingProblem]


REREAD_FILES = "바꾸면 다음 처음 실행 확인·분석 때 자료 파일을 다시 처리함 (기초 정리가 다시 돔)"
NEXT_ANALYSIS = "다음 분석부터 판정에 씀"
NEXT_ANALYSIS_LLM = "다음 분석부터 판정에 씀 (LLM 판정을 새로 부름)"


def team_values(rules: Rules) -> WorkspaceSettings:
    """규칙에서 팀 설정 항목의 값만 뽑는다 (지금 쓰는 값, 기본값을 보여 줄 때)."""
    return WorkspaceSettings(
        input_folders=rules.input_folders.model_dump(), proof_folders=dict(rules.proof_rules.proof_folders),
        business_domains=list(rules.judgment.business_domains), judgment_memo=rules.judgment.judgment_memo,
        company_name=rules.company.name, confidential_keywords=list(rules.confidential.keywords),
        similar_performance_years=rules.judgment.similar_performance_years,
        evaluation_links=dict(rules.judgment.evaluation_links),
    )


def team_setting_fields(saved: WorkspaceSettings, current: Rules, defaults: Rules) -> list[SettingField]:
    """팀 설정 화면의 항목들 (화면에 보일 순서). current는 팀 설정을 덮은 규칙, defaults는 config.toml 그대로."""
    now, base = team_values(current), team_values(defaults)
    changed = set(saved.model_dump(exclude_defaults=True))
    kinds = sorted(set(defaults.proof_rules.proof_folders.values()))

    def field(key: str, label: str, description: str, input: SettingInput, effect: str, **options) -> SettingField:
        return SettingField(key=key, label=label, description=description, input=input, effect=effect,
                            default=getattr(base, key), current=getattr(now, key), changed=key in changed, **options)

    return [
        field("business_domains", "사업 영역", "회사의 사업 영역 키워드. 공고 주제가 맞는지 보는 기준이다 "
              "(부적합 → 비권장, 일부 적합 → 조건부 권장).", "text_list", NEXT_ANALYSIS_LLM, list_mode="replace_all"),
        field("judgment_memo", "판단 기준 메모", "팀의 판단 기준을 글로 적으면 LLM 판정에 참고로 붙고, 보고서에 어떤 메모로 "
              "판정했는지 남는다. 비어 있으면 쓰지 않는다.", "long_text", NEXT_ANALYSIS_LLM,
              max_length=defaults.judgment.judgment_memo_max_chars),
        field("similar_performance_years", "유사 실적 기간 (년)", "공고 기준일부터 이 햇수 안에 끝난 실적만 유사 실적으로 본다.",
              "number", NEXT_ANALYSIS, minimum=1),
        field("company_name", "회사 이름", "원본 증빙(실적증명서·인증서)의 보유자가 이 회사인지 확인할 때 쓴다.",
              "text", REREAD_FILES),
        field("confidential_keywords", "대외비 말", "이 말이 파일 경로나 문서 앞부분에 있으면 그 파일은 읽지 않는다.",
              "text_list", REREAD_FILES, list_mode="replace_all"),
        field("input_folders", "역할 폴더", "자료 폴더 안에서 역할마다 쓰는 폴더 (자료 폴더 기준 경로, 하위 폴더도 됨).",
              "role_folders", REREAD_FILES, list_mode="per_key",
              choices=[SettingChoice(value=role, label=name) for role, name in ROLE_NAMES.items()]),
        field("proof_folders", "원본 증빙 폴더", "회사 자료 폴더 안에서 이 폴더에 든 파일은 판정 없이 원본 증빙으로 인정한다 "
              "(회사 자료 기준 경로 → 종류).", "proof_folders", REREAD_FILES, list_mode="replace_all",
              choices=[SettingChoice(value=kind, label=kind) for kind in kinds]),
        field("evaluation_links", "평가 연결 키워드", "평가 항목 글자에 이 말이 있으면 그 카드 묶음을 근거로 잇는다.",
              "keyword_groups", NEXT_ANALYSIS, list_mode="per_key",
              choices=[SettingChoice(value=name, label=name) for name in defaults.judgment.evaluation_links]),
    ]


def local_setting_fields(saved: LocalSettings, defaults: Rules) -> list[SettingField]:
    """내 컴퓨터 설정 화면의 항목들."""
    login_name = getpass.getuser()
    parallel = defaults.judgment.max_parallel_groups
    return [
        SettingField(key="source_dir", label="자료 폴더", description="회사 자료 원문이 든 폴더 (이 컴퓨터에서의 위치). "
                     "역할 폴더(샘플 공고, 지난 제안서, 회사 자료 …)가 이 안에 있어야 한다.", input="folder",
                     default="", current=saved.source_dir, changed=bool(saved.source_dir), effect=REREAD_FILES),
        SettingField(key="workspace_dir", label="작업 폴더", description="결과(카드, 분석 기록)가 쌓이는 폴더. "
                     "팀이 같이 쓰면 공유 드라이브의 폴더를 고른다.", input="folder", default=DEFAULT_WORKSPACE,
                     current=saved.workspace_dir or DEFAULT_WORKSPACE, changed=bool(saved.workspace_dir),
                     effect="바꾸면 그 폴더의 기록·카드를 씀 (서버를 다시 띄울 필요 없음)"),
        SettingField(key="user_name", label="내 이름", description="분석 기록과 최종 판정에 남는 작성자 이름.",
                     input="text", default=login_name, current=saved.user_name or login_name,
                     changed=bool(saved.user_name), effect="다음 기록·검토부터 씀"),
        SettingField(key="max_parallel_groups", label="동시 분석 수", description="한 번에 분석하는 공고 수. "
                     "내 Claude 구독 사용량 한도에 맞춰 낮게 둔다. 0이면 기본값.", input="number", minimum=0,
                     default=parallel, current=saved.max_parallel_groups or parallel,
                     changed=bool(saved.max_parallel_groups), effect="다음 분석부터 씀"),
    ]


def local_settings_problems(settings: LocalSettings) -> list[SettingProblem]:
    """내 컴퓨터 설정의 문제들."""
    problems = []
    if settings.source_dir and not Path(settings.source_dir).is_dir():
        problems.append(SettingProblem(field="source_dir", message=f"자료 폴더가 없음: {settings.source_dir}"))
    if settings.max_parallel_groups < 0:
        problems.append(SettingProblem(field="max_parallel_groups", message="동시 분석 수는 0 이상"))
    return problems


# ---------------------------------------------------------------- 작업 폴더 설정

def load_settings(workspace_dir: Path | str) -> WorkspaceSettings:
    """작업 폴더의 settings.json을 읽는다. 없으면 빈 설정 (모두 기본값)."""
    return read_model(Path(workspace_dir) / SETTINGS_FILE, WorkspaceSettings) or WorkspaceSettings()


def save_settings(workspace_dir: Path | str, settings: WorkspaceSettings) -> None:
    """작업 폴더의 settings.json으로 저장한다 (확인은 check_settings로 먼저 한다)."""
    write_model(Path(workspace_dir) / SETTINGS_FILE, settings)


def apply_settings(rules: Rules, settings: WorkspaceSettings) -> Rules:
    """작업 폴더 설정을 규칙 위에 덮어쓴 새 규칙."""
    folders = rules.input_folders.model_copy(update={role: path for role, path in settings.input_folders.items() if path})
    proof = rules.proof_rules
    if settings.proof_folders:
        proof = proof.model_copy(update={"proof_folders": dict(settings.proof_folders)})
    judgment_update: dict = {}
    if settings.business_domains:
        judgment_update["business_domains"] = list(settings.business_domains)
    if settings.judgment_memo.strip():
        judgment_update["judgment_memo"] = settings.judgment_memo.strip()
    if settings.similar_performance_years:
        judgment_update["similar_performance_years"] = settings.similar_performance_years
    if settings.evaluation_links:
        judgment_update["evaluation_links"] = {**rules.judgment.evaluation_links, **settings.evaluation_links}
    update = {"input_folders": folders, "proof_rules": proof, "judgment": rules.judgment.model_copy(update=judgment_update)}
    if settings.company_name.strip():
        update["company"] = rules.company.model_copy(update={"name": settings.company_name.strip()})
    if settings.confidential_keywords:
        update["confidential"] = rules.confidential.model_copy(update={"keywords": list(settings.confidential_keywords)})
    return rules.model_copy(update=update)


def check_settings(settings: WorkspaceSettings, rules: Rules, source_dir: Path | str | None = None) -> list[str]:
    """설정의 문제들 (없으면 빈 목록). rules는 config.toml의 기본 규칙, source_dir를 주면 폴더가 있는지도 본다."""
    return [problem.message for problem in settings_problems(settings, rules, source_dir)]


def settings_problems(
    settings: WorkspaceSettings, rules: Rules, source_dir: Path | str | None = None,
) -> list[SettingProblem]:
    """설정의 문제들을 항목별로 (화면은 입력칸 옆에 보여 줌). 자료 폴더 자체가 없으면 내 컴퓨터 설정의 source_dir."""
    problems = []

    def problem(field: str, message: str) -> None:
        problems.append(SettingProblem(field=field, message=message))

    unknown_roles = sorted(set(settings.input_folders) - set(ROLE_NAMES))
    if unknown_roles:
        problem("input_folders", f"모르는 역할: {', '.join(unknown_roles)}")
    known_kinds = set(rules.proof_rules.proof_folders.values())
    for folder, kind in settings.proof_folders.items():
        if kind not in known_kinds:
            problem("proof_folders", f"원본 증빙 종류를 모름: {folder} → {kind} (가능: {', '.join(sorted(known_kinds))})")
    if settings.similar_performance_years is not None and settings.similar_performance_years < 1:
        problem("similar_performance_years", f"유사 실적 햇수는 1 이상: {settings.similar_performance_years}")
    unknown_links = sorted(set(settings.evaluation_links) - set(rules.judgment.evaluation_links))
    if unknown_links:
        problem("evaluation_links",
                f"모르는 카드 묶음: {', '.join(unknown_links)} (가능: {', '.join(rules.judgment.evaluation_links)})")
    if len(settings.judgment_memo.strip()) > rules.judgment.judgment_memo_max_chars:
        problem("judgment_memo", f"판단 기준 메모가 너무 김: {len(settings.judgment_memo.strip())}자 "
                                 f"(최대 {rules.judgment.judgment_memo_max_chars}자)")
    if unknown_roles:
        return problems
    applied = apply_settings(rules, settings)
    folders = applied.input_folders.model_dump()
    by_path: dict[tuple[str, ...], list[str]] = {}
    for role, folder in folders.items():
        by_path.setdefault(tuple(path_parts(folder)), []).append(ROLE_NAMES[role])
    for names in by_path.values():
        if len(names) > 1:
            problem("input_folders", f"여러 역할이 같은 폴더를 가리킴: {', '.join(names)}")
    if not source_dir:
        return problems
    source = Path(source_dir)
    if not source.is_dir():
        problem("source_dir", f"자료 폴더가 없음: {source_dir}")
        return problems
    for role, folder in folders.items():
        if not (source / folder).is_dir():
            problem("input_folders", f"{ROLE_NAMES[role]} 폴더가 없음: {folder}")
    company = source / folders[COMPANY_RECORDS]
    for folder in applied.proof_rules.proof_folders:
        if company.is_dir() and not (company / folder).is_dir():
            problem("proof_folders", f"원본 증빙 폴더가 회사 자료 안에 없음: {folder}")
    return problems


# ---------------------------------------------------------------- 내 컴퓨터 설정

def local_settings_path() -> Path:
    """내 컴퓨터 설정 파일 (환경 변수 BIDKIT_LOCAL_SETTINGS가 있으면 그 경로)."""
    if os.environ.get(LOCAL_SETTINGS_VARIABLE):
        return Path(os.environ[LOCAL_SETTINGS_VARIABLE])
    return Path.home() / ".bidkit" / "local.json"


def load_local_settings() -> LocalSettings:
    """내 컴퓨터 설정 (없으면 빈 설정)."""
    return read_model(local_settings_path(), LocalSettings) or LocalSettings()


def save_local_settings(settings: LocalSettings) -> None:
    """내 컴퓨터 설정을 저장한다."""
    write_model(local_settings_path(), settings)


def default_workspace() -> str:
    """작업 폴더: 내 컴퓨터 설정의 작업 폴더, 없으면 현재 폴더의 store."""
    return load_local_settings().workspace_dir or DEFAULT_WORKSPACE


def current_user() -> str:
    """작성자 이름: 내 컴퓨터 설정의 이름, 없으면 컴퓨터 로그인 이름."""
    return load_local_settings().user_name or getpass.getuser()
