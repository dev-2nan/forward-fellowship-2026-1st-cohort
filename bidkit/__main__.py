"""명령줄 진입점.

사용법
  python -m bidkit ingest --source <자료 폴더> [--store store] [--config config.toml]
  python -m bidkit cards build                 자동 카드를 만들어 store에 저장하고 합계·확인할 것 수를 보여 줌
  python -m bidkit cards list [--collection 실적] [--all]
  python -m bidkit cards show <카드 ID>
  python -m bidkit cards todo                  사람이 확인할 것 (판단 불가, 해석 실패, 파일명 기준 등)
  python -m bidkit cards set <카드 ID> <항목> <값> --reason "..."
  python -m bidkit cards note <카드 ID> <메모>
  python -m bidkit cards ignore <카드 ID> --reason "..."
  python -m bidkit cards restore <카드 ID>
  python -m bidkit cards add <묶음> 항목=값 [항목=값 ...] --reason "..."
cards 명령은 모두 --store, --edits(편집 기록, 기본 data/edits.jsonl), --config를 받는다.
화면은 밖으로 나가는 지점이므로 근거 인용의 개인정보는 가려서 보여 준다.
"""
from __future__ import annotations

import functools
import getpass
import sys
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import click

from .card_builder import (
    BID_RESULTS,
    CERTIFICATION,
    CURRICULA,
    FIGURES,
    PERFORMANCE,
    STAFF,
    build_all_cards,
    display_value,
    proof_document_types,
    save_all_cards,
)
from .cards import EditAction, Evidence, Grade, SourcedValue
from .edits import (
    DEFAULT_EDITS_PATH,
    CurrentCards,
    EditedCard,
    append_edit,
    card_id_of,
    load_current_cards,
    make_edit,
)
from .ingest import ingest
from .records import Location
from .rules import DEFAULT_CONFIG_PATH, Rules, load_rules, mask_text


@click.group()
def cli() -> None:
    """bidkit: 정부사업 제안 업무 지원."""


@cli.command("ingest")
@click.option("--source", required=True, type=click.Path(exists=True, file_okay=False, path_type=Path),
              help="자료 폴더 (읽기만 함)")
@click.option("--store", default="store", show_default=True, type=click.Path(file_okay=False, path_type=Path),
              help="결과 폴더")
@click.option("--config", default=DEFAULT_CONFIG_PATH, show_default=True,
              type=click.Path(exists=True, dir_okay=False, path_type=Path), help="규칙 설정 파일")
def ingest_command(source: Path, store: Path, config: Path) -> None:
    """자료 폴더를 수집·추출해 store에 저장하고, 파일별 결과와 합계를 출력한다."""
    entries = ingest(source, store, load_rules(config))
    for entry in entries:
        personal_info = f"  개인정보 {entry.personal_info_count}곳" if entry.personal_info_count else ""
        line = (
            f"[{entry.status}] {entry.file.file_format:5} {entry.file.document_type:8} "
            f"{entry.file.original_name}  {entry.reason}{personal_info}"
        )
        click.echo(line.rstrip())

    count_by_status = Counter(str(entry.status) for entry in entries)
    summary = ", ".join(f"{status} {count}" for status, count in count_by_status.items())
    click.echo(f"\n총 {len(entries)}개: {summary}")


# ================================================================ cards: 카드 만들기·보기·편집

class CardContext:
    """cards 명령들이 같이 쓰는 경로와 규칙."""

    def __init__(self, store: Path, edits: Path, config: Path) -> None:
        """경로를 받고 규칙을 읽는다."""
        self.store = store
        self.edits = edits
        self.rules: Rules = load_rules(config)

    def current(self) -> CurrentCards:
        """store의 자동 카드에 편집을 적용한 지금 상태."""
        if not (self.store / "manifest.jsonl").exists():
            raise click.ClickException(f"store가 비어 있음: {self.store} (먼저 ingest를 실행)")
        return load_current_cards(self.store, self.edits, self.rules)


@cli.group("cards")
@click.option("--store", default="store", show_default=True, type=click.Path(file_okay=False, path_type=Path),
              help="1단계 결과 폴더")
@click.option("--edits", default=DEFAULT_EDITS_PATH, show_default=True, type=click.Path(dir_okay=False, path_type=Path),
              help="사람 편집 기록 (store와 달리 지우면 안 됨)")
