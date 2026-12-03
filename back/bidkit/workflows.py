"""흐름의 순서: 처음 실행 확인, 기초 정리(환경세팅: 회사 정보 카드 만들기), 분석(기록마다 공고 판정), 진행 알림.
단계 이름은 schemas, 흐름마다 단계 순서와 진행 알림 구현은 여기. 각 단계의 일은 reading/, card_builder/, judging/이 한다.

처음 실행 확인 (startup_status): LLM 로그인 → 자료 폴더 → 팀 설정 → 회사 자료 기초 정리 (앞의 셋이 되면 기초 정리를 시작할 수 있음)

기초 정리 = 환경세팅 (progress의 환경세팅 단계 순서)
1. 파일 읽기: 자료 폴더를 역할(경로)로 나눠 추출한다 (검토할 공고 폴더는 실행 때 읽음)
2. 코드 정리: 코드로 카드를 만들고, 코드가 못 읽은 곳을 LLM 요청으로 모은다
3. LLM 정리: 저장본이 없는 요청만 부른다 (LLM 없이 돌리면 LLM 미실행으로 남김, refresh면 다시 부름)
4. 카드 저장: 카드 묶음마다 jsonl과, 무엇으로 언제 만들었는지(environment.json)
저장한 카드가 오래됐는지(environment_status): 자료 파일(이름·크기·수정 시각), 규칙(config + 작업 폴더 설정)이
만들 때와 다르면 "환경세팅 다시 실행 필요"로 알린다. 작업 폴더는 팀이 같이 쓰므로 환경세팅 중에는 잠금 파일을 둔다.

분석 (progress의 실행 단계 순서, 분석 기록 하나마다. 여러 기록은 동시에)
1. 근거 준비: 회사 카드가 최신인지 보고, 자료·설정이 바뀌었으면 기초 정리를 먼저 다시 한다 (refresh_environment)
2. 파일 읽기: 기초 정리와 같은 처리(reading/read_files.read_named_files)로 기록 폴더의 store에 넣는다
3. 요구 뽑기: 샘플 공고와 같은 함수(card_builder/requirements.read_group_requirements)
4. 요구 분류: 샘플 공고와 같은 LLM 요청·반영 (LLM 결과는 작업 폴더의 llm에 같이 저장해 팀이 같이 씀)
5~8. 코드 판정, LLM 판정, 판정 규칙, 활용 정보 (judging/verdict.judge_group)
9. 완료: 자동 판정을 기록 폴더의 report.json으로 저장 (한 번만 씀. 다시 분석은 새 기록)
폴더에서 넣을 때는 하위 폴더 하나가 묶음 하나다 (folder_groups. 기본은 검토할 공고 폴더).
사람이 목록(folder_choices)에서 고른 공고만 넣는다 (add_chosen_groups. 폴더 전체를 한꺼번에 넣지 않음).
"""
from __future__ import annotations

import datetime
import hashlib
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pydantic import ValidationError

from .card_builder import (
    build_all_cards,
    llm_requests,
    load_all_cards,
    make_group,
    save_all_cards,
)
from .card_builder.requirements import (
    label_group_requirements,
    read_group_requirements,
    requirement_label_parts,
)
from .config import TARGET_NOTICES, Rules, check_settings, load_settings, source_role_of
from .judging.records import (
    INPUT_STORE_DIR,
    REPORT_FILE,
    UPLOAD_DIR,
    add_record,
    list_records,
    load_record,
    record_dir,
)
from .judging.verdict import CompanyCards, find_notice_date, judge_group
from .llm_client import (
    CANCEL_CHECK_SECONDS,
    Cancelled,
    LLMProvider,
    current_cancel,
    run_requests,
    stop_if_cancelled,
)
from .reading.read_files import (
    detect_format,
    list_local_files,
    load_documents_by_type,
    read_named_files,
    read_source_folder,
    relative_name,
)
from .schemas import (
    CODE_CARDS,
    CODE_CHECK,
    ENVIRONMENT_CHECK,
    ENVIRONMENT_PROGRESS_FILE,
    EVIDENCE,
    FINISHED,
    FLOW_ENVIRONMENT,
    FLOW_RUN,
    LABELS,
    LLM_CARDS,
    LLM_JUDGMENT,
    LOGIN_CHECK,
    PROGRESS_FILE,
    READ_FILES,
    READ_REQUIREMENTS,
    SAVE_CARDS,
    SCHEMA_VERSION,
    SETTINGS_CHECK,
    SOURCE_CHECK,
    STAGE_NAMES,
    USEFUL_INFO,
    VERDICT,
    EnvironmentInfo,
    FolderGroup,
    FolderRecord,
    HistoryRecord,
    JudgmentReport,
    LLMUsage,
    ProgressEvent,
    Sink,
    StageTiming,
    StartupCheck,
    StartupStatus,
    State,
    Timing,
    read_model,
    timestamp,
    write_model,
)

