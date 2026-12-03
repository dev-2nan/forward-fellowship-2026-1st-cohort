"""명령줄 진입점.

사용법 (모두 --store(작업 폴더), --config를 받는다. --store를 주지 않으면 내 컴퓨터 설정의 작업 폴더)
  처음 실행
  python -m bidkit check [--no-build]          LLM 로그인 → 자료 폴더 → 팀 설정 → 회사 자료 기초 정리 (필요하면 바로 시작)
  설정
  python -m bidkit settings local --source <자료 폴더> --workspace <작업 폴더> --name <이름> [--parallel 수]   내 컴퓨터 설정
  python -m bidkit settings set [--folder 역할=경로] [--proof 경로=종류] [--domain 사업 영역] [--memo 판단 기준 메모]
                               [--company 회사 이름] [--confidential 대외비 말] [--similar-years 햇수]
                               [--link 카드 묶음=키워드,…] [--reset 항목]   작업 폴더 설정 (팀 공통)
  python -m bidkit settings show
  환경세팅 (회사 정보 카드)
  python -m bidkit env build [--llm] [--refresh]   파일 읽기 → 코드 정리 → LLM 정리 → 카드 저장 (진행 알림)
  python -m bidkit env status | files | plan       오래됐는지 / 파일마다 처리 결과 / 보낼 LLM 요청
  공고 분석 (기록마다)
  python -m bidkit run add <묶음 이름> <파일들…>    파일을 골라 공고 묶음 하나를 넣는다 (분석 대기 기록)
  python -m bidkit run folder [--folder 폴더]      폴더 안의 공고 목록 (하위 폴더 하나가 공고 하나, 폴더를 빼면 검토할 공고 폴더)
  python -m bidkit run add-folder <이름…> [--folder 폴더]   그 목록에서 고른 공고만 넣는다
  python -m bidkit run start [ID…] [--waiting] [--llm] [--refresh labels|judgment|all]   기록들을 동시에 분석
  python -m bidkit run list | report <ID> | again <ID>   (again으로 만든 기록은 LLM 저장본 없이 다시 부름)
  python -m bidkit run delete <ID> [--force] [--yes]  기록 폴더를 통째로 지운다 (보고서·검토까지, 되돌릴 수 없음)
  python -m bidkit run review <ID> --final 권장|조건부 권장|비권장 [--reason …] [--rate E3=상:메모] [--memo …]
  프론트 연결
  python -m bidkit serve [--port 8765]               프론트가 부르는 API 서버 (이 컴퓨터 안에서만)
  python -m bidkit schema [폴더]                     프론트에 넘길 데이터 모양과 값 표
  보기 전용 (개발·확인용, 작업 폴더의 카드와 처리 결과)
  python -m bidkit cards list [--category …] | show <카드 ID> | todo | coverage [파일] [--missing]
  python -m bidkit notice outline <파일 이름 일부> [--removed] | conditions <…> | pairs <…> | groups
카드는 고치지 않는다. 확인할 것은 원본 파일을 고친 뒤 env build를 다시 실행해 반영한다.
실무자 화면이므로 개인정보도 그대로 보여 준다 (LLM에 보낼 때만 가린다).
"""
from __future__ import annotations

import json
import sys
import threading
from collections import Counter
from pathlib import Path

import click

from .card_builder import (
    CATEGORIES,
    CardBuild,
    TodoItem,
    build_all_cards,
    card_summary,
    collect_todo,
    display_value,
    document_notes_todo,
    llm_requests,
    notice_groups,
    proof_document_types,
    value_text,
)
from .card_builder.proposals import proposal_coverage
from .config import (
    DEFAULT_CONFIG_PATH,
    ROLE_NAMES,
    SETTINGS_FILE,
    LocalSettings,
    LocalSettingsView,
    Rules,
    TeamSettingsView,
    WorkspaceSettings,
    check_settings,
    current_user,
    default_workspace,
    load_local_settings,
    load_rules,
    load_settings,
    local_settings_path,
    save_local_settings,
    save_settings,
)
from .judging.records import (
    CANCELLED,
    FAILED,
    NEEDS_REVIEW,
    OLD_FORMAT,
    REVIEWED,
    RUNNING,
    WAITING,
    RecordBusy,
    add_record,
    copy_record,
    delete_record,
    list_records,
    save_review,
)
from .judging.report_text import (
    HEADING,
    ITEM,
    TITLE,
    duration_text,
    report_document,
    timing_text,
)
from .judging.verdict import (
    BASICS,
    FEEDBACK,
    OTHER_INFO,
    STAFF_INFO,
    UNVERIFIED,
    VERIFIED,
)
from .llm_client import ensure_login, is_cached, login_status, make_provider
from .reading.document_outline import (
    Outline,
    display_condition,
    read_outline,
    render_outline,
    requirement_pairs,
    short_text,
)
from .reading.read_files import load_document, load_manifest
from .schemas import (
    CODE_CARDS,
    CODE_CHECK,
    EVIDENCE,
    FINISHED,
    LABELS,
    LLM_CARDS,
    LLM_JUDGMENT,
    READ_REQUIREMENTS,
    SAVE_CARDS,
    STAGE_NAMES,
    USEFUL_INFO,
    VERDICT,
    EnvironmentInfo,
    EvaluationType,
    Evidence,
    FolderGroup,
    Grade,
    HistoryRecord,
    JudgmentReport,
    ProgressEvent,
    QualitativeRating,
    RecordSummary,
    RequirementStatus,
    Review,
    Sink,
    SourcedValue,
    StartupStatus,
    State,
    Status,
    TopicFit,
    Verdict,
)
from .schemas import READ_FILES as READ_FILES_STAGE
from .workflows import (
    FLOW_STAGES,
    REFRESH_STAGES,
    AlreadyAnalyzed,
    EnvironmentBusy,
    add_chosen_groups,
    build_environment,
    environment_progress,
    environment_status,
    event_line,
    folder_choices,
    load_environment_info,
    run_records,
    startup_status,
)


@click.group()
def cli() -> None:
    """bidkit: 정부사업 제안 업무 지원."""


NOT_BUILT = "환경세팅을 아직 하지 않음: {store} (env build)"


