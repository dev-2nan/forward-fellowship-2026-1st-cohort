"""회사 정보 카드 만들기: 파일 읽기 결과(store/docs)를 읽어 근거가 붙은 카드를 카테고리별로 만든다.

입력 역할(폴더)과 문서 유형은 파일 읽기(reading/read_files)에서 정해진다 (config.toml의 input_folders, proof_rules).
값마다 원래 블록의 위치와 글자를 근거로 붙이고, 원본 우선·최근 날짜 우선으로 값을 채택하며,
정할 수 없으면 판단 불가로 남겨 확인할 것(collect_todo)에 올린다. 카드는 고치지 않는다 (사람은 원본 파일을 고친다).

카테고리 (CATEGORIES)와 모듈
- ①~④ 실적·수상   performance.py, certification.py
    근거 등급(Grade) = 출처 가운데 가장 강한 것: ① 원본 증빙 > ② 엑셀 정리 > ③ 지난 제안서 > ④ 기타 문서
- ⑤ 필수 정보       basics.py  (회사명·직원 수 등은 기준일이 가장 최근인 값, 커리큘럼은 최신판 표시)
- ⑥ 진입 요구 조건  requirements.py   (샘플 공고의 요구, 지난 제안서의 대응 사례·요구 언급. 공고 구조 파서를 씀)
- ⑦ 인적 정보       basics.py          (사람별·항목별 최근 날짜의 값)
- ⑧ 결과 피드백     feedback.py       (결과 통보 + 평가의견, 참고 정보)
- 공통             common.py         (ID·출처, 문서 골라 읽기, 값 해석, 근거, 표 읽기, 최신값 채택, 문서 기준일, LLM 인용 확인)

공개 함수 (모듈의 공개 이름은 bidkit.card_builder에서 바로 쓸 수 있다)
- build_all_cards(store_dir, rules), save_all_cards(store_dir, builds): 모든 묶음을 한 번에
- build_performance_cards, build_certification_cards, build_figure_cards, build_curriculum_cards,
  build_staff_cards, build_bid_results: 묶음 하나씩
- llm_requests(store_dir, rules): 보낼 LLM 요청 전부 (연혁, B2 공고 요구 종류, A2 지난 제안서 정리)

LLM 결과는 저장된 것만 카드에 반영한다 (카드를 만들 때 LLM을 부르지 않는다). A2(proposals.py)의 결과는
코드 카드를 다 만든 뒤 실적·인증·수상·인적 정보 후보와 ⑥ 대응 사례로 합쳐진다 (같은 합치기 규칙).

확인할 것 (collect_todo, document_notes_todo): 자동 카드에서 사람이 원본 파일을 보고 확인할 점을 모은다 (읽기 전용 보고).

사람은 카드를 고치지 않는다. 원본 파일(자료 폴더)을 고친 뒤 env build를 다시 실행한다.
그래서 여기서는 무엇을 확인해야 하는지만 알려 준다.

종류는 카드 문제 문구의 앞부분(판단 불가, 해석 실패, 파일명 기준, 연결 안 됨, 사람 입력)과
여기서 더하는 것(읽지 못함, LLM 미실행, 문서 판정 메모)이다.
"""
from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