@click.option("--config", default=DEFAULT_CONFIG_PATH, show_default=True,
              type=click.Path(exists=True, dir_okay=False, path_type=Path), help="규칙 설정 파일")
@click.pass_context
def cards_group(context: click.Context, store: Path, edits: Path, config: Path) -> None:
    """카드(실적, 인증·수상, 회사 수치, 인력, 커리큘럼, 과거 결과)를 만들고 보고 편집한다."""
    context.obj = CardContext(store, edits, config)


def find_card(current: CurrentCards, card_id: str) -> tuple[str, EditedCard]:
    """카드 ID로 묶음과 카드를 찾는다. 없으면 명령 오류."""
    for collection, cards in current.edited.items():
        if card_id in cards:
            return collection, cards[card_id]
    raise click.ClickException(f"카드가 없음: {card_id} (cards list로 ID 확인)")


def record_edit(context: CardContext, action: EditAction, card_id: str, **edit_values) -> None:
    """편집 하나를 검증해 기록에 덧붙이고 결과를 알린다. 검증에 실패하면 기록하지 않는다."""
    current = context.current()
    collection = edit_values.pop("collection", None) or find_card(current, card_id)[0]
    try:
        edit = make_edit(action, collection, card_id, current.edited, context.rules, getpass.getuser(), **edit_values)
    except ValueError as error:
        raise click.ClickException(str(error)) from error
    append_edit(context.edits, edit)
    click.echo(f"기록함: {action} {collection} {edit.target_id} {edit.field} ({edit.edit_id})".replace("  ", " "))


# ---------------------------------------------------------------- 보기

COLLECTION_ORDER = [PERFORMANCE, CERTIFICATION, FIGURES, STAFF, CURRICULA, BID_RESULTS]


def value_text(value: SourcedValue, blank: str = "-") -> str:
    """근거가 붙은 값을 화면용 글자로. 빈칸이면 blank.

    글자 값은 근거 인용과 같은 글자이므로, 근거에 개인정보 표시가 있으면 같은 자리를 가린다.
    """
    if value.value is None:
        return blank
    if isinstance(value.value, str):
        for evidence in value.evidence:
            if evidence.quote == value.value and evidence.personal_info:
                return mask_text(evidence.quote, evidence.personal_info)
    return display_value(value.value)


def source_types(evidence_list: list[Evidence]) -> list[str]:
    """근거들의 문서 유형 (처음 나온 순서, 겹치지 않게)."""
    return list(dict.fromkeys(evidence.document_type for evidence in evidence_list if evidence.document_type))


def card_source_types(card) -> str:
    """카드에 합쳐진 출처들의 문서 유형. 예: "실적증명서, 실적 정리, 지난 제안서"."""
    return ", ".join(dict.fromkeys(source.document_type for source in card.sources))


def card_summary(collection: str, edited_card: EditedCard) -> str:
    """목록에 보여 줄 한 줄 요약. 실적·인증은 출처 문서 유형도 붙인다 (예: 지난 제안서에만 있는 실적이 보이게)."""
    card = edited_card.card
    if collection == PERFORMANCE:
        parts = [card.grade, value_text(card.client), value_text(card.title), value_text(card.period), value_text(card.amount),
                 f"출처: {card_source_types(card)}"]
    elif collection == CERTIFICATION:
        name = card.name if card.name.value is not None else card.title
        parts = [card.grade, card.kind, value_text(name), value_text(card.validity), f"출처: {card_source_types(card)}"]
    elif collection == FIGURES:
        parts = [card.item, value_text(card.value), f"기준 {value_text(card.as_of)}"]
    elif collection == STAFF:
        role = card.position if card.position.value is not None else card.affiliation
        parts = [card.name, value_text(role), f"출처: {card_source_types(card)}"]
    elif collection == CURRICULA:
        hours = "-" if card.total_hours is None else f"{card.total_hours:g}시간"
        parts = ["최신판" if card.is_latest else "이전 판", value_text(card.title), f"개정 {value_text(card.revised)}",
                 f"{len(card.sessions)}회차", hours, card.sources[0].original_name]
    else:
        parts = [value_text(card.outcome), value_text(card.notice_date), value_text(card.subject)]
    return " | ".join(str(part) for part in parts)


