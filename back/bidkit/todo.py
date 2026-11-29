"""확인할 것: 자동 카드에서 사람이 원본 파일을 보고 확인할 점을 모은다 (읽기 전용 보고).

사람은 카드를 고치지 않는다. 원본 파일(자료 폴더)을 고친 뒤 ingest와 cards build를 다시 실행한다.
그래서 여기서는 무엇을 확인해야 하는지만 알려 준다.

종류는 카드 문제 문구의 앞부분(판단 불가, 해석 실패, 파일명 기준, 연결 안 됨, 사람 입력)과
여기서 더하는 것(읽지 못함, LLM 미실행, 문서 판정 메모)이다.
"""
from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

from .card_builder import CardBuild
from .cards import SourcedValue
from .ingest import load_manifest

DOCUMENTS = "문서"   # 카드가 아니라 문서 자체에 대한 확인할 것 (예: 증명 문서처럼 보이지만 원본 모양이 아님)


class TodoItem(NamedTuple):
    """사람이 확인할 것 하나."""
    category: str                  # 판단 불가, 해석 실패, 파일명 기준, 연결 안 됨, 사람 입력, 읽지 못함, LLM 미실행
    collection: str                # 카드 묶음 (실적, 인증·수상 …) 또는 문서
    target: str                    # 카드 ID 또는 문서 이름
    detail: str


def card_id_of(card) -> str:
    """카드의 ID (과거 결과는 result_id, 나머지는 card_id)."""
    return getattr(card, "card_id", None) or card.result_id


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
            todo.append(TodoItem("LLM 미실행", collection, name, "LLM 작업이 아직 실행되지 않음 (cards llm --plan으로 보기)"))
        for target, problem in build.llm_problems:
            todo.append(todo_from_problem(collection, target, problem))
        for card in build.cards:
            card_id = card_id_of(card)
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
    """1단계 문서 판정에서 남은 확인할 점 (예: 증명 문서처럼 보이지만 원본 모양이 아님)."""
    return [
        todo_from_problem(DOCUMENTS, entry.file.original_name, entry.file.classification_note)
        for entry in load_manifest(store_dir)
        if entry.file.classification_note
    ]