class Context:
    """명령 묶음(settings, env, run, cards, notice)이 같이 쓰는 작업 폴더, 설정 파일, 규칙."""

    def __init__(self, store: Path, config: Path) -> None:
        """경로를 받고 규칙을 읽는다 (작업 폴더 설정을 덮어쓴 값)."""
        self.store = store
        self.config = config
        self.rules: Rules = load_rules(config, store)

    def require_environment(self) -> None:
        """환경세팅을 한 작업 폴더인지 (파일 처리 결과가 있음). 아니면 명령 오류."""
        if not (self.store / "manifest.jsonl").exists():
            raise click.ClickException(NOT_BUILT.format(store=self.store))

    def builds(self) -> dict[str, CardBuild]:
        """작업 폴더의 처리 결과로 카드를 다시 만든다 (묶음 → 만든 결과. 확인할 것을 모으려면 만든 과정이 필요)."""
        self.require_environment()
        return build_all_cards(self.store, self.rules)

    def todo(self, builds: dict[str, CardBuild]) -> list[TodoItem]:
        """확인할 것: 문서 판정 메모와 카드의 문제."""
        return document_notes_todo(self.store) + collect_todo(builds)

    def outline(self, file_name: str) -> Outline:
        """원본 이름에 file_name이 든 처리된 문서 하나의 항목 나무와 뺀 잡음 줄. 없거나 여럿이면 오류."""
        self.require_environment()
        matches = [entry for entry in load_manifest(self.store)
                   if entry.status is Status.PROCESSED and file_name in entry.file.original_name]
        if len(matches) != 1:
            found = ", ".join(entry.file.original_name for entry in matches) or "없음"
            raise click.ClickException(f"'{file_name}'에 맞는 문서가 하나가 아님: {found}")
        document = load_document(self.store, matches[0].file.file_id)
        if document is None:
            raise click.ClickException(f"추출 결과가 없음: {matches[0].file.original_name}")
        return read_outline(document, self.rules)


def workspace_options(group):
    """명령 묶음마다 같은 --store, --config (주지 않으면 내 컴퓨터 설정의 작업 폴더, 기본 규칙 파일)."""
    group = click.option("--config", default=DEFAULT_CONFIG_PATH, show_default=True,
                         type=click.Path(exists=True, dir_okay=False, path_type=Path), help="규칙 설정 파일")(group)
    return click.option("--store", default=default_workspace, type=click.Path(file_okay=False, path_type=Path),
                        help="작업 폴더 (기본: 내 컴퓨터 설정의 작업 폴더, 없으면 store)")(group)


# ================================================================ cards: 카드 보기 (보기 전용, 만들기는 env build)

@cli.group("cards")
@workspace_options
@click.pass_context
def cards_group(context: click.Context, store: Path, config: Path) -> None:
    """회사 정보 카드(실적·수상, 필수 정보, 진입 요구 조건, 인적 정보, 결과 피드백)를 본다 (보기 전용. 만들기는 env build)."""
    context.obj = Context(store, config)


def category_of(collection: str) -> str:
    """카드 묶음이 속한 회사 정보 카테고리."""
    return next(category for category, collections in CATEGORIES.items() if collection in collections)


def find_card(builds: dict[str, CardBuild], card_id: str):
    """카드 ID로 묶음과 카드를 찾는다. 없으면 명령 오류."""
    for collection, build in builds.items():
        for card in build.cards:
            if card.card_id == card_id:
                return collection, card
    raise click.ClickException(f"카드가 없음: {card_id} (cards list로 ID 확인)")


COLLECTION_ORDER = [collection for collections in CATEGORIES.values() for collection in collections]


def source_types(evidence_list: list[Evidence]) -> list[str]:
    """근거들의 문서 유형 (처음 나온 순서, 겹치지 않게)."""
    return list(dict.fromkeys(evidence.document_type for evidence in evidence_list if evidence.document_type))


def evidence_text(evidence: Evidence) -> str:
    """근거 하나: [문서 유형] 원문 인용과 파일·위치."""
    quote = evidence.quote
    document_type = f"[{evidence.document_type}] " if evidence.document_type else ""
    return f'{document_type}"{quote}" — {evidence.original_name} {evidence.location.text}'


@cards_group.command("list")
@click.option("--category", type=click.Choice(list(CATEGORIES)), help="한 카테고리만 보기")
@click.pass_obj
def list_command(context: Context, category: str | None) -> None:
    """카드 목록을 카테고리·묶음별로 한 줄씩 보여 준다. 확인할 것이 있는 카드에는 그 수를 붙인다."""
    builds = context.builds()
    problem_count = Counter(item.target for item in context.todo(builds))
    collections = CATEGORIES[category] if category else COLLECTION_ORDER
    for name in collections:
        click.echo(f"\n[{category_of(name)} > {name}]")
        for card in builds[name].cards:
            card_id = card.card_id
            suffix = f"  (확인 {problem_count[card_id]})" if problem_count[card_id] else ""
            click.echo(f"  {card_id}  {card_summary(name, card)}{suffix}")


@cards_group.command("show")
@click.argument("card_id")
@click.pass_obj
def show_command(context: Context, card_id: str) -> None:
    """카드 하나의 항목별 값과 근거, 차이, 확인할 것을 보여 준다."""
    builds = context.builds()
    collection, card = find_card(builds, card_id)
    click.echo(f"{collection} {card.card_id}")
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
        location = f" {source.location.text}" if source.location else ""
        as_of = f" (기준 {display_value(source.as_of)})" if source.as_of else ""
        click.echo(f"  출처 {source.document_type}: {source.original_name}{location}{as_of}")


@cards_group.command("todo")
@click.pass_obj
def todo_command(context: Context) -> None:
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
def coverage_command(context: Context, file_name: str | None, missing_only: bool) -> None:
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


# ================================================================ notice: 공고·제안서 구조 보기 (개발·확인용)

@cli.group("notice")
@workspace_options
@click.pass_context
def notice_group(context: click.Context, store: Path, config: Path) -> None:
    """작업 폴더의 샘플 공고·지난 제안서를 항목 나무로 보고, 숫자 조건과 요구 → 대응 짝을 뽑는다 (개발·확인용)."""
    context.obj = Context(store, config)


