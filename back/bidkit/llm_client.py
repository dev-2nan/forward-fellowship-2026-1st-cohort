"""LLM 부르기 (카드 만들기와 공고 판정이 같이 씀): 제공자, 로그인 확인, 문서를 보내는 모양, 인용 확인, 결과 저장(캐시).

원칙
- LLM은 "뜻"만 판단한다 (예: 이 연혁 문장이 인증인가, 어느 원문 카드를 가리키는가). 값은 원문 글자 그대로 받는다.
- LLM이 준 값마다 블록 번호와 원문 인용을 받고, 인용이 그 블록에 실제로 있는지 코드가 확인한다.
  찾지 못하면 값을 쓰지 않고 판단 불가로 남긴다 (지어낸 값을 막는 장치).
- 보내기 전에 개인정보를 가린다. 대외비 문서는 파일 읽기에서 이미 제외되어 store에 없다.
- 호출 결과는 store/llm/에 저장해 두고 다시 쓴다. 카드를 볼 때마다 호출하지 않는다 (비용, 외부 전송).

공개 것
- LLMProvider: 제공자가 갖출 모양. ClaudeCodeProvider(이 컴퓨터의 구독), AnthropicProvider(Claude API). 테스트용 가짜는 tests/fakes.py
- QuotedValue: LLM이 돌려주는 "값 + 블록 번호 + 인용"
- render_blocks(document, block_indexes): LLM에 보낼 글자 (블록 번호 붙임, 개인정보 가림)
- cache_key(...), load_cached(...), save_cached(...): 결과 저장
인용 확인(verify_quoted)은 근거 만들기와 함께 card_builder/common.py에 있다 (이 파일은 card_builder를 불러오지 않는다).
"""
from __future__ import annotations

import contextvars
import hashlib
import json
import os
import subprocess
import threading
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple, Protocol, TypeVar

from pydantic import BaseModel

from .reading.block_tools import mask_personal_info
from .schemas import Document, Reporter, State, read_model, write_model

OutputType = TypeVar("OutputType", bound=BaseModel)
LLM_DIR = "llm"


class LLMRefused(Exception):
    """제공자가 요청을 거절했다 (안전 정책 등). 그 문서의 작업은 판단 불가로 남긴다."""


class LLMLoginNeeded(LLMRefused):
    """로그인이 안 됐거나 만료돼 부르지 못했다. 남은 요청도 같은 이유로 실패하므로 보내지 않는다."""


# ---------------------------------------------------------------- 분석 취소

class Cancelled(Exception):
    """사람이 분석을 취소했다 (화면의 X). 그 기록의 분석을 멈추고 보고서는 만들지 않는다."""


CANCEL_CHECK_SECONDS = 0.5   # claude -p를 기다리는 동안 취소를 확인하는 간격
current_cancel: contextvars.ContextVar[threading.Event | None] = contextvars.ContextVar("current_cancel", default=None)


def stop_if_cancelled() -> None:
    """이 스레드가 맡은 분석에 취소 요청이 있으면 Cancelled (분석 단계 사이, AI 요청마다 부름)."""
    cancel = current_cancel.get()
    if cancel is not None and cancel.is_set():
        raise Cancelled("사람이 분석을 취소함")


def run_until_cancelled(command: list[str], input: str, **options) -> subprocess.CompletedProcess:
    """subprocess.run처럼 명령을 돌리되, 기다리는 동안 취소 요청이 오면 명령을 (자식 프로세스까지) 끄고 Cancelled."""
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               text=True, encoding=options.get("encoding", "utf-8"))
    pending_input: str | None = input
    while True:
        try:
            stdout, stderr = process.communicate(pending_input, timeout=CANCEL_CHECK_SECONDS)
            return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)
        except subprocess.TimeoutExpired:
            pending_input = None   # 입력은 처음 한 번만 보낸다
            try:
                stop_if_cancelled()
            except Cancelled:
                stop_process_tree(process)
                raise