ENVIRONMENT_FILE = "environment.json"
LOCK_FILE = "environment.lock"
LOCK_HOURS = 6   # 이보다 오래된 잠금은 멈춘 실행이 남긴 것으로 보고 무시한다


# ---------------------------------------------------------------- 진행 알림
# 단계 키·이름은 schemas에 있고, 흐름마다 어떤 순서로 도는지와 알림 구현은 여기 있다 (흐름과 순서가 한곳에).
# 이벤트는 받는 곳(sink)으로 보낸다: 명령줄은 줄로 찍고, 프론트는 기록마다 progress.jsonl, 환경세팅은
# environment_progress.jsonl을 읽는다. 흐름에 없는 단계를 알리면 오류다 (흐름과 화면 문구가 어긋나지 않게).
# 문구에는 단계 이름, 파일·묶음 이름, 숫자만 넣는다 (카드 값은 넣지 않는다).

FLOW_STAGES = {
    FLOW_ENVIRONMENT: [READ_FILES, CODE_CARDS, LLM_CARDS, SAVE_CARDS],
    FLOW_RUN: [EVIDENCE, READ_FILES, READ_REQUIREMENTS, LABELS, CODE_CHECK, LLM_JUDGMENT, VERDICT, USEFUL_INFO, FINISHED],
}


def seconds_between(start: str, end: str) -> int:
    """두 ISO 시각 사이의 초."""
    return max(0, round((datetime.datetime.fromisoformat(end) - datetime.datetime.fromisoformat(start)).total_seconds()))


class Progress:
    """흐름 하나(환경세팅 또는 묶음 하나의 실행)의 진행 알림."""

    def __init__(self, flow: str, sink: Sink, group_id: str = "", group_name: str = "") -> None:
        """flow는 FLOW_ENVIRONMENT 또는 FLOW_RUN."""
        self.flow = flow
        self.stages = FLOW_STAGES[flow]
        self.sink = sink
        self.group_id = group_id
        self.group_name = group_name
        self.stage_times: dict[str, tuple[str, bool]] = {}   # 단계 → (마지막 알림 시각, 저장된 결과를 썼는지)
        self.started_at = ""

    def emit(self, stage: str, message: str, state: State = State.RUNNING,
             current: int = 0, total: int = 0, target: str = "") -> None:
        """이벤트 하나를 보낸다. 이 흐름에 없는 단계면 오류."""
        if stage not in self.stages:
            raise ValueError(f"{self.flow} 흐름에 없는 단계: {stage}")
        event = ProgressEvent(
            flow=self.flow, group_id=self.group_id, group_name=self.group_name,
            stage=stage, stage_name=STAGE_NAMES[stage], stage_number=self.stages.index(stage) + 1,
            stage_count=len(self.stages), current=current, total=total, target=target,
            message=message, state=state, time=timestamp(),
        )
        self.started_at = self.started_at or event.time
        reused = self.stage_times.get(stage, ("", False))[1] or state is State.CACHED
        self.stage_times[stage] = (event.time, reused)
        self.sink(event)

    def timing(self) -> Timing:
        """지금까지 걸린 시간. 단계 하나의 시간은 앞 단계가 끝난 때부터 그 단계의 마지막 알림까지다
        (단계 안에서 알림 없이 일한 시간도 그 단계에 든다). 끝난 때는 지금."""
        finished_at = timestamp()
        started_at = self.started_at or finished_at
        stages, previous = [], started_at
        for stage in [stage for stage in self.stages if stage in self.stage_times]:
            last, reused = self.stage_times[stage]
            stages.append(StageTiming(stage=stage, stage_name=STAGE_NAMES[stage], started_at=previous, finished_at=last,
                                      seconds=seconds_between(previous, last), reused=reused))
            previous = last
        return Timing(started_at=started_at, finished_at=finished_at,
                      seconds=seconds_between(started_at, finished_at), stages=stages)

    def step(self, stage: str, current: int, total: int, target: str, message: str,
             state: State = State.RUNNING) -> None:
        """단계 안의 대상 하나."""
        self.emit(stage, message, state, current, total, target)

    def done(self, stage: str, message: str, state: State = State.DONE) -> None:
        """단계 하나가 끝남."""
        self.emit(stage, message, state)


