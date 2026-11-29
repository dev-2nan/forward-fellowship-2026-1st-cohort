"""회사 정보 카드 만들기: 1단계 추출 결과(store/docs)를 읽어 근거가 붙은 카드를 카테고리별로 만든다.

입력 역할(폴더)과 문서 유형은 1단계에서 정해진다 (config.toml의 input_folders, proof_rules).
값마다 원래 블록의 위치와 글자를 근거로 붙이고, 원본 우선·최근 날짜 우선으로 값을 채택하며,
정할 수 없으면 판단 불가로 남겨 확인할 것(todo.py)에 올린다. 카드는 고치지 않는다 (사람은 원본 파일을 고친다).

카테고리 (CATEGORIES)와 모듈
- ①~④ 실적·수상   performance.py, certification.py
    근거 등급(Grade) = 출처 가운데 가장 강한 것: ① 원본 증빙 > ② 엑셀 정리 > ③ 지난 제안서 > ④ 기타 문서
- ⑤ 필수 정보       required_info.py  (회사명·직원 수 등은 기준일이 가장 최근인 값, 커리큘럼은 최신판 표시)
- ⑥ 진입 요구 조건  requirements.py   (샘플 공고의 요구, 지난 제안서의 대응 사례·요구 언급. 공고 구조 파서를 씀)
- ⑦ 인적 정보       staff.py          (사람별·항목별 최근 날짜의 값)
- ⑧ 결과 피드백     feedback.py       (결과 통보 + 평가의견, 참고 정보)
- 공통             common.py         (ID·출처, 문서 골라 읽기, 값 해석, 근거, 표 읽기, 최신값 채택, 문서 기준일, LLM 인용 확인)

공개 함수 (모듈의 공개 이름은 bidkit.card_builder에서 바로 쓸 수 있다)
- build_all_cards(store_dir, rules), save_all_cards(store_dir, builds): 모든 묶음을 한 번에
- build_performance_cards, build_certification_cards, build_figure_cards, build_curriculum_cards,
  build_staff_cards, build_bid_results: 묶음 하나씩
- run_history_llm(store_dir, rules, provider): 연혁 → 인증·수상 기록 (LLM, 결과는 store/llm에 저장)
- llm_requests(store_dir, rules): 보낼 LLM 요청 전부 (연혁, B2 공고 요구 종류, A2 지난 제안서 정리)

LLM 결과는 저장된 것만 카드에 반영한다 (카드를 만들 때 LLM을 부르지 않는다). A2(proposal_llm.py)의 결과는
코드 카드를 다 만든 뒤 실적·인증·수상·인적 정보 후보와 ⑥ 대응 사례로 합쳐진다 (같은 합치기 규칙).
"""
from __future__ import annotations

from pathlib import Path

from ..llm import LLMRequest
from ..rules import Rules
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
    save_cards,
)
from .feedback import *  # noqa: F401,F403  (이 패키지의 공개 이름을 card_builder에서 바로 쓰게)
from .feedback import BID_RESULTS_FILE, build_bid_results
from .performance import *  # noqa: F401,F403  (이 패키지의 공개 이름을 card_builder에서 바로 쓰게)
from .performance import PERFORMANCE_CARDS_FILE, build_performance_cards
from .proposal_llm import *  # noqa: F401,F403  (이 패키지의 공개 이름을 card_builder에서 바로 쓰게)
from .proposal_llm import proposal_jobs, read_proposal_llm
from .required_info import *  # noqa: F401,F403  (이 패키지의 공개 이름을 card_builder에서 바로 쓰게)
from .required_info import build_curriculum_cards, build_figure_cards
from .requirements import *  # noqa: F401,F403  (이 패키지의 공개 이름을 card_builder에서 바로 쓰게)
from .requirements import REQUIREMENT_CARDS_FILE, build_requirement_cards
from .staff import *  # noqa: F401,F403  (이 패키지의 공개 이름을 card_builder에서 바로 쓰게)
from .staff import build_staff_cards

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


def save_all_cards(store_dir: Path | str, builds: dict[str, CardBuild]) -> None:
    """세 묶음의 자동 결과를 store에 jsonl로 저장한다 (다음 단계와 다른 도구가 읽을 수 있게)."""
    for collection, build in builds.items():
        save_cards(store_dir, COLLECTION_FILES[collection], build.cards)