@notice_group.command("outline")
@click.argument("file_name")
@click.option("--removed", "show_removed", is_flag=True, help="항목 나무 대신 뺀 잡음 줄과 이유")
@click.pass_obj
def outline_command(context: Context, file_name: str, show_removed: bool) -> None:
    """문서 하나의 항목 나무 (단계만큼 들여 씀, {숫자 조건}, <요구 후보>). FILE_NAME은 원본 이름의 일부.

    --removed면 넣지 않은 잡음 줄(쪽 번호, 목차, 머리말·꼬리말, 구분선)을 이유별로 보여 준다.
    """
    outline = context.outline(file_name)
    if not show_removed:
        click.echo(render_outline(outline.nodes))
        if outline.removed:
            click.echo(f"\n(뺀 잡음 줄 {len(outline.removed)}개: --removed로 보기)")
        return
    if not outline.removed:
        click.echo("뺀 줄 없음")
    for reason, count in Counter(line.reason for line in outline.removed).items():
        click.echo(f"\n[{reason}] {count}줄")
        for line in outline.removed:
            if line.reason == reason:
                click.echo(f"  [{line.node_id}] {line.text[:80]}")


@notice_group.command("groups")
@click.pass_obj
def groups_command(context: Context) -> None:
    """샘플 공고 묶음마다 읽는 문서와, 같은 공고의 다른 형식이라 읽지 않는 문서 (실행 묶음은 run list)."""
    groups = notice_groups(context.store, set(context.rules.requirements.notice_document_types), context.rules)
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
def conditions_command(context: Context, file_name: str) -> None:
    """숫자 조건이 있는 항목만, 위 단계 경로와 함께 보여 준다."""
    for node in context.outline(file_name).nodes:
        if not node.conditions:
            continue
        path = " > ".join(node.path + [short_text(node.text)])
        conditions = ", ".join(display_condition(condition) for condition in node.conditions)
        click.echo(f"[{node.node_id}] {path}\n    {{{conditions}}}")


@notice_group.command("pairs")
@click.argument("file_name")
@click.pass_obj
def pairs_command(context: Context, file_name: str) -> None:
    """지난 제안서의 요구 → 대응 표에서 행마다 요구와 대응을 보여 준다."""
    pairs = requirement_pairs(context.outline(file_name).nodes)
    if not pairs:
        click.echo("요구 → 대응 표가 없음 (지난 제안서에서 요구 열과 대응 열이 둘 다 있는 표만 읽음)")
    for node in pairs:
        click.echo(f"[{node.node_id}] 요구: {node.requirement}\n    대응: {node.response}")


# ================================================================ settings: 작업 폴더 설정과 내 컴퓨터 설정

@cli.group("settings")
@workspace_options
@click.pass_context
def settings_group(context: click.Context, store: Path, config: Path) -> None:
    """작업 폴더 설정(팀 공통: 역할 폴더, 원본 증빙 폴더, 사업 영역)과 내 컴퓨터 설정(자료 폴더, 작업 폴더, 이름)."""
    context.obj = Context(store, config)


def team_mark(value) -> str:
    """작업 폴더 설정(팀)으로 바꾼 값이면 표시."""
    return " (작업 폴더 설정)" if value else ""


def echo_settings(store: Path, config: Path) -> None:
    """지금 쓰는 값과 문제."""
    local = load_local_settings()
    settings = load_settings(store)
    rules = load_rules(config, store)
    click.echo(f"내 컴퓨터 ({local_settings_path()})")
    click.echo(f"  자료 폴더: {local.source_dir or '(정하지 않음)'}")
    click.echo(f"  작업 폴더: {local.workspace_dir or '(정하지 않음: 현재 폴더의 store)'}")
    click.echo(f"  이름: {current_user()}{'' if local.user_name else ' (컴퓨터 로그인 이름)'}")
    parallel = local.max_parallel_groups or rules.judgment.max_parallel_groups
    click.echo(f"  동시 분석 묶음 수: {parallel}{'' if local.max_parallel_groups else ' (기본값)'}")
    click.echo(f"작업 폴더 설정 ({Path(store) / SETTINGS_FILE})")
    for role, folder in rules.input_folders.model_dump().items():
        mark = " (작업 폴더 설정)" if settings.input_folders.get(role) else ""
        click.echo(f"  {ROLE_NAMES[role]} [{role}]: {folder}{mark}")
    mark = " (작업 폴더 설정)" if settings.proof_folders else ""
    click.echo(f"  원본 증빙 폴더 (회사 자료 기준){mark}:")
    for folder, kind in rules.proof_rules.proof_folders.items():
        click.echo(f"    {folder} → {kind}")
    mark = " (작업 폴더 설정)" if settings.business_domains else ""
    click.echo(f"  사업 영역{mark}: {', '.join(rules.judgment.business_domains)}")
    click.echo(f"  판단 기준 메모: {rules.judgment.judgment_memo or '(없음)'}")
    click.echo(f"  회사 이름{team_mark(settings.company_name)}: {rules.company.name}")
    click.echo(f"  대외비 말{team_mark(settings.confidential_keywords)}: {', '.join(rules.confidential.keywords)}")
    click.echo(f"  유사 실적 햇수{team_mark(settings.similar_performance_years)}: {rules.judgment.similar_performance_years}년")
    click.echo("  평가 항목 ↔ 근거 카드 키워드:")
    for collection, words in rules.judgment.evaluation_links.items():
        click.echo(f"    {collection}{team_mark(settings.evaluation_links.get(collection))}: {', '.join(words)}")
    problems = check_settings(settings, load_rules(config), local.source_dir or None)
    click.echo("문제 없음" if not problems else "\n".join(f"문제: {problem}" for problem in problems))


@settings_group.command("show")
@click.pass_obj
def settings_show_command(context: Context) -> None:
    """지금 쓰는 설정."""
    echo_settings(context.store, context.config)


@settings_group.command("local")
@click.option("--source", "source_dir", help="자료 폴더 (이 컴퓨터에서의 위치)")
@click.option("--workspace", "workspace_dir", help="작업 폴더 (이 컴퓨터에서의 위치, 예: 공유 드라이브의 폴더)")
@click.option("--name", "user_name", help="기록·판정의 작성자 이름")
@click.option("--parallel", "max_parallel_groups", type=click.IntRange(min=0),
              help="동시에 분석하는 묶음 수 (내 구독 한도에 맞춤). 0이면 기본값")
