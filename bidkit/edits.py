"""사람 편집 (2-C): 편집 기록을 쌓고, 자동 카드에 차례로 적용하고, 사람이 확인할 것을 모은다.

- 편집 기록은 data/edits.jsonl에 한 줄씩 쌓기만 한다(고치거나 지우지 않음). store와 달리 지우면 안 되는 자료다.
- 자동 카드는 store에서 언제든 다시 만들고, 편집을 그 위에 다시 적용한다. 그래서 자료가 갱신돼도 사람 판단이 남는다.
- 편집할 카드가 없어졌으면 "연결 끊김", 편집한 항목의 원본 값이 그 뒤에 바뀌었으면 "원본 바뀜"으로 알린다.

확인할 것(todo)의 종류는 카드의 문제 문구 앞부분(판단 불가, 해석 실패, 파일명 기준, 연결 안 됨)과
여기서 더하는 것(읽지 못함, 연결 끊김, 원본 바뀜, 편집 적용 실패)이다.

공개 함수
- load_edits(edits_path), append_edit(edits_path, edit)
- make_edit(...): 편집 하나를 검증해 만든다 (대상 카드·항목·값이 맞지 않으면 ValueError)
- apply_edits(builds, edits, rules): 자동 카드 + 편집 → 최종 카드와 편집 문제
- collect_todo(edited, builds, edit_problems): 확인할 것 목록
- load_current_cards(store_dir, edits_path, rules): 위를 한 번에
"""
from __future__ import annotations

import datetime
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

from .card_builder import (
    BID_RESULTS,
    CERTIFICATION,
    CURRICULA,
    FIGURES,
    HUMAN_INPUT_ITEM,
    KIND_CONFLICT,
    PERFORMANCE,
    STAFF,
    STAFF_FIELDS,
    UNCLASSIFIED_KIND,
    UNCLASSIFIED_KIND_PROBLEM,
    CardBuild,
    build_all_cards,
    display_value,
    keep_text,
    parse_amount,
    parse_count,
    parse_period,
    parse_single_date,
    parse_validity,
)
from .cards import (
    BidResult,
    CardSource,
    CertificationCard,
    CurriculumCard,
    EditAction,
    EditRecord,
    FigureCard,
    Grade,
    PerformanceCard,
    SourcedValue,
    StaffCard,
)
from .rules import Rules

DEFAULT_EDITS_PATH = Path("data") / "edits.jsonl"
Card = PerformanceCard | CertificationCard | BidResult | FigureCard | CurriculumCard | StaffCard
COLLECTION_MODELS: dict[str, type[Card]] = {
    PERFORMANCE: PerformanceCard,
    CERTIFICATION: CertificationCard,
    BID_RESULTS: BidResult,
    FIGURES: FigureCard,
    CURRICULA: CurriculumCard,
    STAFF: StaffCard,
}
PLAIN_FIELDS = {"kind", "project_key", "item", "name"}   # 근거가 붙은 값이 아니라 글자 그대로인 항목
# 사람이 이 항목을 정하면 사라지는 카드 문제 (항목 → 문제들). 예: 종류를 정하면 "종류를 정하지 못함"이 사라진다.
PROBLEMS_SOLVED_BY_FIELD = {
    "kind": {UNCLASSIFIED_KIND_PROBLEM, KIND_CONFLICT},
    "value": {HUMAN_INPUT_ITEM},
}


class FieldEdit(NamedTuple):
    """카드에 적용된 수정 하나: 어떤 항목이 무엇에서 무엇으로 바뀌었는지."""
    field: str
    original: str                  # 수정 전 값 (사람이 읽는 형태)
    new: str                       # 사람이 쓴 값
    edit: EditRecord


class EditedCard(NamedTuple):
    """편집을 적용한 카드 하나."""
    card: Card
    ignored: bool                  # 무시된 카드 (지우지 않고 숨김)
    notes: list[str]               # 메모 (작성자, 날짜 포함)
    field_edits: list[FieldEdit]   # 사람이 바꾼 항목들


class TodoItem(NamedTuple):
    """사람이 확인할 것 하나."""
    category: str                  # 판단 불가, 해석 실패, 파일명 기준, 연결 안 됨, 읽지 못함, 연결 끊김, 원본 바뀜, 편집 적용 실패
    collection: str                # 실적 / 인증·수상 / 과거 결과 / 회사 수치 / 커리큘럼 / 인력
    target: str                    # 카드 ID 또는 문서 이름
    detail: str