class JsonLinesSink:
    """이벤트를 파일에 한 줄씩 덧붙인다 (프론트가 읽음). 여러 묶음이 동시에 써도 줄이 섞이지 않게 잠근다."""

    def __init__(self, path: Path | str) -> None:
        """path는 progress.jsonl 경로."""
        self.path = Path(path)
        self.lock = threading.Lock()

    def __call__(self, event: ProgressEvent) -> None:
        """한 줄 덧붙이기."""
        with self.lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as file:
                file.write(event.model_dump_json() + "\n")


def both(*sinks: Sink) -> Sink:
    """여러 곳으로 보내는 sink."""
    def send(event: ProgressEvent) -> None:
        """모든 곳에 보낸다."""
        for sink in sinks:
            sink(event)
    return send



def event_line(event: ProgressEvent) -> str:
    """명령줄에 찍을 한 줄."""
    group = f"[{event.group_name}] " if event.group_name else ""
    count = f" ({event.current}/{event.total})" if event.total else ""
    return f"{group}{event.stage_number}/{event.stage_count} {event.stage_name}{count}: {event.message} [{event.state}]"


# ---------------------------------------------------------------- 환경세팅

EXTRACT_CACHE_DIR = "extracts"   # 작업 폴더 안: 분석 기록의 공고 파일 추출 결과 (파일 해시로 다시 씀)


class EnvironmentNotReady(Exception):
    """회사 자료 기초 정리(환경세팅) 카드가 없거나 정리 중이라 분석하지 않음. 메시지를 그대로 진행 알림에 남긴다."""


class NoNoticeDocument(Exception):
    """읽을 수 있는 공고문·제안요청서가 없어 판정하지 않음. 메시지를 그대로 진행 알림에 남긴다."""


class EnvironmentBusy(Exception):
    """다른 사람이 환경세팅 중."""


def source_fingerprint(source_dir: Path | str, rules: Rules) -> str:
    """환경세팅이 읽는 자료 파일들(검토할 공고 폴더 제외)의 이름·크기·수정 시각 해시."""
    source_dir = Path(source_dir)
    lines = []
    for file in list_local_files(source_dir):
        name = relative_name(file, source_dir)
        if source_role_of(name, rules) in (None, TARGET_NOTICES):
            continue
        status = file.stat()
        lines.append(f"{name}|{status.st_size}|{status.st_mtime_ns}")
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()[:16]


def rules_fingerprint(rules: Rules) -> str:
    """규칙 전체(사용자 설정을 덮어쓴 값)와 스키마 판의 해시. 저장하는 카드 모양이 바뀌어도 다시 만들게 한다."""
    return hashlib.sha256(f"{SCHEMA_VERSION}|{rules.model_dump_json()}".encode("utf-8")).hexdigest()[:16]


def build_environment(
    source_dir: Path | str, store_dir: Path | str, rules: Rules, report: Progress,
    provider_for: Callable[[str], LLMProvider] | None = None, user: str = "", refresh: bool = False,
) -> EnvironmentInfo:
    """환경세팅 전체 (모듈 설명의 1~4). provider_for가 None이면 LLM을 부르지 않는다.
    같은 내용의 LLM 결과가 이미 있으면 쓰고, refresh면 무시하고 다시 부른다.

    다른 사람이 환경세팅 중이면(잠금 파일) EnvironmentBusy.
    """
    lock = Path(store_dir) / LOCK_FILE
    if lock.exists():
        age = datetime.datetime.now() - datetime.datetime.fromtimestamp(lock.stat().st_mtime)
        if age < datetime.timedelta(hours=LOCK_HOURS):
            raise EnvironmentBusy(f"다른 사람이 환경세팅 중: {lock.read_text(encoding='utf-8').strip()}")
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text(f"{user} {timestamp()}", encoding="utf-8")
    try:
        return build_environment_unlocked(source_dir, store_dir, rules, report, provider_for, user, refresh)
    finally:
        lock.unlink(missing_ok=True)