@click.pass_obj
def settings_local_command(context: Context, source_dir: str | None, workspace_dir: str | None,
                           user_name: str | None, max_parallel_groups: int | None) -> None:
    """내 컴퓨터 설정을 바꾼다."""
    local = load_local_settings()
    update = {key: value for key, value in
              {"source_dir": source_dir, "workspace_dir": workspace_dir, "user_name": user_name,
               "max_parallel_groups": max_parallel_groups}.items() if value is not None}
    if update.get("source_dir") and not Path(update["source_dir"]).is_dir():
        raise click.ClickException(f"자료 폴더가 없음: {update['source_dir']}")
    save_local_settings(local.model_copy(update=update))
    store = Path(update["workspace_dir"]) if update.get("workspace_dir") else context.store
    echo_settings(store, context.config)


@settings_group.command("set")
@click.option("--folder", "folders", multiple=True, metavar="역할=경로",
              help=f"역할 폴더 경로 (자료 폴더 기준). 역할: {', '.join(ROLE_NAMES)}. 경로를 비우면 기본값")
@click.option("--proof", "proofs", multiple=True, metavar="경로=종류",
              help="원본 증빙 폴더 (회사 자료 기준). 하나라도 주면 기본값 전체를 바꿈")
@click.option("--domain", "domains", multiple=True, help="회사의 사업 영역 키워드. 키워드마다 옵션을 씀 (--domain A --domain B). 준 값들이 목록 전체가 됨")
@click.option("--memo", help='팀 판단 기준 메모 (LLM 판정에 참고로 붙임). --memo ""이면 지움')
@click.option("--company", "company_name", help="회사 이름 (원본 증빙의 보유자 확인)")
@click.option("--confidential", "confidential_keywords", multiple=True,
              help="대외비 말. 말마다 옵션을 씀 (--confidential A --confidential B). 준 값들이 목록 전체가 됨")
@click.option("--similar-years", "similar_performance_years", type=click.IntRange(min=1),
              help="유사 실적으로 보는 햇수 (공고 기준일부터)")
@click.option("--link", "links", multiple=True, metavar="카드 묶음=키워드,키워드",
              help="평가 항목과 근거 카드를 잇는 키워드 (묶음마다, 준 묶음만 바꿈)")
@click.option("--reset", "resets", multiple=True, type=click.Choice(sorted(WorkspaceSettings.model_fields)),
              help="그 항목을 기본값(config.toml)으로 되돌림")
@click.pass_obj
def settings_set_command(context: Context, folders: tuple[str, ...], proofs: tuple[str, ...],
                         domains: tuple[str, ...], memo: str | None, company_name: str | None,
                         confidential_keywords: tuple[str, ...], similar_performance_years: int | None,
                         links: tuple[str, ...], resets: tuple[str, ...]) -> None:
    """작업 폴더 설정(팀 공통)을 바꾼다. 문제가 있으면 저장하지 않는다. 바꾸지 않은 항목은 config.toml 기본값."""
    store, config = context.store, context.config
    settings = load_settings(store)
    update: dict = {}
    if folders:
        update["input_folders"] = {**settings.input_folders, **dict(split_pair(text) for text in folders)}
    if proofs:
        update["proof_folders"] = dict(split_pair(text) for text in proofs)
    if domains:
        update["business_domains"] = [domain.strip() for domain in domains if domain.strip()]
    if memo is not None:
        update["judgment_memo"] = memo.strip()
    if company_name is not None:
        update["company_name"] = company_name.strip()
    if confidential_keywords:
        update["confidential_keywords"] = [word.strip() for word in confidential_keywords if word.strip()]
    if similar_performance_years is not None:
        update["similar_performance_years"] = similar_performance_years
    if links:
        pairs = [split_pair(text) for text in links]
        update["evaluation_links"] = {**settings.evaluation_links,
                                      **{name: [word.strip() for word in words.split(",") if word.strip()]
                                         for name, words in pairs}}
    for field in resets:
        update[field] = WorkspaceSettings.model_fields[field].default
    changed = settings.model_copy(update=update)
    problems = check_settings(changed, load_rules(config), load_local_settings().source_dir or None)
    if problems:
        raise click.ClickException("저장하지 않음:\n" + "\n".join(problems))
    save_settings(store, changed)
    echo_settings(store, config)


def split_pair(text: str) -> tuple[str, str]:
    """"이름=값"을 나눈다."""
    if "=" not in text:
        raise click.BadParameter(f"이름=값 모양이 아님: {text}")
    name, value = text.split("=", 1)
    return name.strip(), value.strip()


# ================================================================ env: 환경세팅

def echo_progress() -> Sink:
    """진행 알림을 한 줄씩 찍는 sink (여러 묶음이 동시에 찍어도 줄이 섞이지 않게)."""
    lock = threading.Lock()

    def echo(event: ProgressEvent) -> None:
        """한 줄 찍기."""
        with lock:
            click.echo(event_line(event))
    return echo


def provider_option(rules: Rules, use_llm: bool):
    """--llm이면 설정의 제공자, 아니면 None (LLM을 부르지 않음).

    --llm이면 작업을 시작하기 전에 로그인을 확인하고, 안 됐으면 로그인부터 실행한다 (로그인된 경우에만 착수).
    """
    if not use_llm:
        return None
    try:
        click.echo(f"LLM 준비: {ensure_login(rules, click.echo)}")
    except RuntimeError as error:
        raise click.ClickException(str(error)) from error
    return lambda task: make_provider(rules, task)


def source_or_settings(source: Path | None) -> Path:
    """--source, 없으면 내 컴퓨터 설정의 자료 폴더."""
    if source is not None:
        return source
    if load_local_settings().source_dir:
        return Path(load_local_settings().source_dir)
    raise click.ClickException("자료 폴더를 --source로 주거나 settings local --source로 정하세요")


@cli.group("env")
@workspace_options
@click.pass_context
def env_group(context: click.Context, store: Path, config: Path) -> None:
    """환경세팅: 진입 판단의 근거(회사 정보 카드)를 만들어 저장한다."""
    context.obj = Context(store, config)


@env_group.command("build")
@click.option("--source", type=click.Path(exists=True, file_okay=False, path_type=Path),
              help="자료 폴더. 주지 않으면 내 컴퓨터 설정의 자료 폴더")
