"""로컬 API 서버: 프론트가 부르는 요청을 받아 기존 함수(환경세팅, 분석, 보고서, 검토, 설정)를 부른다.

`python -m bidkit serve`로 이 컴퓨터 안(127.0.0.1)에서만 연다. 팀원마다 자기 컴퓨터에서 띄우고,
작업 폴더(공유 드라이브)를 같이 쓴다. 응답 모양은 schemas의 모델 그대로다 (handover/schemas와 같음).

- 오래 걸리는 일(환경세팅, 분석)은 요청을 받으면 바로 "시작함"을 돌려주고 서버 안에서 따로 돈다.
  프론트는 진행 알림(/environment/progress, /records/{id}/progress)을 몇 초마다 다시 읽는다.
- LLM은 이 컴퓨터의 Claude Code 구독으로 부른다. llm=true로 시작할 때 로그인이 안 됐으면 409로 거절한다
  (화면은 /llm/status를 보여 주고 /llm/login으로 로그인 창을 연다. 계정을 바꿀 때는 /llm/logout).
- 오류: 없는 기록은 404, 틀린 요청·설정은 400, 지금 할 수 없는 일(로그인 필요, 이미 도는 중, 이미 분석함)은 409.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ValidationError

from .config import (
    DEFAULT_CONFIG_PATH,
    LocalSettings,
    LocalSettingsView,
    Rules,
    SettingProblem,
    TeamSettingsView,
    WorkspaceSettings,
    current_user,
    default_workspace,
    load_local_settings,
    load_rules,
    load_settings,
    local_setting_fields,
    local_settings_problems,
    save_local_settings,
    save_settings,
    settings_problems,
    team_setting_fields,
    team_values,
)
from .judging.records import (
    OLD_FORMAT,
    RECORD_ID_PATTERN,
    REPORT_FILE,
    WAITING,
    RecordBusy,
    add_record,
    copy_record,
    delete_record,
    list_records,
    load_record,
    load_report,
    load_reviews,
    record_dir,
    save_review,
)
from .llm_client import login_status, logout, make_provider
from .schemas import (
    ENVIRONMENT_PROGRESS_FILE,
    PROGRESS_FILE,
    EnvironmentInfo,
    FolderGroup,
    HistoryRecord,
    JudgmentReport,
    ProgressEvent,
    QualitativeRating,
    RecordSummary,
    Review,
    StartupStatus,
    Verdict,
    read_lines,
    unique_path,
)
from .workflows import (
    REFRESH_STAGES,
    EnvironmentBusy,
    EnvironmentNotReady,
    add_chosen_groups,
    build_environment,
    environment_progress,
    environment_status,
    folder_choices,
    load_environment_info,
    run_records,
    startup_status,
)

HOST = "127.0.0.1"   # 이 컴퓨터 안에서만 (다른 컴퓨터는 접속할 수 없음)
DEFAULT_PORT = 8765
LOCAL_ORIGINS = r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"   # 이 컴퓨터에서 연 프론트만 (개발 서버, exe 안의 화면)

ProviderFactory = Callable[[Rules], Callable[[str], object]]
LoginCheck = Callable[[Rules], tuple[bool, str]]
LogoutCommand = Callable[[Rules], str]


# ---------------------------------------------------------------- 요청·응답 모양 (그 밖은 schemas의 모델)

class Message(BaseModel):
    """짧은 답."""
    message: str


class LoginStatus(BaseModel):
    """LLM을 부를 준비가 됐는지."""
    ready: bool
    message: str
    provider: str                  # claude_code (구독) / api


class FolderDialogRequest(BaseModel):
    """폴더 고르기 창."""
    title: str = "폴더 고르기"
    initial: str = ""              # 처음 열 폴더 (없으면 창의 기본 위치)


class FolderDialogResult(BaseModel):
    """고른 폴더. 사용자가 창을 닫았으면 빈 글자."""
    path: str


# 이 컴퓨터의 폴더 고르기 창 (tkinter). 서버 스레드에서 Tk를 띄우지 않도록 따로 된 파이썬 프로세스에서 연다.
# 창이 브라우저 뒤에 숨지 않게 맨 위로 띄운다. 고른 경로는 UTF-8 JSON 한 줄로 받는다.
FOLDER_DIALOG_SCRIPT = """
import json, sys, tkinter
from tkinter import filedialog
request = json.loads(sys.argv[1])
root = tkinter.Tk()
root.withdraw()
root.attributes("-topmost", True)
path = filedialog.askdirectory(parent=root, title=request["title"], initialdir=request["initial"] or None, mustexist=True)
root.destroy()
sys.stdout.buffer.write(json.dumps({"path": path or ""}).encode("utf-8"))
"""


class JobState(BaseModel):
    """서버 안에서 따로 도는 일 하나의 상태."""
    state: Literal["idle", "running", "done", "failed"] = "idle"
    message: str = ""


class EnvironmentView(BaseModel):
    """환경세팅 정보와 상태."""
    info: EnvironmentInfo | None   # 아직 안 했으면 없음
    stale_reasons: list[str]       # 다시 돌려야 하는 이유 (없으면 그대로 써도 됨)
    job: JobState


class StartupView(BaseModel):
    """처음 실행 확인과 기초 정리(환경세팅) 상태."""
    status: StartupStatus
    job: JobState                  # 기초 정리가 도는지 (running이면 /environment/progress로 진행)
    started_build: bool = False    # 이번 요청으로 기초 정리를 시작했는지


class BuildRequest(BaseModel):
    """환경세팅 시작."""
    llm: bool = True
    refresh: bool = False          # 저장된 LLM 결과를 무시하고 다시 부름


class FolderRequest(BaseModel):
    """폴더에서 고른 공고 넣기."""
    folder: str = ""               # 비우면 자료 폴더 안의 검토할 공고 폴더
    names: list[str] = []          # 고른 공고 이름들 (GET /records/folder/groups의 name). 꼭 하나 이상


class StartRequest(BaseModel):
    """분석 시작."""
    record_ids: list[str] = []
    waiting: bool = False          # 아직 분석하지 않은 기록 전부
    llm: bool = True
    refresh: list[Literal["labels", "judgment"]] = []


class ReviewRequest(BaseModel):
    """사람의 검토."""
    final_verdict: Verdict
    reason: str = ""               # 자동 판정과 다르면 꼭
    ratings: dict[str, QualitativeRating] = {}
    memo: str = ""


# ---------------------------------------------------------------- 서버

class Jobs:
    """서버 안에서 따로 도는 일들 (환경세팅 하나, 분석 중인 기록들). background가 False면 그 자리에서 돈다 (테스트)."""

    def __init__(self, background: bool = True) -> None:
        self.background = background
        self.lock = threading.Lock()
        self.environment = JobState()
        self.records: set[str] = set()
        self.cancels: dict[str, threading.Event] = {}   # 분석 중인 기록 ID → 취소 신호

    def start(self, work: Callable[[], None]) -> None:
        """일 하나를 시작한다."""
        if self.background:
            threading.Thread(target=work, daemon=True).start()
        else:
            work()


def create_app(
    store: Path | str | None = None, config: Path = DEFAULT_CONFIG_PATH, background: bool = True,
    provider_factory: ProviderFactory | None = None, login_check: LoginCheck | None = None,
    logout_command: LogoutCommand | None = None,
) -> FastAPI:
    """API 앱. store를 주지 않으면 요청마다 내 컴퓨터 설정의 작업 폴더를 쓴다.
    provider_factory, login_check, logout_command는 테스트에서 가짜 LLM을 넣을 때 쓴다."""
    app = FastAPI(title="bidkit API", description="제안서 공고 진입 판단 백엔드 (이 컴퓨터 안에서만)")
    app.add_middleware(CORSMiddleware, allow_origin_regex=LOCAL_ORIGINS, allow_methods=["*"], allow_headers=["*"])
    jobs = Jobs(background)
    app.state.jobs = jobs   # 테스트가 "도는 중"을 흉내 낼 때 쓴다
    make_providers = provider_factory or (lambda rules: (lambda task: make_provider(rules, task)))
    check_login = login_check or login_status
    run_logout = logout_command or logout

    def workspace() -> Path:
        """작업 폴더."""
        return Path(store) if store else Path(default_workspace())

    def rules() -> Rules:
        """지금 규칙 (팀 설정을 덮은 것. 요청마다 다시 읽어 바뀐 설정이 바로 쓰이게)."""
        return load_rules(config, workspace())

    def record_folder(record_id: str) -> Path:
        """기록 폴더 (ID 모양이 틀리거나 기록이 없으면 404)."""
        if not RECORD_ID_PATTERN.fullmatch(record_id):
            raise HTTPException(404, f"기록 없음: {record_id}")
        try:
            load_record(workspace(), record_id)
        except FileNotFoundError as error:
            raise HTTPException(404, str(error)) from error
        return record_dir(workspace(), record_id)

    def providers(current: Rules, use_llm: bool):
        """llm이면 로그인을 확인한 제공자 (안 됐으면 409), 아니면 None."""
        if not use_llm:
            return None
        ready, message = check_login(current)
        if not ready:
            raise HTTPException(409, f"AI를 부를 수 없음: {message} (/llm/login으로 로그인)")
        return make_providers(current)

    def start_build(current: Rules, source: str, provider_for, refresh: bool = False) -> bool:
        """환경세팅(회사 자료 기초 정리)을 서버 안에서 시작한다. 이미 도는 중이면 False."""
        with jobs.lock:
            if jobs.environment.state == "running":
                return False
            jobs.environment = JobState(state="running", message="환경세팅 중")
        folder, user = workspace(), current_user()

        def work() -> None:
            try:
                info = build_environment(source, folder, current, environment_progress(folder, lambda event: None),
                                         provider_for, user, refresh)
                jobs.environment = JobState(state="done", message=f"환경세팅 끝 ({info.built_at})")
            except EnvironmentBusy as error:
                jobs.environment = JobState(state="failed", message=str(error))
            except Exception as error:   # 서버는 멈추지 않고 이유를 남긴다
                jobs.environment = JobState(state="failed", message=f"{type(error).__name__}: {error}")

        jobs.start(work)
        return True

    def startup(start: bool) -> StartupView:
        """처음 실행 확인. start면 기초 정리만 남았을 때 자동으로 시작한다 (LLM 포함, 저장된 결과는 다시 씀)."""
        current, source = rules(), load_local_settings().source_dir
        status = startup_status(workspace(), current, source or None, check_login(current), load_rules(config))
        started = False
        if start and status.needs_build and jobs.environment.state != "running":
            started = start_build(current, source, make_providers(current))
            if started:   # 그 자리에서 돈 경우(테스트) 끝난 상태로 다시 본다
                status = startup_status(workspace(), current, source or None, check_login(current), load_rules(config))
        return StartupView(status=status, job=jobs.environment, started_build=started)

    # ------------------------------------------------------------ 처음 실행

    @app.get("/startup", response_model=StartupView, tags=["처음 실행"])
    def get_startup() -> StartupView:
        """처음 실행 확인 (바꾸지 않음): LLM 로그인 → 자료 폴더 → 팀 설정 → 회사 자료 기초 정리. 화면은 몇 초마다 다시 읽는다."""
        return startup(start=False)

    @app.post("/startup", response_model=StartupView, tags=["처음 실행"])
    def post_startup() -> StartupView:
        """화면이 켜질 때 한 번 부른다. 확인하고, 기초 정리만 남았으면 자동으로 시작한다 (started_build).
        로그인·자료 폴더·팀 설정이 안 됐으면 시작하지 않고 next_step에 할 일을 알린다."""
        return startup(start=True)

    # ------------------------------------------------------------ LLM 로그인

    @app.get("/llm/status", response_model=LoginStatus, tags=["LLM"])
    def llm_status() -> LoginStatus:
        """LLM을 부를 준비가 됐는지 (토큰을 쓰지 않음)."""
        current = rules()
        ready, message = check_login(current)
        return LoginStatus(ready=ready, message=message, provider=current.llm.provider)

    @app.post("/llm/login", response_model=Message, tags=["LLM"])
    def llm_login() -> Message:
        """Claude Code 구독 로그인 창을 연다 (브라우저에서 마치면 /llm/status가 ready가 됨)."""
        current = rules()
        if current.llm.provider != "claude_code":
            raise HTTPException(400, "API 제공자는 로그인 대신 ANTHROPIC_API_KEY를 씀")
        flags = subprocess.CREATE_NEW_CONSOLE if os.name == "nt" else 0   # 로그인 안내가 보이는 창
        try:
            subprocess.Popen([current.llm.claude_code_command, "auth", "login"], stdin=subprocess.DEVNULL,
                             creationflags=flags)
        except FileNotFoundError as error:
            raise HTTPException(409, f"Claude Code가 없음: {current.llm.claude_code_command}") from error
        return Message(message="로그인 창을 열었음. 브라우저에서 로그인을 마친 뒤 /llm/status로 확인")

    @app.post("/llm/logout", response_model=Message, tags=["LLM"])
    def llm_logout() -> Message:
        """Claude Code 구독 로그아웃 (계정을 바꿀 때. 다시 쓰려면 /llm/login). 이 컴퓨터의 Claude Code 전체가 로그아웃되므로
        (터미널에서 쓰는 Claude Code도) 화면은 누르기 전에 사람에게 확인받는다.
        이 서버에서 분석이나 기초 정리가 도는 중이면 409 (도는 AI 요청이 실패하므로)."""
        current = rules()
        if current.llm.provider != "claude_code":
            raise HTTPException(400, "API 제공자는 로그아웃 대신 ANTHROPIC_API_KEY를 지움")
        with jobs.lock:
            if jobs.records or jobs.environment.state == "running":
                raise HTTPException(409, "분석이나 기초 정리가 도는 중이라 로그아웃할 수 없음 (끝난 뒤 다시)")
        try:
            message = run_logout(current)
        except FileNotFoundError as error:
            raise HTTPException(409, f"Claude Code가 없음: {current.llm.claude_code_command}") from error
        except (RuntimeError, subprocess.TimeoutExpired) as error:
            raise HTTPException(409, str(error)) from error
        return Message(message=message)

    # ------------------------------------------------------------ 이 컴퓨터

    @app.post("/system/folder-dialog", response_model=FolderDialogResult, tags=["이 컴퓨터"])
    def folder_dialog(request: FolderDialogRequest) -> FolderDialogResult:
        """이 컴퓨터에 폴더 고르기 창을 띄우고 고른 경로를 돌려준다 (설정 화면의 '폴더 고르기').
        브라우저는 보안상 폴더의 실제 경로를 주지 않으므로, 같은 컴퓨터에서 도는 서버가 창을 연다.
        창을 닫으면 path가 빈 글자. 창을 닫을 때까지 응답을 기다린다."""
        import json
        import sys

        initial = request.initial if request.initial and Path(request.initial).is_dir() else ""
        try:
            completed = subprocess.run(
                [sys.executable, "-c", FOLDER_DIALOG_SCRIPT, json.dumps({"title": request.title, "initial": initial})],
                capture_output=True, timeout=600)
        except subprocess.TimeoutExpired as error:
            raise HTTPException(409, "폴더 고르기 창이 10분 동안 닫히지 않아 그만둠") from error
        if completed.returncode != 0:
            raise HTTPException(409, "폴더 고르기 창을 열지 못함: 경로를 직접 입력하세요")
        path = json.loads(completed.stdout.decode("utf-8") or '{"path": ""}')["path"]
        return FolderDialogResult(path=str(Path(path)) if path else "")

    # ------------------------------------------------------------ 설정

    def team_problems(settings: WorkspaceSettings) -> list[SettingProblem]:
        """팀 설정의 항목별 문제 (자료 폴더 안의 폴더가 있는지도 봄)."""
        return settings_problems(settings, load_rules(config), load_local_settings().source_dir or None)

    @app.get("/settings", response_model=TeamSettingsView, tags=["설정"])
    def get_settings() -> TeamSettingsView:
        """팀 설정 화면 (작업 폴더의 settings.json): 저장된 것, 지금 쓰는 값, 기본값, 항목 설명(fields), 항목별 문제.
        화면은 fields를 돌면서 입력칸을 그린다 (이름·설명·입력 종류·고를 값·기본값·지금 값이 들어 있음)."""
        saved, defaults = load_settings(workspace()), load_rules(config)
        return TeamSettingsView(saved=saved, current=team_values(rules()), defaults=team_values(defaults),
                                fields=team_setting_fields(saved, rules(), defaults), problems=team_problems(saved))

    @app.post("/settings/check", response_model=list[SettingProblem], tags=["설정"])
    def check_team_settings(settings: WorkspaceSettings) -> list[SettingProblem]:
        """저장하지 않고 확인만 한다 (입력하는 동안 칸 옆에 문제를 보여 줄 때). 문제가 없으면 빈 목록."""
        return team_problems(settings)

    @app.put("/settings", response_model=TeamSettingsView, tags=["설정"])
    def put_settings(settings: WorkspaceSettings) -> TeamSettingsView:
        """팀 설정을 통째로 바꾼다 (바꾼 항목만 채우고 나머지는 비움 = 기본값). 문제가 있으면 저장하지 않고 400
        (항목별 문제는 /settings/check)."""
        problems = team_problems(settings)
        if problems:
            raise HTTPException(400, "저장하지 않음: " + " / ".join(problem.message for problem in problems))
        save_settings(workspace(), settings)
        return get_settings()

    def local_view(saved: LocalSettings) -> LocalSettingsView:
        return LocalSettingsView(saved=saved, fields=local_setting_fields(saved, load_rules(config)),
                                 problems=local_settings_problems(saved))

    @app.get("/settings/local", response_model=LocalSettingsView, tags=["설정"])
    def get_local_settings() -> LocalSettingsView:
        """내 컴퓨터 설정 화면: 저장된 것, 항목 설명(fields), 항목별 문제."""
        return local_view(load_local_settings())

    @app.post("/settings/local/check", response_model=list[SettingProblem], tags=["설정"])
    def check_local_settings(settings: LocalSettings) -> list[SettingProblem]:
        """저장하지 않고 확인만 한다. 문제가 없으면 빈 목록."""
        return local_settings_problems(settings)

    @app.put("/settings/local", response_model=LocalSettingsView, tags=["설정"])
    def put_local_settings(settings: LocalSettings) -> LocalSettingsView:
        """내 컴퓨터 설정을 통째로 바꾼다. 문제가 있으면 저장하지 않고 400."""
        problems = local_settings_problems(settings)
        if problems:
            raise HTTPException(400, "저장하지 않음: " + " / ".join(problem.message for problem in problems))
        save_local_settings(settings)
        return local_view(settings)

    # ------------------------------------------------------------ 환경세팅

    @app.get("/environment", response_model=EnvironmentView, tags=["환경세팅"])
    def get_environment() -> EnvironmentView:
        """환경세팅 정보, 다시 돌려야 하는 이유, 지금 도는지."""
        return EnvironmentView(info=load_environment_info(workspace()), job=jobs.environment,
                               stale_reasons=environment_status(workspace(), rules(),
                                                                load_local_settings().source_dir or None))

    @app.post("/environment/build", response_model=Message, status_code=202, tags=["환경세팅"])
    def build(request: BuildRequest) -> Message:
        """환경세팅을 시작한다 (진행은 /environment/progress, 끝은 /environment의 job)."""
        current = rules()
        source = load_local_settings().source_dir
        if not source or not Path(source).is_dir():
            raise HTTPException(400, "자료 폴더를 내 컴퓨터 설정에서 정하세요 (/settings/local)")
        if not start_build(current, source, providers(current, request.llm), request.refresh):
            raise HTTPException(409, "환경세팅이 이미 도는 중")
        return Message(message="환경세팅을 시작함")

    @app.get("/environment/progress", response_model=list[ProgressEvent], tags=["환경세팅"])
    def get_environment_progress() -> list[ProgressEvent]:
        """마지막 환경세팅의 진행 알림 (한 줄에 하나, 시간 순서)."""
        return read_lines(workspace() / ENVIRONMENT_PROGRESS_FILE, ProgressEvent)

    # ------------------------------------------------------------ 분석 기록

    @app.get("/records", response_model=list[RecordSummary], tags=["분석 기록"])
    def get_records() -> list[RecordSummary]:
        """기록 목록 (넣은 순서): 상태, 자동·최종 판정, 걸린 시간."""
        return list_records(workspace())

    @app.post("/records", response_model=HistoryRecord, status_code=201, tags=["분석 기록"])
    def post_record(name: str = Form(...), files: list[UploadFile] = File(...)) -> HistoryRecord:
        """공고 파일을 올려 공고 묶음 하나를 넣는다 (분석 대기. 분석은 /records/start)."""
        with tempfile.TemporaryDirectory() as temporary:
            paths = []
            for upload in files:
                path = unique_path(Path(temporary) / Path(upload.filename or "파일").name)   # 경로는 버리고 중복 이름은 번호를 붙인다
                with open(path, "wb") as target:
                    shutil.copyfileobj(upload.file, target)
                paths.append(path)
            try:
                return add_record(workspace(), name.strip() or "이름없음", paths, current_user())
            except ValueError as error:
                raise HTTPException(400, str(error)) from error

    def notice_folder(folder: str) -> Path:
        """공고를 고를 폴더 (비우면 자료 폴더 안의 검토할 공고 폴더). 없으면 400."""
        if folder:
            chosen = Path(folder)
        else:
            source = load_local_settings().source_dir
            if not source:
                raise HTTPException(400, "폴더를 주거나 내 컴퓨터 설정에서 자료 폴더를 정하세요")
            chosen = Path(source) / rules().input_folders.target_notices
        if not chosen.is_dir():
            raise HTTPException(400, f"폴더가 없음: {chosen}")
        return chosen

    @app.get("/records/folder/groups", response_model=list[FolderGroup], tags=["분석 기록"])
    def get_folder_groups(folder: str = "") -> list[FolderGroup]:
        """폴더 안의 공고 목록 (기록을 만들지 않음): 하위 폴더 하나가 공고 하나. 화면은 체크박스로 보여 주고
        고른 것만 POST /records/folder로 넣는다. records가 있으면 이미 넣은 공고 (기본으로 체크를 빼 두기)."""
        return folder_choices(workspace(), notice_folder(folder))

    @app.post("/records/folder", response_model=list[HistoryRecord], status_code=201, tags=["분석 기록"])
    def post_folder(request: FolderRequest) -> list[HistoryRecord]:
        """폴더 안에서 고른 공고만 넣는다 (분석 대기 기록들. 분석은 돌려준 ID로 /records/start).
        names가 비었거나 폴더에 없는 이름이 있으면 400 (폴더 전체를 한꺼번에 넣지 않음)."""
        try:
            return add_chosen_groups(workspace(), notice_folder(request.folder), request.names, current_user())
        except ValueError as error:
            raise HTTPException(400, str(error)) from error

    @app.post("/records/start", response_model=Message, status_code=202, tags=["분석 기록"])
    def start(request: StartRequest) -> Message:
        """기록들을 분석한다 (동시에. 진행은 기록마다 /records/{id}/progress)."""
        chosen = list(dict.fromkeys(request.record_ids))
        if request.waiting:
            chosen += [summary.record.record_id for summary in list_records(workspace())
                       if summary.status == WAITING and summary.record.record_id not in chosen]
        if not chosen:
            raise HTTPException(400, "분석할 기록이 없음")
        for record_id in chosen:
            if (record_folder(record_id) / REPORT_FILE).exists():
                raise HTTPException(409, f"이미 분석한 기록: {record_id} (다시 분석은 /records/{record_id}/again)")
        local = load_local_settings()
        if load_environment_info(workspace()) is None and not (local.source_dir and Path(local.source_dir).is_dir()):
            raise HTTPException(400, "회사 자료 기초 정리를 하지 않아 분석할 수 없음: 설정에서 자료 폴더를 정하고 기초 정리를 마치세요")
        current = rules()
        provider_for = providers(current, request.llm)
        with jobs.lock:
            running = sorted(set(chosen) & jobs.records)
            if running:
                raise HTTPException(409, f"이미 분석 중: {', '.join(running)}")
            jobs.records |= set(chosen)
            cancels = {record_id: threading.Event() for record_id in chosen}
            jobs.cancels.update(cancels)
        folder, user = workspace(), current_user()

        def work() -> None:
            try:
                run_records(folder, chosen, current, provider_for, lambda event: None, local.source_dir or None,
                            set(request.refresh) & set(REFRESH_STAGES), user=user, max_parallel=local.max_parallel_groups,
                            cancels=cancels)
            except EnvironmentNotReady:   # 기록마다 진행 알림에 이유가 남았다 (화면은 오류로 보여 줌)
                pass
            finally:   # 기록마다의 오류는 그 기록의 진행 알림에 남는다
                with jobs.lock:
                    jobs.records -= set(chosen)
                    for record_id in chosen:
                        jobs.cancels.pop(record_id, None)

        jobs.start(work)
        return Message(message=f"분석을 시작함: {len(chosen)}개")

    @app.get("/records/{record_id}", response_model=HistoryRecord, tags=["분석 기록"])
    def get_record(record_id: str) -> HistoryRecord:
        """넣은 공고 묶음."""
        record_folder(record_id)
        return load_record(workspace(), record_id)

    @app.post("/records/{record_id}/cancel", response_model=Message, status_code=202, tags=["분석 기록"])
    def cancel(record_id: str) -> Message:
        """분석을 취소한다 (화면의 X: 잘못 시작한 분석을 멈춤. 일시정지가 아님). 기다리던 AI 요청은 바로 끄고,
        그 기록은 보고서 없이 끝난다 (진행 알림 마지막 줄 stage finished, state 취소 → 기록 상태 취소됨).
        멈추는 데 1초 안팎이 걸리므로 화면은 진행 알림을 계속 읽어 끝을 확인한다. 같은 묶음으로 시작한 다른 기록은 계속 돈다.
        이 서버에서 분석 중인 기록이 아니면 409 (다른 컴퓨터에서 시작한 분석은 그 컴퓨터에서 취소)."""
        record_folder(record_id)
        with jobs.lock:
            signal = jobs.cancels.get(record_id)
            if signal is None:
                raise HTTPException(409, f"이 컴퓨터에서 분석 중인 기록이 아님: {record_id}")
            signal.set()
        return Message(message=f"분석 취소를 요청함: {record_id}")

    @app.delete("/records/{record_id}", response_model=HistoryRecord, tags=["분석 기록"])
    def remove_record(record_id: str, force: bool = False) -> HistoryRecord:
        """기록을 지운다: 기록 폴더 통째로 (넣은 공고 사본, 보고서, 사람의 검토까지. 되돌릴 수 없음). 지운 기록을 돌려준다.
        이 서버가 분석 중이면 409. 진행 알림상 실행 중(다른 컴퓨터에서 돌거나 실행이 멈춘 기록)이어도 409이고,
        멈춘 기록이 확실하면 force=true로 지운다. 화면은 지우기 전에 사람에게 확인받는다."""
        record_folder(record_id)
        with jobs.lock:   # 지우는 동안 같은 기록의 분석이 시작되지 않게
            if record_id in jobs.records:
                raise HTTPException(409, f"이 컴퓨터에서 분석 중인 기록: {record_id}")
            try:
                return delete_record(workspace(), record_id, force)
            except RecordBusy as error:
                raise HTTPException(409, str(error)) from error

    @app.post("/records/{record_id}/again", response_model=HistoryRecord, status_code=201, tags=["분석 기록"])
    def again(record_id: str) -> HistoryRecord:
        """같은 공고 파일로 새 기록을 만든다 (다시 분석. 이전 기록은 그대로)."""
        record_folder(record_id)
        return copy_record(workspace(), record_id, current_user())

    @app.get("/records/{record_id}/progress", response_model=list[ProgressEvent], tags=["분석 기록"])
    def get_progress(record_id: str) -> list[ProgressEvent]:
        """분석 진행 알림 (한 줄에 하나, 시간 순서. 아직 시작 전이면 빈 목록)."""
        return read_lines(record_folder(record_id) / PROGRESS_FILE, ProgressEvent)

    @app.get("/records/{record_id}/report", response_model=JudgmentReport, tags=["분석 기록"])
    def get_report(record_id: str) -> JudgmentReport:
        """판정 보고서 (분석이 끝나기 전이면 404)."""
        record_folder(record_id)
        try:
            report = load_report(workspace(), record_id)
        except ValidationError as error:
            raise HTTPException(409, OLD_FORMAT) from error
        if report is None:
            raise HTTPException(404, "보고서가 아직 없음 (분석 전이거나 분석 중)")
        return report

    @app.get("/records/{record_id}/reviews", response_model=list[Review], tags=["사람의 검토"])
    def get_reviews(record_id: str) -> list[Review]:
        """사람의 검토들 (저장한 순서, 마지막 것이 유효)."""
        record_folder(record_id)
        return load_reviews(workspace(), record_id)

    @app.post("/records/{record_id}/reviews", response_model=Review, status_code=201, tags=["사람의 검토"])
    def post_review(record_id: str, request: ReviewRequest) -> Review:
        """사람의 최종 판정을 저장한다 (작성자는 내 컴퓨터 설정의 이름). 자동과 다른데 이유가 없으면 400."""
        record_folder(record_id)
        try:
            return save_review(workspace(), record_id, current_user(), request.final_verdict, request.reason,
                               request.ratings, request.memo)
        except ValueError as error:
            raise HTTPException(400, str(error)) from error

    return app


def serve(store: Path | str | None = None, config: Path = DEFAULT_CONFIG_PATH, port: int = DEFAULT_PORT) -> None:
    """서버를 이 컴퓨터 안에서만 연다 (멈추려면 Ctrl+C)."""
    import uvicorn

    uvicorn.run(create_app(store, config), host=HOST, port=port)