class CurrentCards(NamedTuple):
    """지금 상태: 편집을 적용한 카드들과 확인할 것."""
    edited: dict[str, dict[str, EditedCard]]   # 묶음 → 카드 ID → 편집을 적용한 카드
    todo: list[TodoItem]


# ---------------------------------------------------------------- 편집 기록 읽기·쓰기

def load_edits(edits_path: Path | str) -> list[EditRecord]:
    """편집 기록을 쌓인 순서대로 읽는다. 파일이 없으면 빈 목록."""
    edits_path = Path(edits_path)
    if not edits_path.exists():
        return []
    lines = edits_path.read_text(encoding="utf-8").splitlines()
    return [EditRecord.model_validate_json(line) for line in lines if line]


def append_edit(edits_path: Path | str, edit: EditRecord) -> None:
    """편집 하나를 기록 끝에 덧붙인다. 이미 있는 줄은 건드리지 않는다."""
    edits_path = Path(edits_path)
    edits_path.parent.mkdir(parents=True, exist_ok=True)
    with open(edits_path, "a", encoding="utf-8") as edits_file:
        edits_file.write(edit.model_dump_json(exclude_defaults=True) + "\n")


# ---------------------------------------------------------------- 항목 값 해석

def card_id_of(card: Card) -> str:
    """카드 ID (과거 결과는 result_id)."""
    return card.result_id if isinstance(card, BidResult) else card.card_id


def field_parsers(collection: str, rules: Rules) -> dict[str, Callable[[str], Any]]:
    """묶음마다 사람이 정할 수 있는 항목과, 사람이 쓴 글자를 그 항목 값으로 읽는 함수."""
    if collection == PERFORMANCE:
        return {
            "client": keep_text, "title": keep_text, "content": keep_text, "note": keep_text,
            "period": parse_period,
            "amount": lambda text: parse_amount(text, rules),
            "participants": parse_count,
        }
    if collection == CERTIFICATION:
        return {
            "kind": lambda text: text if text in rules.certification.kinds else None,
            "title": keep_text, "name": keep_text, "holder": keep_text, "scope": keep_text,
            "rank": keep_text, "issuer": keep_text,
            "first_certified": parse_single_date, "issued": parse_single_date,
            "validity": parse_validity,
        }
    if collection == BID_RESULTS:
        return {
            "project_key": keep_text, "subject": keep_text, "evaluation_result": keep_text,
            "notice_date": parse_single_date,
            "outcome": lambda text: text if text in rules.bid_results.outcome_keywords else None,
        }
    if collection == FIGURES:
        return {"item": keep_text, "value": keep_text, "as_of": parse_period}
    if collection == CURRICULA:
        return {"title": keep_text, "revised": parse_period}   # 회차는 원문 표를 고쳐서 바꾼다
    if collection == STAFF:
        return {"name": keep_text, **{field: keep_text for field in STAFF_FIELDS}}
    raise ValueError(f"알 수 없는 묶음: {collection} (실적, 인증·수상, 과거 결과, 회사 수치, 커리큘럼, 인력 가운데 하나)")


def parse_edit_value(collection: str, field: str, text: str, rules: Rules) -> Any:
    """사람이 쓴 글자를 항목 값으로 읽는다. 모르는 항목이거나 읽을 수 없으면 ValueError."""
    parsers = field_parsers(collection, rules)
    if field not in parsers:
        raise ValueError(f"{collection}에는 '{field}' 항목이 없음 (가능한 항목: {', '.join(parsers)})")
    value = parsers[field](text)
    if value is None or value == "":
        raise ValueError(f"'{field}' 항목 값으로 읽을 수 없음: {text}")
    return value


def field_display(card: Card, field: str) -> str:
    """카드 항목의 지금 값을 사람이 읽는 형태로. 빈칸이면 "(빈칸)"."""
    value = getattr(card, field)
    if isinstance(value, SourcedValue):
        return "(빈칸)" if value.value is None else display_value(value.value)
    return value or "(빈칸)"


# ---------------------------------------------------------------- 편집 만들기 (검증)