def format_location(location: Location) -> str:
    """위치를 사람이 읽는 형태로. 예: "시트 기업 B2", "1쪽 표 0 (1, 1)", "3줄"."""
    parts = []
    if location.sheet is not None:
        parts.append(f"시트 {location.sheet} {location.cell or ''}".strip())
    if location.page is not None:
        parts.append(f"{location.page}쪽")
    if location.section is not None:
        parts.append(f"구역 {location.section}")
    if location.paragraph is not None:
        parts.append(f"문단 {location.paragraph}")
    if location.table is not None:
        parts.append(f"표 {location.table} ({location.row}, {location.column})")
    if location.line is not None:
        parts.append(f"{location.line}줄")
    return " ".join(parts)


def evidence_text(evidence: Evidence) -> str:
    """근거 하나: [문서 유형] 원문 인용(개인정보는 가림)과 파일·위치."""
    quote = mask_text(evidence.quote, evidence.personal_info)
    document_type = f"[{evidence.document_type}] " if evidence.document_type else ""
    return f'{document_type}"{quote}" — {evidence.original_name} {format_location(evidence.location)}'


@cards_group.command("build")
@click.pass_obj
def build_command(context: CardContext) -> None:
    """자동 카드를 만들어 store에 저장하고, 묶음별 개수와 확인할 것 수를 보여 준다."""
    builds = build_all_cards(context.store, context.rules)
    save_all_cards(context.store, builds)
    current = context.current()
    for collection in COLLECTION_ORDER:
        cards = current.edited[collection].values()
        ignored = sum(card.ignored for card in cards)
        click.echo(f"{collection}: {len(cards)}개" + (f" (무시 {ignored})" if ignored else ""))
    click.echo(f"확인할 것: {len(current.todo)}건 (cards todo로 보기)")


@cards_group.command("list")
@click.option("--collection", type=click.Choice(COLLECTION_ORDER), help="한 묶음만 보기")
@click.option("--all", "show_all", is_flag=True, help="무시된 카드도 보기")
@click.pass_obj
def list_command(context: CardContext, collection: str | None, show_all: bool) -> None:
    """카드 목록을 한 줄씩 보여 준다. 무시된 카드는 --all일 때만 보인다."""
    current = context.current()
    problem_count = Counter(item.target for item in current.todo)
    for name in [collection] if collection else COLLECTION_ORDER:
        click.echo(f"\n[{name}]")
        for card_id, edited_card in current.edited[name].items():
            if edited_card.ignored and not show_all:
                continue
            marks = []
            if edited_card.ignored:
                marks.append("무시")
            if edited_card.field_edits:
                marks.append(f"사람 수정 {len(edited_card.field_edits)}")
            if edited_card.notes:
                marks.append(f"메모 {len(edited_card.notes)}")
            if problem_count[card_id]:
                marks.append(f"확인 {problem_count[card_id]}")
            suffix = f"  ({', '.join(marks)})" if marks else ""
            click.echo(f"  {card_id}  {card_summary(name, edited_card)}{suffix}")


@cards_group.command("show")
@click.argument("card_id")
@click.pass_obj
def show_command(context: CardContext, card_id: str) -> None:
    """카드 하나의 항목별 값과 근거, 차이, 확인할 것, 메모, 사람 수정을 보여 준다."""
    current = context.current()
    collection, edited_card = find_card(current, card_id)
    card = edited_card.card
    status = " (무시됨)" if edited_card.ignored else ""
    click.echo(f"{collection} {card_id_of(card)}{status}")
    edited_fields = {field_edit.field for field_edit in edited_card.field_edits}
    proof_types = proof_document_types(context.rules, collection)
    for field in type(card).model_fields:
        value = getattr(card, field)
        if isinstance(value, SourcedValue):
            types = source_types(value.evidence)
            label = f"  [{', '.join(types)}]" if types else ""
            if field in edited_fields:
                label += "  ← 사람 수정"
            elif getattr(card, "grade", None) == Grade.PROVEN and types and not proof_types & set(types):
                label += "  ← 증명서에 없는 값"
            click.echo(f"  {field}: {value_text(value, blank='(빈칸)')}{label}")
            for evidence in value.evidence:
                click.echo(f"      근거 {evidence_text(evidence)}")
        elif field in ("grade", "kind", "project_key", "item", "name", "is_latest", "total_hours"):
            click.echo(f"  {field}: {value}")
    for session in getattr(card, "sessions", []):
        click.echo(f"  회차 {session.number}: {value_text(session.topic)} ({value_text(session.hours)}시간) — {value_text(session.content)}")
    for difference in getattr(card, "differences", []):
        click.echo(f"  차이 [{difference.kind}] {difference.field}: {difference.other_value}")
        for evidence in difference.evidence:
            click.echo(f"      근거 {evidence_text(evidence)}")
    for opinion in getattr(card, "opinions", []):
        click.echo(f"  의견 {opinion.item}: {value_text(opinion.opinion)}")
    for item in current.todo:
        if item.target == card_id:
            click.echo(f"  확인 [{item.category}] {item.detail}")
    for note in edited_card.notes:
        click.echo(f"  메모 {note}")
    for field_edit in edited_card.field_edits:
        edit = field_edit.edit
        click.echo(
            f"  수정 {field_edit.field}: {field_edit.original} → {field_edit.new} "
            f"({edit.editor}, {edit.edited_at:%Y-%m-%d}, 이유: {edit.reason or '-'})"
        )
    for source in card.sources:
        location = f" {format_location(source.location)}" if source.location else ""
        as_of = f" (기준 {display_value(source.as_of)})" if source.as_of else ""
        click.echo(f"  출처 {source.document_type}: {source.original_name}{location}{as_of}")