def build_environment_unlocked(
    source_dir: Path | str, store_dir: Path | str, rules: Rules, report: Progress,
    provider_for: Callable[[str], LLMProvider] | None, user: str, refresh: bool,
) -> EnvironmentInfo:
    """잠금 안에서 하는 환경세팅."""
    read_source_folder(source_dir, store_dir, rules, report)

    # 연혁을 먼저 부른다: A2가 보낼 절은 연혁 결과가 반영된 카드로 정하므로, 순서가 바뀌면 다음 실행에 A2 요청이
    # 달라져 다시 부르게 된다.
    history = llm_requests(store_dir, rules, {"history"})
    report.done(CODE_CARDS, f"코드 카드를 만들고 연혁 AI 요청 {len(history)}개를 모음")
    usage: list[str] = []
    _, refused = run_requests(store_dir, history, provider_for, report, LLM_CARDS, refresh=refresh, usage=usage)
    rest = llm_requests(store_dir, rules, {"requirements", "proposals"})
    _, rest_refused = run_requests(store_dir, rest, provider_for, report, LLM_CARDS, refresh=refresh, usage=usage)
    refused += rest_refused
    builds = build_all_cards(store_dir, rules)
    pending = [item for build in builds.values() for item in build.pending_llm]
    report.done(LLM_CARDS, f"AI 미실행 {len(pending)}개, 거절 {len(refused)}개" if pending or refused else "AI 정리 끝",
                State.WAITING if pending else State.DONE)

    report.emit(SAVE_CARDS, "카드 저장 중")
    save_all_cards(store_dir, builds)
    info = EnvironmentInfo(
        built_at=timestamp(),
        built_by=user,
        source_dir=str(Path(source_dir).resolve()),
        source_fingerprint=source_fingerprint(source_dir, rules),
        rules_fingerprint=rules_fingerprint(rules),
        card_counts={collection: len(build.cards) for collection, build in builds.items()},
        llm=LLMUsage(pending=pending, refused=refused, calls=usage),
        timing=report.timing(),
    )
    write_model(Path(store_dir) / ENVIRONMENT_FILE, info)
    report.done(SAVE_CARDS, "카드 저장: " + ", ".join(f"{name} {count}" for name, count in info.card_counts.items()))
    return info


def load_environment_info(store_dir: Path | str) -> EnvironmentInfo | None:
    """environment.json. 환경세팅을 하지 않았거나 예전 모양이면 None (다시 만들게 된다)."""
    try:
        return read_model(Path(store_dir) / ENVIRONMENT_FILE, EnvironmentInfo)
    except ValidationError:   # 스키마가 바뀌기 전에 만든 환경세팅
        return None


def environment_status(store_dir: Path | str, rules: Rules, source_dir: Path | str | None = None) -> list[str]:
    """저장한 카드를 그대로 써도 되는지. 다시 실행해야 할 이유들 (없으면 빈 목록).

    source_dir는 이 컴퓨터에서의 자료 폴더 위치다 (공유 드라이브는 컴퓨터마다 드라이브 문자가 다를 수 있음).
    주지 않으면 환경세팅한 컴퓨터의 위치를 쓴다.
    """
    info = load_environment_info(store_dir)
    if info is None:
        return ["환경세팅을 아직 하지 않음"]
    reasons = []
    source = Path(source_dir) if source_dir else Path(info.source_dir)
    if not source.is_dir():
        reasons.append(f"자료 폴더가 없음: {source}")
    elif source_fingerprint(source, rules) != info.source_fingerprint:
        reasons.append("자료 파일이 바뀜 (추가·삭제·수정)")
    if rules_fingerprint(rules) != info.rules_fingerprint:
        reasons.append("규칙이나 폴더 설정이 바뀜")
    return reasons


JUDGMENT_REFRESH = "judgment"
REFRESH_STAGES = {LABELS: "요구 분류", JUDGMENT_REFRESH: "AI 판정"}


class AlreadyAnalyzed(Exception):
    """이미 자동 판정이 있는 기록 (다시 분석은 새 기록으로)."""


def folder_groups(folder: Path | str) -> list[tuple[str, list[Path]]]:
    """폴더 안의 공고 묶음들: 하위 폴더 하나가 묶음 하나("폴더/하위 폴더"), 폴더 바로 아래 파일들은 폴더 이름의 묶음 하나.

    그래서 공고 하나의 파일만 든 폴더를 주면 묶음 하나, 공고마다 하위 폴더로 나눠 둔 폴더를 주면 여러 묶음이다.
    """
    folder = Path(folder)
    if not folder.is_dir():
        return []
    groups = []
    direct = [file for file in sorted(folder.iterdir()) if file.is_file() and not file.name.startswith((".", "~$"))]
    if direct:
        groups.append((folder.name, direct))
    for subfolder in sorted(path for path in folder.iterdir() if path.is_dir()):
        files = list_local_files(subfolder)
        if files:
            groups.append((f"{folder.name}/{subfolder.name}", files))
    return groups