from ..config import Rules
from ..llm_client import LLMRequest
from ..reading.read_files import load_manifest
from ..schemas import (
    BidResult,
    CertificationCard,
    CurriculumCard,
    FigureCard,
    PerformanceCard,
    RequirementCard,
    SourcedValue,
    StaffCard,
)
from .basics import *  # noqa: F401,F403  (이 패키지의 공개 이름을 card_builder에서 바로 쓰게)
from .basics import build_curriculum_cards, build_figure_cards, build_staff_cards
from .certification import *  # noqa: F401,F403  (이 패키지의 공개 이름을 card_builder에서 바로 쓰게)
from .certification import CERTIFICATION_CARDS_FILE, build_certification_cards
from .common import *  # noqa: F401,F403  (이 패키지의 공개 이름을 card_builder에서 바로 쓰게)
from .common import (
    BID_RESULTS,
    CERTIFICATION,
    CURRICULA,
    FIGURES,
    PERFORMANCE,
    REQUIREMENTS,
    STAFF,
    CardBuild,
    load_cards,
    save_cards,
)
from .feedback import *  # noqa: F401,F403  (이 패키지의 공개 이름을 card_builder에서 바로 쓰게)
from .feedback import BID_RESULTS_FILE, build_bid_results
from .performance import *  # noqa: F401,F403  (이 패키지의 공개 이름을 card_builder에서 바로 쓰게)
from .performance import PERFORMANCE_CARDS_FILE, build_performance_cards
from .proposals import *  # noqa: F401,F403  (이 패키지의 공개 이름을 card_builder에서 바로 쓰게)
from .proposals import proposal_jobs, read_proposal_llm
from .requirements import *  # noqa: F401,F403  (이 패키지의 공개 이름을 card_builder에서 바로 쓰게)
from .requirements import REQUIREMENT_CARDS_FILE, build_requirement_cards

COLLECTION_FILES = {
    PERFORMANCE: PERFORMANCE_CARDS_FILE,
    CERTIFICATION: CERTIFICATION_CARDS_FILE,
    BID_RESULTS: BID_RESULTS_FILE,
    FIGURES: "figure_cards.jsonl",
    CURRICULA: "curriculum_cards.jsonl",
    STAFF: "staff_cards.jsonl",
    REQUIREMENTS: REQUIREMENT_CARDS_FILE,
}


# ---------------------------------------------------------------- 세 묶음을 한 번에

def build_code_cards(store_dir: Path | str, rules: Rules) -> dict[str, CardBuild]:
    """코드가 읽은 카드 (저장된 B2·연혁 LLM 결과는 반영, A2 결과는 반영하지 않음). A2가 보낼 절을 정하는 기준이다."""
    return {
        PERFORMANCE: build_performance_cards(store_dir, rules),
        CERTIFICATION: build_certification_cards(store_dir, rules),
        BID_RESULTS: build_bid_results(store_dir, rules),
        FIGURES: build_figure_cards(store_dir, rules),
        CURRICULA: build_curriculum_cards(store_dir, rules),
        STAFF: build_staff_cards(store_dir, rules),
        REQUIREMENTS: build_requirement_cards(store_dir, rules),
    }


def build_all_cards(store_dir: Path | str, rules: Rules) -> dict[str, CardBuild]:
    """모든 묶음의 카드: 코드가 읽은 카드에 저장된 A2(지난 제안서 정리) 결과를 같은 합치기 규칙으로 더한다."""
    builds = build_code_cards(store_dir, rules)
    llm = read_proposal_llm(store_dir, rules, builds)
    if llm.performance:
        builds[PERFORMANCE] = build_performance_cards(store_dir, rules, llm.performance)
    if llm.history:
        builds[CERTIFICATION] = build_certification_cards(store_dir, rules, llm.history)
    if llm.staff:
        builds[STAFF] = build_staff_cards(store_dir, rules, llm.staff)
    requirements = builds[REQUIREMENTS]
    builds[REQUIREMENTS] = requirements._replace(
        cards=requirements.cards + llm.responses,
        pending_llm=requirements.pending_llm + llm.pending,
        llm_problems=requirements.llm_problems + llm.problems,
    )
    return builds


def llm_requests(store_dir: Path | str, rules: Rules, tasks: set[str] | None = None) -> list[LLMRequest]:
    """보낼 LLM 요청들 (tasks를 주면 그 작업만: history, requirements, proposals). 저장된 것도 들어 있다."""
    requests: list[LLMRequest] = []
    if tasks is None or "history" in tasks:
        requests += history_requests(store_dir, rules)
    if tasks is None or "requirements" in tasks:
        requests += requirement_label_requests(store_dir, rules)
    if tasks is None or "proposals" in tasks:
        requests += [job.request for job in proposal_jobs(store_dir, rules, build_code_cards(store_dir, rules))]
    return requests