@click.option("--llm", "use_llm", is_flag=True, help="LLM을 부른다 (외부로 보냄). 없으면 저장된 결과만 쓰고 LLM 미실행으로 남김")
@click.option("--refresh", is_flag=True, help="저장된 LLM 결과를 무시하고 다시 부른다 (--llm과 함께)")
@click.pass_obj
def env_build_command(context: Context, source: Path | None, use_llm: bool, refresh: bool) -> None:
    """환경세팅 전체를 진행 알림과 함께 실행한다 (작업 폴더를 잠가 두 사람이 동시에 돌리지 않게)."""
    source = source_or_settings(source)
    report = environment_progress(context.store, echo_progress())
    try:
        info = build_environment(source, context.store, context.rules, report, provider_option(context.rules, use_llm),
                                 current_user(), refresh)
    except EnvironmentBusy as error:
        raise click.ClickException(str(error)) from error
    took = f", 걸린 시간 {timing_text(info.timing)}" if info.timing else ""
    click.echo(f"\n환경세팅 끝 ({info.built_at}{took}). LLM 미실행 {len(info.llm.pending)}개, 거절 {len(info.llm.refused)}개")


@env_group.command("files")
@click.pass_obj
def env_files_command(context: Context) -> None:
    """환경세팅이 읽은 파일마다 처리 결과 (처리됨, 미지원, 대외비 제외, 역할 없음 …)와 합계."""
    context.require_environment()
    entries = load_manifest(context.store)
    for entry in entries:
        personal_info = f"  개인정보 {entry.personal_info_count}곳" if entry.personal_info_count else ""
        click.echo(f"[{entry.status}] {entry.file.file_format:5} {entry.file.document_type:8} "
                   f"{entry.file.original_name}  {entry.reason}{personal_info}".rstrip())
    count_by_status = Counter(str(entry.status) for entry in entries)
    click.echo(f"\n총 {len(entries)}개: " + ", ".join(f"{status} {count}" for status, count in count_by_status.items()))


LLM_TASK_NAMES = {"history": "연혁에서 인증·수상 고르기", "requirements": "샘플 공고 요구 분류",
                  "proposals": "지난 제안서 정리"}


@env_group.command("plan")
@click.pass_obj
def env_plan_command(context: Context) -> None:
    """LLM을 부르지 않고, 환경세팅이 보낼 LLM 요청(연혁, 지난 제안서 정리, 샘플 공고 요구 분류)과 글자 수를 보여 준다."""
    context.require_environment()
    requests = llm_requests(context.store, context.rules)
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


@cli.command("check")
@workspace_options
@click.option("--no-build", "no_build", is_flag=True, help="확인만 하고 기초 정리는 시작하지 않음")
def check_command(store: Path, config: Path, no_build: bool) -> None:
    """처음 실행 확인: LLM 로그인 → 자료 폴더 → 팀 설정 → 회사 자료 기초 정리.

    앞의 셋이 됐고 기초 정리(환경세팅)만 필요하면 바로 시작한다 (프론트의 POST /startup과 같음).
    """
    context = Context(store, config)
    source = load_local_settings().source_dir or None
    status = startup_status(context.store, context.rules, source, login_status(context.rules), load_rules(config))
    for check in status.checks:
        click.echo(f"[{'됨' if check.ok else '안 됨'}] {check.name}: {check.message}")
    click.echo(f"\n지금 할 일: {status.next_step}")
    if not status.needs_build or no_build:
        return
    click.echo("\n회사 자료 기초 정리를 시작합니다")
    info = build_environment(source, context.store, context.rules, environment_progress(context.store, echo_progress()),
                             provider_option(context.rules, True), current_user())
    click.echo(f"\n기초 정리 끝 ({info.built_at}). 이제 공고를 넣어 분석할 수 있습니다 (run add, run start --llm)")


@env_group.command("status")
@click.pass_obj
def env_status_command(context: Context) -> None:
    """저장한 카드를 그대로 써도 되는지."""
    info = load_environment_info(context.store)
    reasons = environment_status(context.store, context.rules, load_local_settings().source_dir or None)
    if info:
        took = f", 걸린 시간 {duration_text(info.timing.seconds)}" if info.timing else ""
        click.echo(f"만든 때: {info.built_at} ({info.built_by or '-'}{took}), 자료 폴더: {info.source_dir}")
        click.echo("카드: " + ", ".join(f"{name} {count}" for name, count in info.card_counts.items()))
    click.echo("그대로 써도 됨" if not reasons else "\n".join(f"다시 실행 필요: {reason}" for reason in reasons))


# ================================================================ run: 공고 묶음 분석 (기록마다)

@cli.group("run")
@workspace_options
@click.pass_context
def run_group(context: click.Context, store: Path, config: Path) -> None:
    """공고 묶음을 넣고(분석 기록 하나), 기록마다 동시에 분석한다. 기록은 작업 폴더의 history에 쌓여 팀이 같이 본다."""
    context.obj = Context(store, config)


