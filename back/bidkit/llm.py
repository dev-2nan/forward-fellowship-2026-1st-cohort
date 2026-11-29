"""LLM 기반 (2-E2, 3단계 공통): 제공자, 문서를 보내는 모양, 인용 확인, 결과 저장(캐시).

원칙
- LLM은 "뜻"만 판단한다 (예: 이 연혁 문장이 인증인가, 어느 원문 카드를 가리키는가). 값은 원문 글자 그대로 받는다.
- LLM이 준 값마다 블록 번호와 원문 인용을 받고, 인용이 그 블록에 실제로 있는지 코드가 확인한다.
  찾지 못하면 값을 쓰지 않고 판단 불가로 남긴다 (지어낸 값을 막는 장치).
- 보내기 전에 개인정보를 가린다. 대외비 문서는 1단계에서 이미 제외되어 store에 없다.
- 호출 결과는 store/llm/에 저장해 두고 다시 쓴다. 카드를 볼 때마다 호출하지 않는다 (비용, 외부 전송).

공개 것
- LLMProvider: 제공자가 갖출 모양. AnthropicProvider(실제 Claude API), FakeProvider(테스트용)
- QuotedValue: LLM이 돌려주는 "값 + 블록 번호 + 인용"
- render_blocks(document, block_indexes): LLM에 보낼 글자 (블록 번호 붙임, 개인정보 가림)
- cache_key(...), load_cached(...), save_cached(...): 결과 저장
인용 확인(verify_quoted)은 근거 만들기와 함께 card_builder.py에 있다 (이 파일은 card_builder를 불러오지 않는다).
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple, Protocol, TypeVar

from pydantic import BaseModel, ConfigDict

from .blocks import mask_personal_info
from .records import Document

OutputType = TypeVar("OutputType", bound=BaseModel)
LLM_DIR = "llm"


class LLMRefused(Exception):
    """제공자가 요청을 거절했다 (안전 정책 등). 그 문서의 작업은 판단 불가로 남긴다."""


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
    runner는 명령을 실행하는 함수다 (테스트에서는 가짜 함수를 넣는다).
    """

    def __init__(self, model: str, command: str = "claude", runner: Callable | None = None) -> None:
        """모델 이름과 부를 명령을 받는다."""
        import subprocess

        self.model = model
        self.command = command
        self.runner = runner or subprocess.run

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
        if completed.returncode != 0:
            raise LLMRefused(f"claude -p 실패 (코드 {completed.returncode}): {completed.stderr[:200]}")
        envelope = json.loads(completed.stdout)
        if envelope.get("is_error"):
            raise LLMRefused(f"claude -p 오류: {str(envelope.get('result'))[:200]}")
        answer = str(envelope.get("result", "")).strip()
        if answer.startswith("```"):   # 코드 블록으로 감싸 답한 경우
            answer = answer.strip("`").removeprefix("json").strip()
        try:
            return output_model.model_validate_json(answer)
        except ValueError as error:
            raise LLMRefused(f"답의 모양이 맞지 않음: {error}") from error


class FakeProvider:
    """테스트용 가짜 제공자. 정해 둔 답을 돌려주고, 무엇을 보냈는지 기록한다 (돈·외부 전송 없음)."""

    def __init__(self, answer: Callable[[str, str], BaseModel], model: str = "fake") -> None:
        """answer는 (지시문, 문서 글자)를 받아 답을 돌려주는 함수다."""
        self.answer = answer
        self.model = model
        self.sent: list[str] = []   # 보낸 문서 글자들 (개인정보가 가려졌는지 확인용)

    def extract(self, instruction: str, document_text: str, output_model: type[OutputType]) -> OutputType:
        """보낸 글자를 기록하고 정해 둔 답을 output_model로 검증해 돌려준다."""
        self.sent.append(document_text)
        return output_model.model_validate(self.answer(instruction, document_text).model_dump())


class QuotedValue(BaseModel):
    """LLM이 돌려주는 값 하나: 값, 그 값이 있는 블록 번호, 그 블록의 원문 인용."""
    model_config = ConfigDict(extra="forbid")
    value: str
    block: int
    quote: str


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
    path = Path(store_dir) / LLM_DIR / f"{key}.json"
    if not path.exists():
        return None
    return output_model.model_validate_json(path.read_text(encoding="utf-8"))


def save_cached(store_dir: Path | str, key: str, output: BaseModel) -> None:
    """결과를 store/llm/<key>.json으로 저장한다."""
    path = Path(store_dir) / LLM_DIR / f"{key}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(output.model_dump(mode="json"), ensure_ascii=False, indent=1), encoding="utf-8")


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


def make_provider(rules, task: str, runner: Callable | None = None) -> LLMProvider:
    """설정(llm.provider, llm.models)에 맞는 제공자. runner는 claude_code 제공자의 명령 실행 함수 (테스트용)."""
    model = rules.llm.models[task]
    if rules.llm.provider == "claude_code":
        return ClaudeCodeProvider(model, rules.llm.claude_code_command, runner)
    return AnthropicProvider(model, rules.llm.max_tokens)


def run_requests(
    store_dir: Path | str, requests: list[LLMRequest], provider_for: Callable[[str], LLMProvider],
) -> tuple[list[str], list[str]]:
    """저장본이 없는 요청만 부르고 결과를 저장한다. 돌려주는 값: (새로 처리한 대상, 거절된 대상).

    provider_for는 작업 이름을 받아 제공자를 돌려주는 함수다. 이미 저장된 요청은 다시 부르지 않는다.
    """
    done, refused, providers = [], [], {}
    for request in requests:
        if is_cached(store_dir, request):
            continue
        provider = providers.setdefault(request.task, provider_for(request.task))
        try:
            save_cached(store_dir, request.key, provider.extract(request.instruction, request.text, request.output_model))
            done.append(request.target)
        except LLMRefused:
            refused.append(request.target)
    return done, refused