CARD_MODELS = {
    PERFORMANCE: PerformanceCard,
    CERTIFICATION: CertificationCard,
    BID_RESULTS: BidResult,
    FIGURES: FigureCard,
    CURRICULA: CurriculumCard,
    STAFF: StaffCard,
    REQUIREMENTS: RequirementCard,
}


def load_all_cards(store_dir: Path | str) -> dict[str, list]:
    """save_all_cards로 저장한 카드 묶음들 (묶음 이름 → 카드 목록). 실행 묶음들이 같이 읽기만 한다."""
    return {collection: load_cards(store_dir, COLLECTION_FILES[collection], model)
            for collection, model in CARD_MODELS.items()}


def save_all_cards(store_dir: Path | str, builds: dict[str, CardBuild]) -> None:
    """세 묶음의 자동 결과를 store에 jsonl로 저장한다 (다음 단계와 다른 도구가 읽을 수 있게)."""
    for collection, build in builds.items():
        save_cards(store_dir, COLLECTION_FILES[collection], build.cards)


DOCUMENTS = "문서"   # 카드가 아니라 문서 자체에 대한 확인할 것 (예: 증명 문서처럼 보이지만 원본 모양이 아님)


class TodoItem(NamedTuple):
    """사람이 확인할 것 하나."""
    category: str                  # 판단 불가, 해석 실패, 파일명 기준, 연결 안 됨, 사람 입력, 읽지 못함, LLM 미실행
    collection: str                # 카드 묶음 (실적, 인증·수상 …) 또는 문서
    target: str                    # 카드 ID 또는 문서 이름
    detail: str


def collect_todo(builds: dict[str, CardBuild]) -> list[TodoItem]:
    """자동 카드에서 확인할 것을 한곳에 모은다.

    - 읽지 못한 문서 (카드를 만들 값을 찾지 못함), LLM 작업을 아직 하지 않은 문서
    - 카드의 문제와 항목의 문제 (판단 불가, 해석 실패, 파일명 기준, 연결 안 됨, 사람 입력)
    """
    todo = []
    for collection, build in builds.items():
        for name in build.unread_names:
            todo.append(TodoItem("읽지 못함", collection, name, "카드를 만들 값을 찾지 못한 문서"))
        for name in build.pending_llm:
            todo.append(TodoItem("LLM 미실행", collection, name, "LLM 작업이 아직 실행되지 않음 (env plan으로 보기)"))
        for target, problem in build.llm_problems:
            todo.append(todo_from_problem(collection, target, problem))
        for card in build.cards:
            card_id = card.card_id
            for problem in card.problems:
                todo.append(todo_from_problem(collection, card_id, problem))
            for field in type(card).model_fields:
                value = getattr(card, field)
                if isinstance(value, SourcedValue) and value.problem:
                    todo.append(todo_from_problem(collection, card_id, value.problem, field))
    return todo


def todo_from_problem(collection: str, card_id: str, problem: str, field: str = "") -> TodoItem:
    """"종류: 설명" 모양의 문제 문구를 확인할 것 하나로 바꾼다."""
    category, _, detail = problem.partition(":")
    detail = detail.strip() or problem
    return TodoItem(category.strip(), collection, card_id, f"{field}: {detail}" if field else detail)


def document_notes_todo(store_dir: Path | str) -> list[TodoItem]:
    """파일 읽기의 문서 판정에서 남은 확인할 점 (예: 증명 문서처럼 보이지만 원본 모양이 아님)."""
    return [
        todo_from_problem(DOCUMENTS, entry.file.original_name, entry.file.classification_note)
        for entry in load_manifest(store_dir)
        if entry.file.classification_note
    ]