@run_group.command("add")
@click.argument("name")
@click.argument("files", nargs=-1, required=True, type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.pass_obj
def run_add_command(context: Context, name: str, files: tuple[Path, ...]) -> None:
    """파일을 골라 공고 묶음 하나를 넣는다 (분석 대기 기록. 분석은 run start)."""
    record = add_record(context.store, name, list(files), current_user())
    click.echo(f"넣음: [{record.record_id}] {record.name} (파일 {len(record.files)}개)")


FOLDER_OPTION = click.option("--folder", type=click.Path(exists=True, file_okay=False, path_type=Path),
                             help="공고를 고를 폴더 (빼면 자료 폴더 안의 검토할 공고 폴더, 설정의 target_notices)")


@run_group.command("folder")
@FOLDER_OPTION
@click.pass_obj
def run_folder_command(context: Context, folder: Path | None) -> None:
    """폴더 안의 공고 목록 (기록을 만들지 않음). 하위 폴더 하나가 공고 하나다. 넣을 것은 run add-folder로 고른다."""
    folder = folder or source_or_settings(None) / context.rules.input_folders.target_notices
    choices = folder_choices(context.store, folder)
    if not choices:
        click.echo(f"공고가 없음: {folder}")
    for choice in choices:
        added = ", ".join(f"{item.record_id} {item.status}" for item in choice.records)
        unread = f", 읽지 못함 {len(choice.unsupported)}" if choice.unsupported else ""
        click.echo(f"{choice.name}  (파일 {len(choice.files)}{unread}, {choice.modified_at})"
                   + (f"  이미 넣음: {added}" if added else ""))


@run_group.command("add-folder")
@click.argument("names", nargs=-1, required=True)
@FOLDER_OPTION
@click.pass_obj
def run_add_folder_command(context: Context, names: tuple[str, ...], folder: Path | None) -> None:
    """폴더 안에서 고른 공고만 넣는다 (분석 대기 기록들. 분석은 run start). NAMES는 run folder가 보여 준 이름."""
    folder = folder or source_or_settings(None) / context.rules.input_folders.target_notices
    try:
        records = add_chosen_groups(context.store, folder, list(names), current_user())
    except ValueError as error:
        raise click.ClickException(str(error)) from error
    for record in records:
        click.echo(f"넣음: [{record.record_id}] {record.name} (파일 {len(record.files)}개)")


@run_group.command("again")
@click.argument("record_id")
@click.pass_obj
def run_again_command(context: Context, record_id: str) -> None:
    """같은 공고 파일로 새 기록을 만든다 (이전 기록은 그대로). run start로 분석하면 LLM 저장본 없이 다시 부른다."""
    record = copy_record(context.store, record_id, current_user())
    click.echo(f"넣음: [{record.record_id}] {record.name} (기록 {record_id}의 파일로)")


@run_group.command("delete")
@click.argument("record_id")
@click.option("--force", is_flag=True, help="'실행 중'으로 남은 기록도 지움 (실행이 멈춘 것이 확실할 때)")
@click.option("--yes", is_flag=True, help="묻지 않고 지움")
@click.pass_obj
def run_delete_command(context: Context, record_id: str, force: bool, yes: bool) -> None:
    """기록을 지운다: 기록 폴더 통째로 (넣은 공고 사본, 보고서, 사람의 검토까지. 되돌릴 수 없음)."""
    if not yes:
        click.confirm(f"기록 {record_id}를 지울까요? 보고서와 사람의 검토도 함께 지워지고 되돌릴 수 없습니다", abort=True)
    try:
        record = delete_record(context.store, record_id, force)
    except (RecordBusy, FileNotFoundError) as error:
        raise click.ClickException(str(error)) from error
    click.echo(f"지움: [{record.record_id}] {record.name}")


@run_group.command("list")
@click.pass_obj
def run_list_command(context: Context) -> None:
    """분석 기록 목록: 상태, 자동 판정, 최종 판정."""
    summaries = list_records(context.store)
    if not summaries:
        click.echo("기록 없음")
    for summary in summaries:
        verdicts = ""
        if summary.automatic_verdict:
            verdicts = f"  자동 {summary.automatic_verdict}"
        if summary.final_verdict:
            verdicts += f" → 최종 {summary.final_verdict} ({summary.reviewed_by})"
        progress = f"  {summary.progress}" if summary.progress else ""
        progress += f"  {duration_text(summary.seconds)}" if summary.seconds is not None else ""
        click.echo(f"[{summary.record.record_id}] {summary.record.name}  {summary.status}{verdicts}{progress}")


@run_group.command("start")
@click.argument("record_ids", nargs=-1)
@click.option("--waiting", "run_waiting", is_flag=True, help="아직 분석하지 않은 기록 전부")
@click.option("--llm", "use_llm", is_flag=True, help="LLM을 부른다 (외부로 보냄). 없으면 저장된 결과만 씀")
@click.option("--refresh", "refresh", multiple=True, type=click.Choice([*REFRESH_STAGES, "all"]),
              help="저장된 LLM 결과를 무시하고 다시 부를 단계 (labels: 요구 분류, judgment: LLM 판정, all: 둘 다)")
@click.pass_obj
def run_start_command(context: Context, record_ids: tuple[str, ...], run_waiting: bool, use_llm: bool,
                      refresh: tuple[str, ...]) -> None:
    """기록들을 동시에 분석한다 (진행 알림은 기록마다 history/<ID>/progress.jsonl에도 남음)."""
    chosen = list(record_ids)
    if run_waiting:
        chosen += [summary.record.record_id for summary in list_records(context.store) if summary.status == WAITING]
    if not chosen:
        raise click.ClickException("분석할 기록이 없음 (run list로 ID를 보거나 --waiting)")
    stages = set(REFRESH_STAGES) if "all" in refresh else set(refresh)
    try:
        local = load_local_settings()
        reports = run_records(context.store, chosen, context.rules, provider_option(context.rules, use_llm),
                              echo_progress(), local.source_dir or None, stages,
                              user=current_user(), max_parallel=local.max_parallel_groups)
    except (AlreadyAnalyzed, FileNotFoundError) as error:
        raise click.ClickException(str(error)) from error
    click.echo("")
    for record_id, report in reports.items():
        click.echo(f"[{record_id}] {report.group_name + ': ' + report.verdict if report else '오류 (진행 알림 참고)'}")


@run_group.command("report")
@click.argument("record_id")
@click.pass_obj
def run_report_command(context: Context, record_id: str) -> None:
    """기록 하나의 보고서 (자동 판정, 평가 항목, 활용 정보, 사람의 최종 판정)."""
    try:
        document = report_document(context.store, record_id)
    except ValueError as error:
        raise click.ClickException(str(error)) from error
    for kind, text in document.lines:
        click.echo({TITLE: f"\n== {text} ==", HEADING: f"\n[{text}]", ITEM: f"  - {text}"}.get(kind, text))


@run_group.command("review")
@click.argument("record_id")
@click.option("--final", "final_verdict", required=True, type=click.Choice([str(verdict) for verdict in Verdict]),
              help="최종 판정")
@click.option("--reason", default="", help="자동 판정과 다르면 꼭 적는 이유")
@click.option("--rate", "rates", multiple=True, metavar="E번호=상|중|하[:메모]", help="정성평가 항목 판단")
@click.option("--memo", default="", help="메모")
@click.pass_obj
def run_review_command(context: Context, record_id: str, final_verdict: str, reason: str,
                       rates: tuple[str, ...], memo: str) -> None:
    """사람의 검토를 저장한다 (저장할 때마다 새 파일, 작성자는 내 컴퓨터 설정의 이름)."""
    ratings = {}
    for text in rates:
        number, value = split_pair(text)
        rating, _, rating_memo = value.partition(":")
        ratings[number] = QualitativeRating(rating=rating.strip() or None, memo=rating_memo.strip())
    try:
        review = save_review(context.store, record_id, current_user(), Verdict(final_verdict), reason, ratings, memo)
    except ValueError as error:
        raise click.ClickException(str(error)) from error
    click.echo(f"저장: {review.reviewer} {review.saved_at} 최종 {review.final_verdict} (자동 {review.automatic_verdict})")


# ================================================================ schema: 프론트에 넘길 데이터 모양

# 파일 이름 → (모델, 어디에 저장되는지). 작업 폴더의 파일과 나중에 API가 돌려줄 모양이 같다.
SCHEMA_MODELS = {
    "report": (JudgmentReport, "history/<기록 ID>/report.json: 판정 보고서"),
    "progress-event": (ProgressEvent, "history/<기록 ID>/progress.jsonl, environment_progress.jsonl의 한 줄: 진행 알림"),
    "record": (HistoryRecord, "history/<기록 ID>/record.json: 넣은 공고 묶음"),
    "folder-group": (FolderGroup, "GET /records/folder/groups의 한 줄: 폴더 안의 공고 하나 (고르기 전)"),
    "record-summary": (RecordSummary, "기록 목록의 한 줄 (run list): 상태, 자동·최종 판정, 걸린 시간"),
    "review": (Review, "history/<기록 ID>/reviews/*.json: 사람의 검토 (최종 판정과 이유)"),
    "startup": (StartupStatus, "처음 실행 확인 (POST·GET /startup의 status): LLM 로그인 → 자료 폴더 → 팀 설정 → 회사 자료 기초 정리"),
    "environment": (EnvironmentInfo, "environment.json: 환경세팅 정보 (언제·무엇으로 만들었는지)"),
    "workspace-settings": (WorkspaceSettings, "settings.json: 팀 설정 (바꾼 항목만, 없으면 기본값)"),
    "local-settings": (LocalSettings, "~/.bidkit/local.json: 내 컴퓨터 설정"),
    "team-settings-view": (TeamSettingsView, "GET /settings: 팀 설정 화면 (저장된 것, 지금 값, 기본값, 항목 설명 fields, 항목별 문제)"),
    "local-settings-view": (LocalSettingsView, "GET /settings/local: 내 컴퓨터 설정 화면 (저장된 것, 항목 설명 fields, 항목별 문제)"),
}

RECORD_STATUSES = {
    WAITING: "넣었고 아직 분석하지 않음 (run start 대상)",
    RUNNING: "분석 중",
    FAILED: "분석 중 오류 (진행 알림의 마지막 줄에 이유)",
    CANCELLED: "사람이 분석을 취소함 (보고서 없음. 지우거나 다시 시작할 수 있음)",
    NEEDS_REVIEW: "자동 판정이 나왔고 사람의 최종 판정을 기다림",
    REVIEWED: "사람이 최종 판정을 함",
    OLD_FORMAT: "예전 모양의 보고서라 읽지 못함 (run again으로 다시 분석)",
}


STAGE_DESCRIPTIONS = {
    READ_FILES_STAGE: "파일에서 글자와 표를 뽑음 (바뀌지 않은 파일은 저장된 결과를 씀)",
    CODE_CARDS: "코드로 회사 정보 카드를 만들고, 코드가 못 읽은 곳을 LLM 요청으로 모음",
    LLM_CARDS: "LLM이 연혁에서 인증·수상을 고르고, 지난 제안서를 정리하고, 샘플 공고 요구를 분류함",
    SAVE_CARDS: "카드를 작업 폴더에 저장",
    EVIDENCE: "회사 카드가 최신인지 보고, 자료가 바뀌었으면 환경세팅을 먼저 다시 함",
    READ_REQUIREMENTS: "공고문·제안요청서에서 요구 항목을 뽑음",
    LABELS: "코드가 종류(참가 자격, 평가 기준 등)를 못 정한 요구 항목을 LLM이 분류함",
    CODE_CHECK: "코드로 정할 수 있는 요구(원본 증빙, 신용등급 등)를 먼저 판정",
    LLM_JUDGMENT: "LLM이 남은 요구의 충족 여부, 평가 항목, 사업 영역, 유사 실적, 쓸 만한 카드를 판단",
    VERDICT: "판정 규칙으로 권장·조건부 권장·비권장을 정함 (코드)",
    USEFUL_INFO: "이 공고에 쓸 회사 카드를 6개 분류로 모음",
    FINISHED: "보고서 저장",
}


def values_markdown() -> str:
    """값 표: 고정된 값(판정, 상태, 단계 …)과 뜻. 코드의 값에서 만든다."""
    def table(title: str, note: str, rows: list[tuple[str, str]]) -> list[str]:
        return [f"## {title}", "", note, "", "| 값 | 뜻 |", "|---|---|", *[f"| `{value}` | {meaning} |" for value, meaning in rows], ""]

    lines = ["# 값 표", "", "`python -m bidkit schema`가 백엔드 코드에서 만든다. 손으로 고치지 않는다.",
             "값은 화면에 그대로 보여 주는 한글이다 (영문 코드로 바꾸지 않음). 코드에서 값을 비교할 때도 이 한글 값을 쓴다.", ""]
    lines += table("판정 (report.verdict)", "자동 판정. 사람의 최종 판정(review.final_verdict)도 같은 값.", [
        (Verdict.RECOMMENDED, "들어가도 됨: 자격 요구가 모두 충족·증명(또는 해당 없음·제출 준비), 사업 영역 적합, "
                              "원본 증빙 있는 유사 실적 있음"),
        (Verdict.CONDITIONAL, "조건부: 충족·미증명·확인 필요 요구, 사업 영역 일부 적합·확인 필요, 증명된 유사 실적 없음 "
                              "가운데 하나 이상 (할 일은 report.conditions)"),
        (Verdict.NOT_RECOMMENDED, "들어가지 않음: 미충족 자격 요구가 있거나 사업 영역 부적합")])
    lines += table("요구 상태 (report.requirements[].status)", "자격 요구 하나의 상태.", [
        (RequirementStatus.MET_PROVEN, "충족, 원본 증빙·필수 정보·인적 정보 카드로 증명됨"),
        (RequirementStatus.MET_UNPROVEN, "충족, 엑셀·지난 제안서·기타 문서로만 확인됨 (증빙 준비 필요)"),
        (RequirementStatus.NOT_MET, "회사 자료에 정보가 있는데 기준에 못 미침"),
        (RequirementStatus.NEEDS_CHECK, "회사 자료로 판단할 수 없음 (사람이 확인)"),
        (RequirementStatus.PREPARE, "판단할 것이 아니라 제출 때 할 일 (서약서, 서식, 등록)"),
        (RequirementStatus.NOT_APPLICABLE, "회사가 할 일이 아님 (안내, 총괄 조항)")])
    lines += table("사업 영역 적합성 (report.topic.fit)", "공고 주제가 팀 설정의 사업 영역에 맞는지.", [
        (TopicFit.FIT, "중심 과업이 사업 영역 안"),
        (TopicFit.PARTIAL, "일부만 영역 안이거나, 영역 밖이지만 비슷한 회사 실적이 있음 → 조건부 권장"),
        (TopicFit.UNFIT, "영역 밖이고 비슷한 실적도 없음 → 비권장"),
        (TopicFit.UNKNOWN, "LLM 판정 전이고 키워드도 맞지 않음")])
    lines += table("평가 항목 종류 (report.evaluations[].type)", "평가 항목 칸 나누기.", [
        (EvaluationType.PRICE, "입찰 가격 점수"), (EvaluationType.QUANTITATIVE, "숫자 기준 점수 (예상 점수 있음)"),
        (EvaluationType.QUALITATIVE, "평가위원 판단 (강점·부족한 점·확인할 질문)"),
        (EvaluationType.OTHER, "종류를 못 정했거나 근거 카드와 잇지 못함"), (EvaluationType.NOTICE, "점수 항목이 아닌 안내 줄")])
    lines += table("활용 정보 분류 (report.useful의 키, 이 순서)", "판정과 상관없이 이 공고에 쓸 회사 카드. 프론트의 탭.", [
        (VERIFIED, "실적·인증 가운데 원본 증빙(실적증명·인증_수상 폴더)"), (UNVERIFIED, "실적·인증 가운데 원본 증빙이 없는 것"),
        (FEEDBACK, "지난 제안서 결과와 평가의견"), (BASICS, "회사 수치(직원 수·신용등급 등), 커리큘럼"),
        (STAFF_INFO, "사람별 이력 (이력서·지난 제안서 인력 표, 투입 인력 후보)"),
        (OTHER_INFO, "그 밖에 쓸 만한 것 (지난 제안서의 대응 사례 등)")])
    lines += table("근거 등급 (카드의 grade, useful[].origin의 ①~④)", "실적·인증 카드의 가장 강한 출처.", [
        (Grade.ORIGINAL, "① 원본 증빙 문서가 있음 (평가 반영 예상)"), (Grade.SUMMARY, "② 원본 없이 실적 정리 엑셀에 있음"),
        (Grade.PROPOSAL, "③ 지난 제안서에만 있음"), (Grade.OTHER, "④ 소개서 등 기타 문서에만 있음")])
    lines += table("기록 상태 (record-summary.status)", "분석 기록 목록의 상태.", list(RECORD_STATUSES.items()))
    lines += table("진행 상태 (progress-event.state)", "단계나 대상 하나의 상태.", [
        (State.RUNNING, "하는 중 (current/total이 있으면 그 대상)"), (State.DONE, "끝남"),
        (State.CACHED, "저장해 둔 결과를 다시 씀 (다시 읽거나 LLM을 부르지 않음)"),
        (State.WAITING, "LLM을 부르지 않는 실행이라 결과 없음"), (State.REFUSED, "LLM이 거절했거나 답 모양이 틀림 (로그인 필요 포함)"),
        (State.FAILED, "오류 (finished 단계면 그 기록의 분석 실패)"),
        (State.CANCELLED, "사람이 분석을 취소함 (finished 단계의 마지막 줄, 보고서 없음)")])
    for flow, stages in FLOW_STAGES.items():
        lines += table(f"진행 단계: {flow} (progress-event.stage, stage_name)",
                       f"stage는 바뀌지 않는 키, stage_name은 화면 문구. stage_number/stage_count는 1/{len(stages)}부터.",
                       [(stage, f"{number}. {STAGE_NAMES[stage]}: {STAGE_DESCRIPTIONS[stage]}")
                        for number, stage in enumerate(stages, start=1)])
    return "\n".join(lines)


@cli.command("schema")
@click.argument("folder", default="handover", type=click.Path(file_okay=False, path_type=Path))
def schema_command(folder: Path) -> None:
    """프론트에 넘길 데이터 모양을 FOLDER에 만든다: schemas/*.schema.json (JSON Schema)과 values.md (값 표).

    백엔드 코드에서 만들므로, 모양이 바뀌면 이 명령을 다시 실행해 넘긴다.
    """
    schema_dir = folder / "schemas"
    schema_dir.mkdir(parents=True, exist_ok=True)
    for name, (model, where) in SCHEMA_MODELS.items():
        schema = {"$schema": "https://json-schema.org/draft/2020-12/schema", "description": where,
                  **model.model_json_schema(mode="serialization")}
        (schema_dir / f"{name}.schema.json").write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n",
                                                         encoding="utf-8")
        click.echo(f"만듦: {schema_dir / f'{name}.schema.json'}  ({where})")
    (folder / "values.md").write_text(values_markdown() + "\n", encoding="utf-8")
    click.echo(f"만듦: {folder / 'values.md'}")