def folder_choices(workspace_dir: Path | str, folder: Path | str) -> list[FolderGroup]:
    """폴더 안의 공고 목록 (고르기 전, 기록을 만들지 않음): 파일, 읽지 못하는 형식, 받은 시각, 이미 넣은 기록.
    이미 넣은 기록은 이름이 같은 기록 (화면에서 올린 기록은 폴더 이름 없이 공고 폴더 이름만 쓰므로 그것도 같은 것으로 봄)."""
    folder = Path(folder)
    records: dict[str, list[FolderRecord]] = {}
    for summary in list_records(workspace_dir):
        records.setdefault(summary.record.name, []).append(
            FolderRecord(record_id=summary.record.record_id, status=summary.status))
    choices = []
    for name, files in folder_groups(folder):
        base = folder / name.split("/", 1)[1] if "/" in name else folder   # 하위 폴더, 또는 폴더 바로 아래 파일들
        latest = max(file.stat().st_mtime for file in files)
        choices.append(FolderGroup(
            name=name, files=[relative_name(file, base) for file in files],
            unsupported=[relative_name(file, base) for file in files if detect_format(file) == "unknown"],
            modified_at=datetime.datetime.fromtimestamp(latest).isoformat(timespec="seconds"),
            records=records.get(name, []) + (records.get(name.split("/", 1)[1], []) if "/" in name else [])))
    return choices


def add_chosen_groups(workspace_dir: Path | str, folder: Path | str, names: list[str], user: str = "") -> list[HistoryRecord]:
    """폴더 안에서 고른 공고만 기록으로 넣는다 (분석 대기). 고른 것이 없거나 폴더에 없는 이름이 있으면 ValueError."""
    groups = dict(folder_groups(folder))
    if not names:
        raise ValueError("넣을 공고를 고르세요 (폴더 전체를 한꺼번에 넣지 않음)")
    unknown = [name for name in names if name not in groups]
    if unknown:
        raise ValueError(f"폴더에 없는 공고: {', '.join(unknown)} (목록을 다시 읽으세요)")
    return [add_record(workspace_dir, name, groups[name], user) for name in dict.fromkeys(names)]


def startup_status(
    workspace_dir: Path | str, rules: Rules, source_dir: Path | str | None, login: tuple[bool, str],
    base_rules: Rules,
) -> StartupStatus:
    """처음 실행 때 확인할 것 (화면이 켜질 때): LLM 로그인 → 자료 폴더 → 팀 설정 → 회사 자료 기초 정리.

    팀 설정은 틀린 설정(모르는 역할, 같은 폴더를 가리키는 역할 등)만 막는다. 자료 폴더 안에 없는 역할 폴더
    (예: 지난 제안서가 아직 없음)는 자료 폴더 설명에 알리기만 한다 (있는 자료로 기초 정리를 할 수 있음).
    기초 정리(환경세팅)는 아직 안 했거나, 자료·설정이 바뀌었거나, LLM 정리가 남았으면 필요하다.
    앞의 셋이 다 됐을 때만 needs_build다 (로그인 전에 시작하면 LLM 부분이 비어 다시 해야 함). base_rules는 config.toml의 기본 규칙.
    """
    saved = load_settings(workspace_dir)
    settings_problems = check_settings(saved, base_rules)
    missing_folders = [problem for problem in check_settings(saved, base_rules, source_dir)
                       if problem not in settings_problems] if source_dir else []
    checks = [StartupCheck(name=LOGIN_CHECK, ok=login[0],
                           message=login[1] if login[0] else f"{login[1]}: 로그인하세요")]
    source_ok = bool(source_dir) and Path(source_dir).is_dir()
    notes = f" (참고: {' / '.join(missing_folders)})" if missing_folders else ""
    checks.append(StartupCheck(name=SOURCE_CHECK, ok=source_ok, message=f"{source_dir}{notes}" if source_ok else (
        f"자료 폴더가 없음: {source_dir}" if source_dir else "내 컴퓨터 설정에서 자료 폴더(회사 자료 원문 폴더)를 정하세요")))
    checks.append(StartupCheck(name=SETTINGS_CHECK, ok=not settings_problems,
                               message="문제 없음" if not settings_problems else " / ".join(settings_problems)))
    info = load_environment_info(workspace_dir)
    reasons = environment_status(workspace_dir, rules, source_dir) if info else []
    left = (info.llm.pending + info.llm.refused) if info else []
    if info is None:
        environment = StartupCheck(name=ENVIRONMENT_CHECK, ok=False, message="아직 안 함")
    elif reasons:
        environment = StartupCheck(name=ENVIRONMENT_CHECK, ok=False, message="다시 필요: " + ", ".join(reasons))
    elif left:
        environment = StartupCheck(name=ENVIRONMENT_CHECK, ok=False, message=f"AI 정리가 {len(left)}개 남음")
    else:
        environment = StartupCheck(name=ENVIRONMENT_CHECK, ok=True,
                                   message=f"최신 ({info.built_at}, 카드 {sum(info.card_counts.values())}개)")
    checks.append(environment)
    first_problem = next((check for check in checks if not check.ok), None)
    return StartupStatus(
        ready=first_problem is None, checks=checks,
        next_step=f"{first_problem.name}: {first_problem.message}" if first_problem else "공고를 올려 분석할 수 있음",
        needs_build=first_problem is environment,
    )