@cards_group.command("todo")
@click.pass_obj
def todo_command(context: CardContext) -> None:
    """사람이 확인할 것을 종류별로 모아 보여 준다. 없으면 없다고 알린다."""
    todo = context.current().todo
    if not todo:
        click.echo("확인할 것 없음")
        return
    for category, count in Counter(item.category for item in todo).items():
        click.echo(f"\n[{category}] {count}건")
        for item in todo:
            if item.category == category:
                click.echo(f"  {item.collection} {item.target}: {item.detail}")


# ---------------------------------------------------------------- 편집

def editing_command(function: Callable) -> Callable:
    """편집 명령 공통: --reason 옵션과 CardContext를 붙인다."""
    @click.option("--reason", default="", help="편집 이유 (기록에 남음)")
    @click.pass_obj
    @functools.wraps(function)
    def wrapper(*args, **kwargs):
        """편집 명령을 실행한다."""
        return function(*args, **kwargs)
    return wrapper


@cards_group.command("set")
@click.argument("card_id")
@click.argument("field")
@click.argument("value")
@editing_command
def set_command(context: CardContext, card_id: str, field: str, value: str, reason: str) -> None:
    """카드 항목 하나의 값을 정한다 (예: cards set result-… outcome 탈락)."""
    record_edit(context, EditAction.SET, card_id, field=field, value=value, reason=reason)


@cards_group.command("note")
@click.argument("card_id")
@click.argument("text")
@editing_command
def note_command(context: CardContext, card_id: str, text: str, reason: str) -> None:
    """카드에 메모를 붙인다 (예: 갱신은 담당자 확인, 갱신 인증서 원본 미확보)."""
    record_edit(context, EditAction.NOTE, card_id, value=text, reason=reason)


@cards_group.command("ignore")
@click.argument("card_id")
@editing_command
def ignore_command(context: CardContext, card_id: str, reason: str) -> None:
    """카드를 쓰지 않는다. 지우지 않고 숨기며, restore로 되살릴 수 있다."""
    record_edit(context, EditAction.IGNORE, card_id, reason=reason)


@cards_group.command("restore")
@click.argument("card_id")
@editing_command
def restore_command(context: CardContext, card_id: str, reason: str) -> None:
    """무시한 카드를 되살린다."""
    record_edit(context, EditAction.RESTORE, card_id, reason=reason)


@cards_group.command("add")
@click.argument("collection", type=click.Choice(COLLECTION_ORDER))
@click.argument("field_values", nargs=-1, required=True)
@editing_command
def add_command(context: CardContext, collection: str, field_values: tuple[str, ...], reason: str) -> None:
    """자료에 없는 카드를 만든다. 값은 항목=값 모양으로 준다 (예: title="SW 해커톤 운영" period=2024)."""
    values = {}
    for field_value in field_values:
        field, separator, value = field_value.partition("=")
        if not separator:
            raise click.ClickException(f"항목=값 모양이 아님: {field_value}")
        values[field.strip()] = value.strip()
    record_edit(context, EditAction.ADD, "", collection=collection, values=values, reason=reason)


def main() -> None:
    """콘솔 출력을 UTF-8로 맞춘 뒤 명령을 실행한다 (Windows에서 한글 파일명이 깨지지 않게)."""
    sys.stdout.reconfigure(encoding="utf-8")
    cli()


if __name__ == "__main__":
    main()