def make_edit(
    action: EditAction,
    collection: str,
    target_id: str,
    current: dict[str, dict[str, EditedCard]],
    rules: Rules,
    editor: str,
    field: str = "",
    value: str = "",
    values: dict[str, str] | None = None,
    reason: str = "",
) -> EditRecord:
    """편집 하나를 검증해 만든다. 저장은 하지 않는다(append_edit로 저장).

    기록되는 편집은 언제나 적용할 수 있는 것만 남도록, 여기서 대상 카드·항목·값을 미리 확인한다.
    - 추가: 항목 값이 모두 읽혀야 한다. 새 카드 ID를 만든다.
    - 그 밖: 대상 카드가 있어야 한다. 수정은 항목과 값이, 메모는 내용이 있어야 한다.
    """
    field_parsers(collection, rules)   # 묶음 이름 확인
    if action is EditAction.ADD:
        if not values:
            raise ValueError("추가할 카드의 항목 값이 없음")
        for added_field, text in values.items():
            parse_edit_value(collection, added_field, text, rules)
        target_id = "manual-" + uuid.uuid4().hex[:10]
    elif target_id not in current.get(collection, {}):
        raise ValueError(f"{collection}에 '{target_id}' 카드가 없음")

    original_value = ""
    if action is EditAction.SET:
        parse_edit_value(collection, field, value, rules)
        original_value = field_display(current[collection][target_id].card, field)
    if action is EditAction.NOTE and not value.strip():
        raise ValueError("메모 내용이 없음")

    return EditRecord(
        edit_id="edit-" + uuid.uuid4().hex[:12],
        action=action,
        collection=collection,
        target_id=target_id,
        field=field,
        value=value,
        values=values or {},
        original_value=original_value,
        reason=reason,
        editor=editor,
        edited_at=datetime.datetime.now().replace(microsecond=0),
    )


# ---------------------------------------------------------------- 편집 적용

def apply_edits(
    builds: dict[str, CardBuild], edits: list[EditRecord], rules: Rules
) -> tuple[dict[str, dict[str, EditedCard]], list[TodoItem]]:
    """자동 카드에 편집을 쌓인 순서대로 적용한다. 돌려주는 값: (묶음 → 카드 ID → 편집을 적용한 카드, 편집 문제).

    편집 문제: 대상 카드가 없어짐(연결 끊김), 편집 당시와 원본 값이 달라짐(원본 바뀜), 값을 더는 읽을 수 없음
    (편집 적용 실패, 예: 설정이 바뀜). 문제가 있는 편집은 건너뛰거나(끊김, 실패) 적용하되 알린다(원본 바뀜).
    """
    edited = {
        collection: {card_id_of(card): EditedCard(card, False, [], []) for card in build.cards}
        for collection, build in builds.items()
    }
    problems = []
    for edit in edits:
        cards = edited.setdefault(edit.collection, {})
        if edit.action is EditAction.ADD:
            try:
                cards[edit.target_id] = EditedCard(make_manual_card(edit, rules), False, [], [])
            except ValueError as error:
                problems.append(TodoItem("편집 적용 실패", edit.collection, edit.target_id, f"{error} (편집 {edit.edit_id})"))
            continue

        current = cards.get(edit.target_id)
        if current is None:
            detail = f"{edit.action} 편집의 대상 카드가 없음 (자료가 바뀌었을 수 있음, 편집 {edit.edit_id})"
            problems.append(TodoItem("연결 끊김", edit.collection, edit.target_id, detail))
            continue

        if edit.action is EditAction.SET:
            original = field_display(current.card, edit.field)
            try:
                card = set_field(current.card, edit, rules)
            except ValueError as error:
                problems.append(TodoItem("편집 적용 실패", edit.collection, edit.target_id, f"{error} (편집 {edit.edit_id})"))
                continue
            if edit.original_value and edit.original_value != original:
                detail = f"{edit.field}: 편집 당시 '{edit.original_value}' → 지금 원본 '{original}' (편집 {edit.edit_id})"
                problems.append(TodoItem("원본 바뀜", edit.collection, edit.target_id, detail))
            field_edit = FieldEdit(edit.field, original, edit.value, edit)
            cards[edit.target_id] = current._replace(card=card, field_edits=current.field_edits + [field_edit])
        elif edit.action is EditAction.NOTE:
            note = f"{edit.value} ({edit.editor}, {edit.edited_at:%Y-%m-%d})"
            cards[edit.target_id] = current._replace(notes=current.notes + [note])
        elif edit.action in (EditAction.IGNORE, EditAction.RESTORE):
            cards[edit.target_id] = current._replace(ignored=edit.action is EditAction.IGNORE)
    return edited, problems