def run_record(
    workspace_dir: Path | str, record: HistoryRecord, rules: Rules, company: CompanyCards,
    provider_for: Callable[[str], LLMProvider] | None, report: Progress, environment_notes: list[str],
    refresh: set[str], cancel: threading.Event | None = None,
) -> JudgmentReport | None:
    """기록 하나를 판정한다 (모듈 설명의 1~8, 근거 준비는 run_records가 이미 함). 오류가 나면 진행 알림에 남기고 None.
    cancel이 켜지면 단계 사이·AI 요청마다(기다리는 claude -p는 끄고) 멈추고 진행 알림에 취소로 남긴다 (보고서 없음)."""
    directory = record_dir(workspace_dir, record.record_id)
    usage: list[str] = []
    current_cancel.set(cancel)   # 이 스레드에서 부르는 AI 요청이 취소를 본다
    try:
        stop_if_cancelled()
        upload = directory / UPLOAD_DIR
        named_files = [(file, f"{record.name}/{file.relative_to(upload).as_posix()}") for file in list_local_files(upload)]
        input_store = directory / INPUT_STORE_DIR
        read_named_files(named_files, input_store, rules, lambda name: TARGET_NOTICES, report, read_targets=True,
                     extract_cache=Path(workspace_dir) / EXTRACT_CACHE_DIR)

        documents = load_documents_by_type(input_store, set(rules.requirements.notice_document_types))
        if not documents:   # 빈 요구로 판정하면 사실과 다른 판정(조건부 권장 등)이 나온다
            raise NoNoticeDocument(f"공고 파일을 읽지 못해 판정하지 않음: 올린 파일 {len(named_files)}개 가운데 읽은 "
                                   "공고문·제안요청서가 없음 (파일이 깨졌거나 제출서식만 있음). 파일을 확인하고 다시 올리세요")
        group = make_group(record.name, documents, rules)
        stop_if_cancelled()
        cards, unread = read_group_requirements(group, rules)
        report.done(READ_REQUIREMENTS, f"공고 문서 {len(group.documents)}개에서 요구 {len(cards)}개")

        label_requests = [part.request for part in requirement_label_parts(record.name, cards, rules)]
        label_refused: list[str] = []
        if label_requests:
            _, label_refused = run_requests(workspace_dir, label_requests, provider_for, report, LABELS,
                                            refresh=LABELS in refresh, usage=usage)
        cards, label_pending, label_problems = label_group_requirements(workspace_dir, record.name, cards, rules)
        report.done(LABELS, "요구 종류를 AI 없이 모두 정함" if not label_requests else
                    ("요구 종류 AI 미실행" if label_pending else "요구 종류 반영"),
                    State.WAITING if label_pending else State.DONE)

        stop_if_cancelled()
        environment = load_environment_info(workspace_dir)
        result = judge_group(record.record_id, record.name, cards, find_notice_date(group.documents, rules), company,
                             rules, workspace_dir, provider_for, report, environment.built_at if environment else "",
                             refresh=JUDGMENT_REFRESH in refresh, usage=usage)
        notes = [f"요구를 읽지 못한 문서: {name}" for name in unread]
        notes += [f"{name}: {reason}" for name, reason in group.skipped]
        notes += [f"{problem} ({card_id})" for card_id, problem in label_problems]
        llm = LLMUsage(pending=label_pending + result.llm.pending, refused=label_refused + result.llm.refused, calls=usage)
        result = result.model_copy(update={"llm": llm, "problems": notes + result.problems, "timing": report.timing(),
                                           "environment_notes": environment_notes})
        stop_if_cancelled()   # 판정이 끝났어도 보고서를 쓰기 전에 취소했으면 남기지 않는다
        write_model(directory / REPORT_FILE, result)
        report.done(FINISHED, f"판정: {result.verdict}")
        return result
    except Cancelled:
        report.emit(FINISHED, "사람이 분석을 취소함", State.CANCELLED)
        return None
    except NoNoticeDocument as error:
        report.emit(FINISHED, str(error), State.FAILED)
        return None
    except Exception as error:  # 한 기록의 실패가 다른 기록을 멈추지 않게 한다
        report.emit(FINISHED, f"오류: {type(error).__name__}: {error}", State.FAILED)
        return None