# ================================================================ serve: 프론트가 부르는 로컬 API 서버

@cli.command("serve")
@click.option("--store", default=None, type=click.Path(file_okay=False, path_type=Path),
              help="작업 폴더 (기본: 요청마다 내 컴퓨터 설정의 작업 폴더)")
@click.option("--config", default=DEFAULT_CONFIG_PATH, show_default=True,
              type=click.Path(exists=True, dir_okay=False, path_type=Path), help="규칙 설정 파일")
@click.option("--port", default=8765, show_default=True, help="포트 (주소는 http://127.0.0.1:포트, 요청 설명은 /docs)")
def serve_command(store: Path | None, config: Path, port: int) -> None:
    """프론트가 부르는 API 서버를 이 컴퓨터 안(127.0.0.1)에서만 연다. 멈추려면 Ctrl+C."""
    from .api import serve  # 서버 패키지(fastapi, uvicorn)는 serve를 쓸 때만 필요

    click.echo(f"API 서버: http://127.0.0.1:{port}  (요청 설명: http://127.0.0.1:{port}/docs)")
    serve(store, config, port)


def main() -> None:
    """콘솔 출력을 UTF-8로 맞춘 뒤 명령을 실행한다 (Windows에서 한글 파일명이 깨지지 않게)."""
    sys.stdout.reconfigure(encoding="utf-8")
    cli()


if __name__ == "__main__":
    main()