def set_field(card: Card, edit: EditRecord, rules: Rules) -> Card:
    """카드의 항목 하나를 사람이 정한 값으로 바꾼다. 그 항목의 문제는 사라지고, 근거는 사람 편집이 된다.

    그 항목으로 풀리는 카드 문제도 사라진다 (예: 인증 종류를 정하면 "종류를 정하지 못함",
    회사 수치 값을 정하면 "사람 입력").
    """
    value = parse_edit_value(edit.collection, edit.field, edit.value, rules)
    solved = PROBLEMS_SOLVED_BY_FIELD.get(edit.field, set())
    update: dict[str, Any] = {
        edit.field: value if edit.field in PLAIN_FIELDS else SourcedValue(value=value),
        "problems": [problem for problem in card.problems if problem not in solved],
    }
    return card.model_copy(update=update)


def make_manual_card(edit: EditRecord, rules: Rules) -> Card:
    """추가 편집으로 사람이 만든 카드. 원본 증명 문서가 없으므로 미증명이고, 출처는 "사람 입력"이다."""
    fields: dict[str, Any] = {}
    for field, text in edit.values.items():
        value = parse_edit_value(edit.collection, field, text, rules)
        fields[field] = value if field in PLAIN_FIELDS else SourcedValue(value=value)
    source = CardSource(
        file_id="", original_name=f"사람 입력 ({edit.editor}, {edit.edited_at:%Y-%m-%d})", document_type="사람 입력",
    )
    if edit.collection == BID_RESULTS:
        return BidResult(result_id=edit.target_id, project_key=fields.pop("project_key", ""), sources=[source], **fields)
    if edit.collection == FIGURES:
        return FigureCard(card_id=edit.target_id, item=fields.pop("item", ""), sources=[source], **fields)
    if edit.collection == STAFF:
        return StaffCard(card_id=edit.target_id, name=fields.pop("name", ""), sources=[source], **fields)
    if edit.collection == CURRICULA:
        return CurriculumCard(card_id=edit.target_id, sources=[source], **fields)
    if edit.collection == CERTIFICATION:
        kind = fields.pop("kind", UNCLASSIFIED_KIND)
        return CertificationCard(card_id=edit.target_id, grade=Grade.UNPROVEN, kind=kind, sources=[source], **fields)
    return PerformanceCard(card_id=edit.target_id, grade=Grade.UNPROVEN, sources=[source], **fields)


# ---------------------------------------------------------------- 확인할 것

def collect_todo(
    edited: dict[str, dict[str, EditedCard]], builds: dict[str, CardBuild], edit_problems: list[TodoItem]
) -> list[TodoItem]:
    """사람이 확인할 것을 한곳에 모은다. 무시된 카드의 문제는 넣지 않는다.

    - 편집 문제 (연결 끊김, 원본 바뀜, 편집 적용 실패)
    - 읽지 못한 문서 (카드를 만들 값을 찾지 못함)
    - 카드의 문제와 항목의 문제 (판단 불가, 해석 실패, 파일명 기준, 연결 안 됨)
    """
    todo = list(edit_problems)
    for collection, build in builds.items():
        for name in build.unread_names:
            todo.append(TodoItem("읽지 못함", collection, name, "카드를 만들 값을 찾지 못한 문서"))
    for collection, cards in edited.items():
        for card_id, edited_card in cards.items():
            if edited_card.ignored:
                continue
            card = edited_card.card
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


def load_current_cards(store_dir: Path | str, edits_path: Path | str, rules: Rules) -> CurrentCards:
    """store에서 자동 카드를 만들고 편집을 적용해, 지금 상태와 확인할 것을 돌려준다."""
    builds = build_all_cards(store_dir, rules)
    edited, edit_problems = apply_edits(builds, load_edits(edits_path), rules)
    return CurrentCards(edited, collect_todo(edited, builds, edit_problems))