def environment_progress(workspace_dir: Path | str, sink: Sink) -> Progress:
    """환경세팅 진행 알림: sink와 작업 폴더의 environment_progress.jsonl (프론트가 읽음)에 함께 보낸다."""
    path = Path(workspace_dir) / ENVIRONMENT_PROGRESS_FILE
    path.unlink(missing_ok=True)
    return Progress(FLOW_ENVIRONMENT, both(sink, JsonLinesSink(path)))


def record_progress(workspace_dir: Path | str, record: HistoryRecord, sink: Sink) -> Progress:
    """기록 하나의 실행 진행 알림: sink와 기록 폴더의 progress.jsonl에 함께 보낸다 (새로 시작)."""
    path = record_dir(workspace_dir, record.record_id) / PROGRESS_FILE
    path.unlink(missing_ok=True)
    return Progress(FLOW_RUN, both(sink, JsonLinesSink(path)), record.record_id, record.name)


def refresh_environment(
    workspace_dir: Path | str, rules: Rules, source_dir: Path | str | None,
    provider_for: Callable[[str], LLMProvider] | None, sink: Sink, user: str,
) -> list[str]:
    """환경세팅 카드가 오래됐으면 자동으로 갱신한다. 돌려주는 값: 보고서에 남길 환경세팅 메모.

    카드가 아직 없는데 자료 폴더도 없거나, 다른 곳에서 기초 정리가 도는 중이면 EnvironmentNotReady
    (빈 카드나 정리 중인 카드로 판정하면 사실과 다른 판정이 나온다). 카드가 있고 자료 폴더만 없으면 저장된 카드로 분석한다.
    """
    reasons = environment_status(workspace_dir, rules, source_dir)
    if not reasons:
        return []
    info = load_environment_info(workspace_dir)
    source = Path(source_dir) if source_dir else (Path(info.source_dir) if info else None)
    if source is None or not source.is_dir():
        if info is None:
            raise EnvironmentNotReady("회사 자료 기초 정리를 하지 않아 분석하지 않음: 자료 폴더가 없음. "
                                      "설정에서 자료 폴더를 정하고 기초 정리를 마친 뒤 다시 시작하세요")
        return [f"환경세팅을 갱신하지 못해 저장된 카드로 분석함 (자료 폴더 없음): {', '.join(reasons)}"]
    try:
        build_environment(source, workspace_dir, rules, environment_progress(workspace_dir, sink), provider_for, user)
    except EnvironmentBusy as error:
        raise EnvironmentNotReady(f"회사 자료 기초 정리가 도는 중이라 분석하지 않음: {error}. "
                                  "정리가 끝난 뒤 다시 시작하세요") from error
    return [f"분석 전에 환경세팅을 자동으로 갱신함: {', '.join(reasons)}"]


def record_refresh(record: HistoryRecord, refresh: set[str] | None) -> set[str]:
    """기록 하나에서 다시 부를 단계: 다시 분석한 기록이면 전부, 아니면 준 것만."""
    return set(REFRESH_STAGES) if record.source_record else set(refresh or ())


class AnalysisSlots:
    """이 서버(프로세스) 전체에서 동시에 분석하는 기록 수를 지킨다.

    화면은 공고를 올릴 때마다 따로 분석을 시작하므로(POST /records/start 여러 번), 시작 요청마다 한도를 두면
    합쳐서 한도를 넘는다. 그래서 모든 시작 요청이 이 자리 하나를 나눠 쓴다. 자리가 없으면 기다리고(근거 준비만 끝난 상태),
    기다리는 동안 취소하면 바로 나간다(분석은 시작하자마자 취소로 끝남).
    """

    def __init__(self) -> None:
        self.running = 0
        self.condition = threading.Condition()

    def wait_for_turn(self, limit: int, cancel: threading.Event | None) -> None:
        """자리가 날 때까지 기다렸다가 하나를 차지한다."""
        with self.condition:
            while self.running >= max(limit, 1) and not (cancel and cancel.is_set()):
                self.condition.wait(CANCEL_CHECK_SECONDS)
            self.running += 1

    def leave(self) -> None:
        """자리를 비운다."""
        with self.condition:
            self.running -= 1
            self.condition.notify_all()