def stop_process_tree(process: subprocess.Popen) -> None:
    """프로세스와 그 자식들을 끈다 (Windows의 claude는 node 자식 프로세스를 띄운다)."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True)
    else:
        process.kill()
    process.communicate()


class LLMProvider(Protocol):
    """LLM 제공자가 갖출 모양. 지시문과 문서 글자를 받아 output_model 모양으로 답한다."""
    model: str

    def extract(self, instruction: str, document_text: str, output_model: type[OutputType]) -> OutputType:
        """문서 글자에서 지시대로 뽑아 output_model로 돌려준다."""
        ...


class AnthropicProvider:
    """Claude API 제공자. anthropic 패키지와 API 키(환경 변수 ANTHROPIC_API_KEY)가 있어야 한다.

    구조화 출력(messages.parse + pydantic 모델)으로 답을 받아, 모양이 틀린 답은 SDK 단계에서 걸러진다.
    """

    def __init__(self, model: str, max_tokens: int = 16000) -> None:
        """클라이언트를 만든다. 패키지가 없으면 설치 안내와 함께 오류를 낸다."""
        try:
            import anthropic
        except ModuleNotFoundError as error:
            raise RuntimeError("anthropic 패키지가 없음: pip install anthropic 후 다시 실행") from error
        self.model = model
        self.max_tokens = max_tokens
        self.client = anthropic.Anthropic()

    def extract(self, instruction: str, document_text: str, output_model: type[OutputType]) -> OutputType:
        """지시문은 system으로, 문서 글자는 사용자 메시지로 보내고 output_model 모양의 답을 받는다.

        지시문은 같은 작업의 호출마다 바이트까지 같으므로 프롬프트 캐시를 건다 (cache_control). 연달아 부르면
        두 번째부터 지시문 부분이 캐시로 읽힌다. 모델마다 최소 캐시 길이가 있어 짧은 지시문은 캐시되지 않을 수 있다.
        """
        response = self.client.messages.parse(
            model=self.model,
            max_tokens=self.max_tokens,
            system=[{"type": "text", "text": instruction, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": document_text}],
            output_format=output_model,
        )
        if response.stop_reason == "refusal":
            raise LLMRefused(str(getattr(response, "stop_details", "")))
        return response.parsed_output


class ClaudeCodeProvider:
    """이 컴퓨터의 Claude Code로 부르는 제공자 (claude -p, 구독 사용량). 개발하면서 직접 돌려 볼 때 쓴다.

    문서 글자는 표준 입력으로 넘기고, 지시문 끝에 답의 JSON 모양(스키마)을 붙여 JSON 하나만 답하게 한다.
    답은 output_model로 검증한다 (모양이 틀리면 거절로 본다). 프롬프트 캐싱·배치는 여기서 조절할 수 없다.
    runner는 명령을 실행하는 함수다 (테스트에서는 가짜 함수를 넣는다). 기본은 기다리는 동안 분석 취소를 받는 실행.
    """

    def __init__(self, model: str, command: str = "claude", runner: Callable | None = None) -> None:
        """모델 이름과 부를 명령을 받는다."""
        self.model = model
        self.command = command
        self.runner = runner or run_until_cancelled

    def build_command(self, instruction: str, output_model: type[BaseModel]) -> list[str]:
        """실행할 명령 (지시문 + 답의 JSON 모양)."""
        schema = json.dumps(output_model.model_json_schema(), ensure_ascii=False)
        prompt = (f"{instruction}\n\n도구를 쓰지 말고, 표준 입력으로 준 글만 읽고 답한다. "
                  f"답은 아래 JSON 스키마에 맞는 JSON 객체 하나만 쓴다 (설명 글, 코드 블록 표시 없이).\n{schema}")
        return [self.command, "-p", prompt, "--output-format", "json", "--model", self.model]

    def extract(self, instruction: str, document_text: str, output_model: type[OutputType]) -> OutputType:
        """claude -p를 부르고 답의 result 글자를 output_model로 읽는다."""
        completed = self.runner(self.build_command(instruction, output_model), input=document_text,
                                capture_output=True, text=True, encoding="utf-8")
        try:
            envelope = json.loads(completed.stdout)
        except ValueError:
            envelope = None
        if completed.returncode != 0 or envelope is None or envelope.get("is_error"):
            detail = str((envelope or {}).get("result") or completed.stderr or completed.stdout)
            failure = LLMLoginNeeded if is_login_error(detail) else LLMRefused
            raise failure(f"claude -p 실패 (코드 {completed.returncode}): {detail[:200]}")
        answer = str(envelope.get("result", "")).strip()
        start, end = answer.find("{"), answer.rfind("}")
        if start > 0 and end > start:   # 앞뒤에 설명 글이나 코드 블록 표시를 붙여 답한 경우: JSON 객체 부분만
            answer = answer[start:end + 1]
        try:
            return output_model.model_validate_json(answer)
        except ValueError as error:
            raise LLMRefused(f"답의 모양이 맞지 않음 (답의 앞부분: {answer[:80]!r}): {error}") from error


# ---------------------------------------------------------------- 보낼 글자

def render_blocks(document: Document, block_indexes: list[int]) -> str:
    """LLM에 보낼 글자. 블록마다 "[번호] 위치 | 글자" 한 줄이고, 개인정보는 [종류]로 가린다."""
    lines = []
    for index in block_indexes:
        block = document.blocks[index]
        location = block.location
        position = f"표{location.table} {location.row}행 {location.column}열" if location.table is not None else block.kind
        lines.append(f"[{index}] {position} | {mask_personal_info(block)}")
    return "\n".join(lines)


# ---------------------------------------------------------------- 결과 저장

def cache_key(task: str, task_version: int, model: str, file_id: str) -> str:
    """결과 저장 이름. 작업·작업 판·모델·문서가 같으면 같은 이름이라 다시 쓰고, 하나라도 바뀌면 새로 부른다."""
    return hashlib.sha256(f"{task}|{task_version}|{model}|{file_id}".encode("utf-8")).hexdigest()[:20]


def load_cached(store_dir: Path | str, key: str, output_model: type[OutputType]) -> OutputType | None:
    """저장해 둔 결과를 읽는다. 없으면 None."""
    return read_model(Path(store_dir) / LLM_DIR / f"{key}.json", output_model)


def save_cached(store_dir: Path | str, key: str, output: BaseModel) -> None:
    """결과를 store/llm/<key>.json으로 저장한다 (여러 묶음이 동시에 돌다 멈춰도 반쯤 쓴 결과가 남지 않게)."""
    write_model(Path(store_dir) / LLM_DIR / f"{key}.json", output)


def content_hash(*parts: str) -> str:
    """보낼 글자들로 만드는 짧은 해시 (결과 저장 이름에 넣어, 보낼 글자가 바뀌면 새로 부르게)."""
    return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------- 요청과 실행 (모든 LLM 작업이 같이 씀)

class LLMRequest(NamedTuple):
    """LLM 호출 하나: 무엇을(작업), 어느 문서·묶음에 대해, 어떤 지시와 글자로, 어떤 모양의 답을 받을지."""
    task: str                          # 작업 이름 (config llm.models의 키: history, requirements, proposals)
    target: str                        # 보고용 대상 (문서 이름, 공고 묶음 이름)
    key: str                           # 결과 저장 이름 (cache_key)
    instruction: str                   # 지시문 (같은 작업이면 늘 같은 글자라 프롬프트 캐시에 맞음)
    text: str                          # 보낼 글자 (개인정보 가림)
    output_model: type[BaseModel]      # 답의 모양


def is_cached(store_dir: Path | str, request: LLMRequest) -> bool:
    """이 요청의 결과가 이미 저장돼 있는지."""
    return (Path(store_dir) / LLM_DIR / f"{request.key}.json").exists()


LOGIN_ERROR_WORDS = ["oauth", "login", "log in", "authenticat", "401", "expired", "/login"]


def login_status(rules, runner: Callable | None = None) -> tuple[bool, str]:
    """LLM을 부를 준비가 됐는지 (토큰을 쓰지 않고 확인). 돌려주는 값: (준비됨, 설명).

    claude_code: `claude auth status --json`의 loggedIn. api: 환경 변수 ANTHROPIC_API_KEY가 있는지.
    """
    import os
    import subprocess

    if rules.llm.provider != "claude_code":
        if os.environ.get("ANTHROPIC_API_KEY"):
            return True, "API 키 있음 (ANTHROPIC_API_KEY)"
        return False, "API 키가 없음: 환경 변수 ANTHROPIC_API_KEY를 정한 뒤 다시 실행"
    command = rules.llm.claude_code_command
    try:
        completed = (runner or subprocess.run)([command, "auth", "status", "--json"],
                                               capture_output=True, text=True, encoding="utf-8")
    except FileNotFoundError:
        return False, f"Claude Code가 없음 ({command}): Claude Code를 설치한 뒤 다시 실행"
    try:
        status = json.loads(completed.stdout)
    except ValueError:
        status = {}
    if status.get("loggedIn"):
        return True, f"Claude Code 로그인됨 ({status.get('authMethod', '')}, {status.get('subscriptionType', '')})"
    return False, "Claude Code 로그인 안 됨"


def logout(rules, runner: Callable | None = None) -> str:
    """Claude Code 구독 로그아웃 (`claude auth logout`, 계정을 바꿀 때). 이 컴퓨터의 Claude Code 전체가 로그아웃된다
    (터미널에서 쓰는 Claude Code도). 돌려주는 값: 설명. 명령이 실패하면 RuntimeError, Claude Code가 없으면 FileNotFoundError."""
    import subprocess

    completed = (runner or subprocess.run)([rules.llm.claude_code_command, "auth", "logout"],
                                           capture_output=True, text=True, encoding="utf-8", timeout=60)
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()[:200]
        raise RuntimeError(f"Claude Code 로그아웃 실패: {detail or completed.returncode}")
    return "Claude Code 로그아웃됨"


def ensure_login(rules, echo: Callable[[str], None] = print, runner: Callable | None = None,
                 login_runner: Callable | None = None) -> str:
    """LLM 작업을 시작하기 전에 로그인을 확인하고, 안 됐으면 `claude auth login`(구독 로그인)을 바로 실행한다.

    로그인은 브라우저가 열리고 사람이 마친다 (명령이 이 터미널을 그대로 씀). 끝나면 다시 확인해서
    그래도 안 됐으면 RuntimeError를 낸다 (LLM 작업을 시작하지 않음). 준비됐으면 설명을 돌려준다.
    """
    import subprocess

    ready, message = login_status(rules, runner)
    if ready:
        return message
    if rules.llm.provider != "claude_code" or "없음" in message:
        raise RuntimeError(message)
    echo(f"{message}: 로그인을 시작합니다 (브라우저에서 로그인을 마치면 이어서 진행)")
    (login_runner or subprocess.run)([rules.llm.claude_code_command, "auth", "login"])
    ready, message = login_status(rules, runner)
    if not ready:
        raise RuntimeError(f"{message}: 로그인을 마치지 못해 AI 작업을 시작하지 않음 (터미널에서 claude 실행 후 /login)")
    return message


def is_login_error(detail: str) -> bool:
    """claude -p 실패 이유가 로그인 문제(로그인 안 됨, 토큰 만료 등)인지."""
    text = detail.lower()
    return any(word in text for word in LOGIN_ERROR_WORDS)


def make_provider(rules, task: str) -> LLMProvider:
    """설정(llm.provider, llm.models)에 맞는 제공자."""
    model = rules.llm.models[task]
    if rules.llm.provider == "claude_code":
        return ClaudeCodeProvider(model, rules.llm.claude_code_command)
    return AnthropicProvider(model, rules.llm.max_tokens)


def run_requests(
    store_dir: Path | str, requests: list[LLMRequest], provider_for: Callable[[str], LLMProvider] | None,
    report: Reporter | None = None, stage: str = "", refresh: bool = False, usage: list[str] | None = None,
) -> tuple[list[str], list[str]]:
    """저장본이 없는 요청만 부르고 결과를 저장한다. 돌려주는 값: (새로 처리한 대상, 거절된 대상).

    provider_for는 작업 이름을 받아 제공자를 돌려주는 함수다. 이미 저장된 요청은 다시 부르지 않는다
    (같은 공고·같은 카드로 누가 분석했든 결과를 같이 쓴다: 토큰 절약).
    refresh면 저장된 결과를 무시하고 다시 부른다 (새 결과로 바뀜. 이전 분석 기록은 자기 보고서를 따로 가지고 있음).
    provider_for가 None이면 부르지 않는다 (LLM 없이 실행: 결과가 없는 요청은 LLM 미실행으로 알림).
    report를 주면 요청마다 그 단계(stage)의 진행을 알리고, usage를 주면 "작업 대상: 상태"를 덧붙인다.
    """
    done, refused, providers = [], [], {}
    login_problem = ""
    for number, request in enumerate(requests, start=1):
        stop_if_cancelled()

        def notify(message: str, state: State) -> None:
            """이 요청의 진행 알림과 사용 내역."""
            if report:
                report.step(stage, number, len(requests), request.target, message, state)
            if usage is not None and state is not State.RUNNING:
                usage.append(f"{request.task} {request.target}: {state}")

        if is_cached(store_dir, request) and not (refresh and provider_for is not None):
            notify(f"저장된 결과 사용: {request.target}", State.CACHED)
            continue
        if provider_for is None:
            notify(f"AI 미실행: {request.target}", State.WAITING)
            continue
        if login_problem:   # 로그인 문제면 남은 요청은 보내지 않는다 (같은 이유로 실패)
            notify(f"AI 미실행 (로그인 필요): {request.target}", State.WAITING)
            continue
        provider = providers.setdefault(request.task, provider_for(request.task))
        notify(f"AI 응답 기다리는 중: {request.target} (약 {len(request.text):,}자)", State.RUNNING)
        try:
            save_cached(store_dir, request.key, provider.extract(request.instruction, request.text, request.output_model))
            done.append(request.target)
            notify(f"받음: {request.target}", State.DONE)
        except LLMLoginNeeded as error:
            login_problem = str(error)
            refused.append(request.target)
            notify(f"로그인 필요: {request.target} ({login_problem[:120]}). 터미널에서 claude 실행 후 /login, "
                   f"그다음 같은 명령을 다시 실행", State.REFUSED)
        except LLMRefused as error:
            refused.append(request.target)
            notify(f"거절됨: {request.target} ({str(error)[:120]})", State.REFUSED)
    return done, refused
