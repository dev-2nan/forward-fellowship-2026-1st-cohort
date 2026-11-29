"""명령줄 진입점.

사용법
  python -m bidkit ingest --source <자료 폴더> [--store store] [--config config.toml]
  python -m bidkit cards build                 자동 카드를 만들어 store에 저장하고 합계·확인할 것 수를 보여 줌
  python -m bidkit cards list [--category 실적·수상]
  python -m bidkit cards show <카드 ID>
  python -m bidkit cards todo                  사람이 원본 파일에서 확인할 것 (판단 불가, 해석 실패, 파일명 기준 등)
  python -m bidkit cards coverage [파일] [--missing]   지난 제안서의 절마다 어느 카드가 읽었는지 (읽지 못한 절 표시)
  python -m bidkit cards llm [--plan] [--task …]   LLM 작업 (B2 공고 요구 종류, A2 지난 제안서 정리, 연혁). --plan은 보낼 것만 보여 줌
  python -m bidkit notice outline <파일 이름 일부>      공고·제안서의 항목 나무 ({숫자 조건}, <요구 후보>)
  python -m bidkit notice conditions <파일 이름 일부>   숫자 조건이 있는 항목만, 경로와 함께
  python -m bidkit notice pairs <파일 이름 일부>        지난 제안서의 요구 → 대응 짝
  python -m bidkit notice removed <파일 이름 일부>      항목 나무에 넣지 않은 잡음 줄 (쪽 번호, 목차, 머리말 …)과 이유
  python -m bidkit notice groups [--role 샘플|검토]      공고 묶음과 묶음마다 읽는 문서 (같은 공고의 다른 형식은 하나만)
cards·notice 명령은 모두 --store, --config를 받는다.
카드는 고치지 않는다. 확인할 것은 원본 파일을 고친 뒤 ingest와 cards build를 다시 실행해 반영한다.
화면은 밖으로 나가는 지점이므로 근거 인용의 개인정보는 가려서 보여 준다.
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import click

from .blocks import mask_text
from .card_builder import (
    CATEGORIES,
    CERTIFICATION,
    CURRICULA,
    FIGURES,
    PERFORMANCE,
    REQUIREMENTS,
    STAFF,
    CardBuild,
    build_all_cards,
    display_value,
    llm_requests,
    proof_document_types,
    save_all_cards,
)
from .cards import Evidence, Grade, SourcedValue
from .coverage import proposal_coverage
from .groups import notice_groups
from .ingest import ingest, load_document, load_manifest
from .llm import is_cached, make_provider, run_requests
from .outline import (
    Outline,
    OutlineNode,
    display_condition,
    read_outline,
    render_outline,
    requirement_pairs,
)
from .records import Location, ManifestEntry, Status
from .rules import DEFAULT_CONFIG_PATH, TARGET_NOTICE, Rules, load_rules
from .todo import TodoItem, card_id_of, collect_todo, document_notes_todo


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


# ================================================================ cards: 카드 만들기·보기

class CardContext:
    """cards 명령들이 같이 쓰는 경로와 규칙."""

    def __init__(self, store: Path, config: Path) -> None:
        """경로를 받고 규칙을 읽는다."""
        self.store = store
        self.rules: Rules = load_rules(config)

    def builds(self) -> dict[str, CardBuild]:
        """store에서 자동 카드를 만든다 (묶음 → 만든 결과)."""
        if not (self.store / "manifest.jsonl").exists():
            raise click.ClickException(f"store가 비어 있음: {self.store} (먼저 ingest를 실행)")
        return build_all_cards(self.store, self.rules)

    def todo(self, builds: dict[str, CardBuild]) -> list[TodoItem]:
        """확인할 것: 문서 판정 메모와 카드의 문제."""
        return document_notes_todo(self.store) + collect_todo(builds)


def find_processed_entry(store: Path, file_name: str) -> ManifestEntry:
    """원본 이름에 file_name이 든 처리된 문서 하나 (notice 명령). 없거나 여럿이면 오류."""
    if not (store / "manifest.jsonl").exists():
        raise click.ClickException(f"store가 비어 있음: {store} (먼저 ingest를 실행)")
    matches = [entry for entry in load_manifest(store)
               if entry.status is Status.PROCESSED and file_name in entry.file.original_name]
    if len(matches) != 1:
        found = ", ".join(entry.file.original_name for entry in matches) or "없음"
        raise click.ClickException(f"'{file_name}'에 맞는 문서가 하나가 아님: {found}")
    return matches[0]


@cli.group("cards")
@click.option("--store", default="store", show_default=True, type=click.Path(file_okay=False, path_type=Path),
              help="1단계 결과 폴더")
@click.option("--config", default=DEFAULT_CONFIG_PATH, show_default=True,
              type=click.Path(exists=True, dir_okay=False, path_type=Path), help="규칙 설정 파일")
@click.pass_context
def cards_group(context: click.Context, store: Path, config: Path) -> None:
    """회사 정보 카드(실적·수상, 필수 정보, 진입 요구 조건, 인적 정보, 결과 피드백)를 만들고 본다."""
    context.obj = CardContext(store, config)


def category_of(collection: str) -> str:
    """카드 묶음이 속한 회사 정보 카테고리."""
    return next(category for category, collections in CATEGORIES.items() if collection in collections)


def find_card(builds: dict[str, CardBuild], card_id: str):
    """카드 ID로 묶음과 카드를 찾는다. 없으면 명령 오류."""
    for collection, build in builds.items():
        for card in build.cards:
            if card_id_of(card) == card_id:
                return collection, card
    raise click.ClickException(f"카드가 없음: {card_id} (cards list로 ID 확인)")


# ---------------------------------------------------------------- 보기

COLLECTION_ORDER = [collection for collections in CATEGORIES.values() for collection in collections]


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


def card_summary(collection: str, card) -> str:
    """목록에 보여 줄 한 줄 요약. 실적·인증은 출처 문서 유형도 붙인다 (예: 지난 제안서에만 있는 실적이 보이게)."""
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
    elif collection == REQUIREMENTS:
        conditions = ", ".join(display_condition(condition) for condition in card.conditions)
        parts = [card.kind, value_text(card.category, blank="종류 없음"), ",".join(card.subjects) or "-",
                 value_text(card.requirement)[:60] + (f" {{{conditions}}}" if conditions else ""),
                 card.sources[0].original_name.split("/")[-1]]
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
    builds = context.builds()
    save_all_cards(context.store, builds)
    for category, collections in CATEGORIES.items():
        parts = [f"{collection} {len(builds[collection].cards)}개" for collection in collections]
        click.echo(f"{category}: {', '.join(parts) or '아직 없음'}")
    click.echo(f"확인할 것: {len(context.todo(builds))}건 (cards todo로 보기)")


@cards_group.command("list")
@click.option("--category", type=click.Choice(list(CATEGORIES)), help="한 카테고리만 보기")
@click.pass_obj
def list_command(context: CardContext, category: str | None) -> None:
    """카드 목록을 카테고리·묶음별로 한 줄씩 보여 준다. 확인할 것이 있는 카드에는 그 수를 붙인다."""
    builds = context.builds()
    problem_count = Counter(item.target for item in context.todo(builds))
    collections = CATEGORIES[category] if category else COLLECTION_ORDER
    for name in collections:
        click.echo(f"\n[{category_of(name)} > {name}]")
        for card in builds[name].cards:
            card_id = card_id_of(card)
            suffix = f"  (확인 {problem_count[card_id]})" if problem_count[card_id] else ""
            click.echo(f"  {card_id}  {card_summary(name, card)}{suffix}")


@cards_group.command("show")
@click.argument("card_id")
@click.pass_obj
def show_command(context: CardContext, card_id: str) -> None:
    """카드 하나의 항목별 값과 근거, 차이, 확인할 것을 보여 준다."""
    builds = context.builds()
    collection, card = find_card(builds, card_id)
    click.echo(f"{collection} {card_id_of(card)}")
    proof_types = proof_document_types(context.rules, collection)
    for field in type(card).model_fields:
        value = getattr(card, field)
        if isinstance(value, SourcedValue):
            types = source_types(value.evidence)
            label = f"  [{', '.join(types)}]" if types else ""
            if getattr(card, "grade", None) == Grade.ORIGINAL and types and not proof_types & set(types):
                label += "  ← 증명서에 없는 값"
            click.echo(f"  {field}: {value_text(value, blank='(빈칸)')}{label}")
            for evidence in value.evidence:
                click.echo(f"      근거 {evidence_text(evidence)}")
        elif field in ("grade", "kind", "group", "project_key", "item", "name", "is_latest", "total_hours"):
            click.echo(f"  {field}: {value}")
        elif field in ("subjects", "path") and value:
            click.echo(f"  {field}: {(' > ' if field == 'path' else ', ').join(value)}")
    for condition in getattr(card, "conditions", []):
        click.echo(f"  조건 {display_condition(condition)}  (\"{condition.quote}\")")
    for session in getattr(card, "sessions", []):
        click.echo(f"  회차 {session.number}: {value_text(session.topic)} ({value_text(session.hours)}시간) — {value_text(session.content)}")
    for difference in getattr(card, "differences", []):
        click.echo(f"  차이 [{difference.kind}] {difference.field}: {difference.other_value}")
        for evidence in difference.evidence:
            click.echo(f"      근거 {evidence_text(evidence)}")
    for opinion in getattr(card, "opinions", []):
        click.echo(f"  의견 {opinion.item}: {value_text(opinion.opinion)}")
    for item in context.todo(builds):
        if item.target == card_id:
            click.echo(f"  확인 [{item.category}] {item.detail}")
    for source in card.sources:
        location = f" {format_location(source.location)}" if source.location else ""
        as_of = f" (기준 {display_value(source.as_of)})" if source.as_of else ""
        click.echo(f"  출처 {source.document_type}: {source.original_name}{location}{as_of}")


@cards_group.command("todo")
@click.pass_obj
def todo_command(context: CardContext) -> None:
    """사람이 원본 파일에서 확인할 것을 종류별로 모아 보여 준다. 없으면 없다고 알린다."""
    todo = context.todo(context.builds())
    if not todo:
        click.echo("확인할 것 없음")
        return
    for category, count in Counter(item.category for item in todo).items():
        click.echo(f"\n[{category}] {count}건")
        for item in todo:
            if item.category == category:
                click.echo(f"  {item.collection} {item.target}: {item.detail}")


@cards_group.command("coverage")
@click.argument("file_name", required=False)
@click.option("--missing", "missing_only", is_flag=True, help="절 이름으로 기대한 카드 묶음이 읽지 못한 절만")
@click.pass_obj
def coverage_command(context: CardContext, file_name: str | None, missing_only: bool) -> None:
    """지난 제안서의 절마다 어느 카드 묶음이 읽었는지 (읽힘 보고서). FILE_NAME을 주면 그 제안서만."""
    reports = proposal_coverage(context.store, context.rules, context.builds())
    if file_name:
        reports = [report for report in reports if file_name in report.original_name]
    if not reports:
        click.echo("지난 제안서 없음")
    for report in reports:
        share = report.used_blocks / report.blocks if report.blocks else 0
        click.echo(f"\n[{report.original_name}] 블록 {report.blocks}개 중 카드 근거 {report.used_blocks}개 ({share:.0%})")
        for section in report.sections:
            if missing_only and not section.missing:
                continue
            used = ", ".join(f"{name} {count}" for name, count in section.used_by.most_common()) or "아무도 안 읽음"
            missing = f"  ← 읽지 못함 (기대: {', '.join(section.missing)})" if section.missing else ""
            click.echo(f"  {section.blocks:4}  {section.section}  — {used}{missing}")


LLM_TASK_NAMES = {"history": "연혁 → 인증·수상", "requirements": "B2 공고 요구 종류", "proposals": "A2 지난 제안서 정리"}


@cards_group.command("llm")
@click.option("--plan", "plan_only", is_flag=True, help="부르지 않고 무엇을 보낼지만 보여 줌 (작업별 호출 수, 글자 수, 모델)")
@click.option("--task", "task_names", multiple=True, type=click.Choice(list(LLM_TASK_NAMES)),
              help="이 작업만 (여러 번 줄 수 있음). 주지 않으면 전부")
@click.pass_obj
def llm_command(context: CardContext, plan_only: bool, task_names: tuple[str, ...]) -> None:
    """LLM 작업: 연혁(고를 때만), B2(공고 요구 종류), A2(지난 제안서 정리). 결과는 store/llm에 저장하고 다시 쓴다.

    이미 저장된 요청은 다시 부르지 않는다. 보내는 글자는 개인정보를 가린 것이고, 대외비 문서는 store에 없다.
    제공자는 config의 llm.provider (api: Claude API, claude_code: 이 컴퓨터의 claude -p), 모델은 llm.models.
    실행한 뒤 cards build로 결과를 카드에 반영한다.
    """
    if not (context.store / "manifest.jsonl").exists():
        raise click.ClickException(f"store가 비어 있음: {context.store} (먼저 ingest를 실행)")
    requests = llm_requests(context.store, context.rules, set(task_names) or None)
    settings = context.rules.llm
    click.echo(f"제공자: {settings.provider}")
    for task, name in LLM_TASK_NAMES.items():
        mine = [request for request in requests if request.task == task]
        if not mine:
            continue
        waiting = [request for request in mine if not is_cached(context.store, request)]
        characters = sum(len(request.instruction) + len(request.text) for request in waiting)
        click.echo(f"  {name} ({settings.models[task]}): 요청 {len(mine)}개 중 보낼 것 {len(waiting)}개, 약 {characters:,}자")
        for request in waiting:
            click.echo(f"    - {request.target} ({len(request.text):,}자)")
    if plan_only:
        return
    try:
        done, refused = run_requests(context.store, requests, lambda task: make_provider(context.rules, task))
    except Exception as error:   # 패키지·키·네트워크·명령 문제를 명령 오류로 알린다
        raise click.ClickException(f"LLM 작업 실패: {error}") from error
    click.echo(f"새로 처리 {len(done)}개, 거절 {len(refused)}개 (cards build로 카드에 반영)")
    for name in refused:
        click.echo(f"  거절됨: {name}")


# ================================================================ notice: 공고·제안서 구조 보기

class NoticeContext:
    """notice 명령들이 같이 쓰는 경로와 규칙."""

    def __init__(self, store: Path, config: Path) -> None:
        """경로를 받고 규칙을 읽는다."""
        self.store = store
        self.rules: Rules = load_rules(config)

    def read(self, file_name: str) -> Outline:
        """원본 이름에 file_name이 든 처리된 문서 하나의 항목 나무와 뺀 잡음 줄."""
        entry = find_processed_entry(self.store, file_name)
        document = load_document(self.store, entry.file.file_id)
        if document is None:
            raise click.ClickException(f"추출 결과가 없음: {entry.file.original_name}")
        return read_outline(document, self.rules)

    def outline(self, file_name: str) -> list[OutlineNode]:
        """원본 이름에 file_name이 든 처리된 문서 하나의 항목 나무."""
        return self.read(file_name).nodes


@cli.group("notice")
@click.option("--store", default="store", show_default=True, type=click.Path(file_okay=False, path_type=Path),
              help="1단계 결과 폴더")
@click.option("--config", default=DEFAULT_CONFIG_PATH, show_default=True,
              type=click.Path(exists=True, dir_okay=False, path_type=Path), help="규칙 설정 파일")
@click.pass_context
def notice_group(context: click.Context, store: Path, config: Path) -> None:
    """공고·지난 제안서를 항목 나무로 보고, 숫자 조건과 요구 → 대응 짝을 뽑는다."""
    context.obj = NoticeContext(store, config)


@notice_group.command("outline")
@click.argument("file_name")
@click.pass_obj
def outline_command(context: NoticeContext, file_name: str) -> None:
    """문서 하나의 항목 나무 (단계만큼 들여 씀, {숫자 조건}, <요구 후보>). FILE_NAME은 원본 이름의 일부."""
    outline = context.read(file_name)
    click.echo(render_outline(outline.nodes))
    if outline.removed:
        click.echo(f"\n(뺀 잡음 줄 {len(outline.removed)}개: notice removed로 보기)")


@notice_group.command("removed")
@click.argument("file_name")
@click.pass_obj
def removed_command(context: NoticeContext, file_name: str) -> None:
    """항목 나무에 넣지 않은 잡음 줄과 이유 (쪽 번호, 목차, 머리말·꼬리말, 구분선)."""
    removed = context.read(file_name).removed
    if not removed:
        click.echo("뺀 줄 없음")
    for reason, count in Counter(line.reason for line in removed).items():
        click.echo(f"\n[{reason}] {count}줄")
        for line in removed:
            if line.reason == reason:
                click.echo(f"  [{line.node_id}] {line.text[:80]}")


@notice_group.command("groups")
@click.option("--role", type=click.Choice(["샘플", "검토"]), default="샘플", show_default=True,
              help="샘플: 샘플 공고 폴더, 검토: 검토할 공고 폴더")
@click.pass_obj
def groups_command(context: NoticeContext, role: str) -> None:
    """공고 묶음마다 읽는 문서와, 같은 공고의 다른 형식이라 읽지 않는 문서를 보여 준다."""
    document_types = set(context.rules.requirements.notice_document_types) if role == "샘플" else {TARGET_NOTICE}
    groups = notice_groups(context.store, document_types, context.rules)
    if not groups:
        click.echo("공고 묶음 없음")
    for group in groups:
        click.echo(f"\n[{group.name}] 문서 {len(group.documents)}개")
        for document in group.documents:
            click.echo(f"  읽음: {document.file.original_name} ({document.file.document_type})")
        for name, reason in group.skipped:
            click.echo(f"  안 읽음: {name} — {reason}")


@notice_group.command("conditions")
@click.argument("file_name")
@click.pass_obj
def conditions_command(context: NoticeContext, file_name: str) -> None:
    """숫자 조건이 있는 항목만, 위 단계 경로와 함께 보여 준다."""
    for node in context.outline(file_name):
        if not node.conditions:
            continue
        path = " > ".join(node.path + [node.text if len(node.text) <= 60 else node.text[:60] + "…"])
        conditions = ", ".join(display_condition(condition) for condition in node.conditions)
        click.echo(f"[{node.node_id}] {path}\n    {{{conditions}}}")


@notice_group.command("pairs")
@click.argument("file_name")
@click.pass_obj
def pairs_command(context: NoticeContext, file_name: str) -> None:
    """지난 제안서의 요구 → 대응 표에서 행마다 요구와 대응을 보여 준다."""
    pairs = requirement_pairs(context.outline(file_name))
    if not pairs:
        click.echo("요구 → 대응 표가 없음 (지난 제안서에서 요구 열과 대응 열이 둘 다 있는 표만 읽음)")
    for node in pairs:
        click.echo(f"[{node.node_id}] 요구: {node.requirement}\n    대응: {node.response}")


def main() -> None:
    """콘솔 출력을 UTF-8로 맞춘 뒤 명령을 실행한다 (Windows에서 한글 파일명이 깨지지 않게)."""
    sys.stdout.reconfigure(encoding="utf-8")
    cli()


if __name__ == "__main__":
    main()