ANALYSIS_SLOTS = AnalysisSlots()


def run_records(
    workspace_dir: Path | str, record_ids: list[str], rules: Rules,
    provider_for: Callable[[str], LLMProvider] | None, sink: Sink, source_dir: Path | str | None = None,
    refresh: set[str] | None = None, user: str = "", max_parallel: int = 0,
    cancels: dict[str, threading.Event] | None = None,
) -> dict[str, JudgmentReport | None]:
    """기록들을 동시에 판정한다. 기록 ID → 보고서.
    동시에 도는 수는 max_parallel(내 컴퓨터 설정), 0이면 config judgment.max_parallel_groups.
    이 한도는 이 서버 전체에서 지킨다 (여러 번 나눠 시작한 분석도 합쳐서, ANALYSIS_SLOTS).

    시작하기 전에 환경세팅 카드가 오래됐으면(자료 파일·설정이 바뀜, 또는 아직 없음) 자동으로 갱신한다
    (바뀐 파일만 다시 읽고, 같은 내용의 LLM 결과는 다시 쓴다). source_dir는 이 컴퓨터에서의 자료 폴더 위치이고,
    주지 않으면 환경세팅한 위치를 쓴다. 자료 폴더가 없어 갱신할 수 없으면 저장된 카드로 분석하고 보고서에 남긴다.
    카드가 아직 없거나(기초 정리를 안 함) 다른 곳에서 기초 정리가 도는 중이면 모든 기록을 오류로 끝내고 EnvironmentNotReady. 이미 자동 판정이 있는 기록이 섞여 있으면 하나도 돌리지 않고 AlreadyAnalyzed.
    cancels는 기록 ID → 취소 신호 (켜면 그 기록만 멈추고 취소로 남김. 다른 기록은 계속).
    다시 분석한 기록(source_record가 있음)은 refresh와 상관없이 공고 LLM(요구 분류, LLM 판정)을 저장본 없이 다시 부른다
    (같은 공고·같은 설정이면 저장본이 그대로 맞아 이전 판정을 되풀이할 뿐이므로). 파일 추출 저장본과 회사 카드는 그대로 쓴다.
    """
    records = [load_record(workspace_dir, record_id) for record_id in record_ids]
    for record in records:
        if (record_dir(workspace_dir, record.record_id) / REPORT_FILE).exists():
            raise AlreadyAnalyzed(f"이미 분석한 기록: {record.record_id} (다시 분석은 새 기록으로)")
    reports = {record.record_id: record_progress(workspace_dir, record, sink) for record in records}
    for report in reports.values():
        report.emit(EVIDENCE, "환경세팅 카드가 최신인지 확인하는 중")

    def forward(event: ProgressEvent) -> None:
        """환경세팅 갱신의 진행을 기록마다 근거 준비 단계로 보여 준다."""
        for report in reports.values():
            report.emit(EVIDENCE, f"환경세팅 갱신 중 ({event.stage_number}/{event.stage_count} {event.stage_name}): "
                                  f"{event.message}", State.RUNNING, event.current, event.total, event.target)

    try:
        notes = refresh_environment(workspace_dir, rules, source_dir, provider_for, both(sink, forward), user)
        for report in reports.values():
            if notes:
                report.done(EVIDENCE, notes[0])
            else:
                report.done(EVIDENCE, "저장된 근거 사용 (환경세팅이 최신)", State.CACHED)
        company = CompanyCards(load_all_cards(workspace_dir))
    except Exception as error:
        message = str(error) if isinstance(error, EnvironmentNotReady) else f"오류: {type(error).__name__}: {error}"
        for report in reports.values():
            report.emit(FINISHED, message, State.FAILED)
        raise
    limit = max_parallel or rules.judgment.max_parallel_groups

    def run_in_turn(record: HistoryRecord) -> JudgmentReport | None:
        """자리가 나면 기록 하나를 분석한다."""
        cancel = (cancels or {}).get(record.record_id)
        ANALYSIS_SLOTS.wait_for_turn(limit, cancel)
        try:
            return run_record(workspace_dir, record, rules, company, provider_for, reports[record.record_id], notes,
                              record_refresh(record, refresh), cancel)
        finally:
            ANALYSIS_SLOTS.leave()

    with ThreadPoolExecutor(max_workers=max(len(records), 1)) as pool:   # 한도는 ANALYSIS_SLOTS가 지킨다
        futures = {record.record_id: pool.submit(run_in_turn, record) for record in records}
        return {record_id: future.result() for record_id, future in futures.items()}
