"""A2: 지난 제안서에서 카드가 읽지 못한 절을 LLM이 정리해, 기존 카테고리의 후보 모양으로 넣는다.

- 보내는 것: 읽힘 보고서(coverage)에서 "읽지 못함"인 절의 블록들뿐이다 (개인정보는 가림, 절 이름을 앞에 붙임).
  어느 절을 보낼지는 코드만으로 만든 카드로 정한다 (LLM 결과를 반영한 뒤에도 같은 요청이 되도록).
  글자가 llm.max_chars_per_call을 넘으면 절 단위로 나눠 여러 번 부른다.
- 받는 것: 항목마다 카테고리(실적 / 인증·수상 / 인적 정보 / 대응 사례)와 값, 값마다 블록 번호와 원문 인용.
- 넣는 곳 (8가지 카테고리 안에서만):
  실적 → 실적 후보(PerformanceCandidate): 기간·금액은 인용한 글자를 기존 해석 함수로 읽는다. 등급은 문서 유형으로(③ 지난 제안서)
  인증·수상 → 연혁 후보(HistoryCandidate): 원문 카드와는 코드 규칙(이름·파일명 낱말)으로 잇는다
  인적 정보 → 인력 후보(StaffCandidate): 사람별·항목별 최근 날짜 규칙
  대응 사례 → ⑥ 요구 카드의 대응 사례 (요구 = 절 주제, 대응 = 내용). 조직, 플랫폼, 운영 방식 같은 역량 서술이 여기에 든다
- 인용이 원문에 없거나 꼭 있어야 할 값이 없으면 그 항목은 쓰지 않고 llm_problems로 알린다. 출처에는 "LLM:<모델>"이 남는다.
"""
from __future__ import annotations

from pathlib import Path
from typing import Literal, NamedTuple

from pydantic import BaseModel, ConfigDict

from ..blocks import parse_amount, parse_period, value_part_block
from ..cards import Grade, PerformanceCandidate, RequirementCard, SourcedValue
from ..coverage import proposal_coverage
from ..ingest import load_document
from ..llm import (
    LLMRequest,
    QuotedValue,
    cache_key,
    content_hash,
    load_cached,
    render_blocks,
)
from ..records import Block, Document
from ..rules import Rules
from .certification import HistoryCandidate, match_original_card
from .common import (
    CERTIFICATION,
    UNDECIDED,
    CardBuild,
    find_document_date,
    keep_text,
    make_card_source,
    make_stable_id,
    verify_quoted,
)
from .staff import StaffCandidate

PROPOSAL_TASK = "proposals"
PROPOSAL_TASK_VERSION = 1
PROPOSAL_INSTRUCTION = """당신은 회사가 예전에 낸 제안서에서, 회사 정보 카드로 아직 정리되지 않은 내용을 골라 정리하는 일을 한다.
입력은 절마다 "## 절 이름" 줄 뒤에 "[블록 번호] 위치 | 글자" 줄들이다.
항목마다 category를 하나 고르고 그 카테고리의 값만 채운다:
- 실적: 회사가 수행한 사업 하나. client(발주처), title(사업명, 꼭 있어야 함), period(기간), amount(금액), content(내용)
- 인증·수상: 인증·인정·확인·수상·등록 기록 하나. certification_kind(인증/인정/확인/수상/등록), name(꼭 있어야 함), when(시기), rank(수상 등급)
- 인적 정보: 사람 한 명. person(이름, 꼭 있어야 함), affiliation(소속), position(직위), specialty(전문 분야), career(경력)
- 대응 사례: 회사의 역량이나 일하는 방식 (조직, 자체 플랫폼, 운영 방식, 품질 관리 등). topic(주제, 꼭 있어야 함), response(내용, 꼭 있어야 함)
값마다 원문 글자 그대로 value를 쓰고, 그 값이 있는 블록 번호(block)와 그 블록 글자의 일부(quote, 값을 포함)를 붙인다.
원문에 없는 값은 만들지 않는다. 사업 설명·교육 설계처럼 회사 정보가 아닌 글은 고르지 않는다. 같은 것을 두 번 고르지 않는다."""
QUOTE_PROBLEM = f"{UNDECIDED}: 지난 제안서 정리(LLM)의 값이 원문 인용과 맞지 않거나 꼭 있어야 할 값이 없어 쓰지 않음"


class ProposalItem(BaseModel):
    """LLM이 고른 항목 하나 (LLM 답의 모양). 카테고리에 맞는 칸만 채운다."""
    model_config = ConfigDict(extra="forbid")
    category: Literal["실적", "인증·수상", "인적 정보", "대응 사례"]
    client: QuotedValue | None = None
    title: QuotedValue | None = None
    period: QuotedValue | None = None
    amount: QuotedValue | None = None
    content: QuotedValue | None = None
    certification_kind: Literal["인증", "인정", "확인", "수상", "등록"] | None = None
    name: QuotedValue | None = None
    when: QuotedValue | None = None
    rank: QuotedValue | None = None
    person: QuotedValue | None = None
    affiliation: QuotedValue | None = None
    position: QuotedValue | None = None
    specialty: QuotedValue | None = None
    career: QuotedValue | None = None
    topic: QuotedValue | None = None
    response: QuotedValue | None = None


class ProposalExtraction(BaseModel):
    """제안서 한 부분에 대한 LLM 답."""
    model_config = ConfigDict(extra="forbid")
    items: list[ProposalItem] = []


class ProposalJob(NamedTuple):
    """A2 요청 하나와 그 문서."""
    document: Document
    request: LLMRequest


class ProposalLLMResult(NamedTuple):
    """저장된 A2 결과를 기존 카테고리의 후보로 바꾼 것."""
    performance: list[PerformanceCandidate]
    history: list[HistoryCandidate]
    staff: list[StaffCandidate]
    responses: list[RequirementCard]
    pending: list[str]                    # 결과가 아직 없는 요청 대상 (LLM 미실행)
    problems: list[tuple[str, str]]       # (대상, 문제)


# ---------------------------------------------------------------- 요청

def proposal_jobs(store_dir: Path | str, rules: Rules, code_builds: dict[str, CardBuild]) -> list[ProposalJob]:
    """지난 제안서마다 A2 요청들. code_builds는 코드만으로 만든 카드다 (어느 절을 보낼지 정하는 기준)."""
    jobs = []
    for report in proposal_coverage(store_dir, rules, code_builds):
        sections = [section for section in report.sections if section.missing and section.block_indexes]
        if not sections:
            continue
        document = next(document for document in load_proposals(store_dir, rules)
                        if document.file.original_name == report.original_name)
        parts, current = [], []
        for section in sections:
            text = f"## {section.section}\n{render_blocks(document, section.block_indexes)}"
            if current and sum(len(part) for part in current) + len(text) > rules.llm.max_chars_per_call:
                parts.append(current)
                current = []
            current.append(text)
        parts.append(current)
        model = rules.llm.models[PROPOSAL_TASK]
        for number, part in enumerate(parts, start=1):
            text = "\n\n".join(part)
            target = report.original_name if len(parts) == 1 else f"{report.original_name} ({number}/{len(parts)})"
            key = cache_key(PROPOSAL_TASK, PROPOSAL_TASK_VERSION, model,
                            content_hash(document.file.file_id, PROPOSAL_INSTRUCTION, text))
            jobs.append(ProposalJob(document, LLMRequest(PROPOSAL_TASK, target, key, PROPOSAL_INSTRUCTION, text,
                                                         ProposalExtraction)))
    return jobs


def load_proposals(store_dir: Path | str, rules: Rules) -> list[Document]:
    """지난 제안서 문서들."""
    from ..ingest import load_documents_by_type
    return load_documents_by_type(store_dir, set(rules.requirements.proposal_document_types))


# ---------------------------------------------------------------- 결과 → 후보

def quoted_block(document: Document, quoted: QuotedValue | None) -> Block | None:
    """인용한 값만 담은 블록 (근거 위치는 원래 블록). 블록 번호·인용·값이 원문과 맞지 않으면 None."""
    if quoted is None or not 0 <= quoted.block < len(document.blocks):
        return None
    block = document.blocks[quoted.block]
    quote_start = block.text.find(quoted.quote) if quoted.quote else -1
    value_start = quoted.quote.find(quoted.value) if quoted.value else -1
    if quote_start < 0 or value_start < 0:
        return None
    start = quote_start + value_start
    return value_part_block(block, start, start + len(quoted.value))


def read_proposal_llm(store_dir: Path | str, rules: Rules, code_builds: dict[str, CardBuild]) -> ProposalLLMResult:
    """저장된 A2 결과를 읽어 후보로 바꾼다 (LLM은 부르지 않는다)."""
    model = rules.llm.models[PROPOSAL_TASK]
    tag = f"LLM:{model}"
    originals = [card for card in code_builds[CERTIFICATION].cards if card.grade is Grade.ORIGINAL]
    result = ProposalLLMResult([], [], [], [], [], [])
    for job in proposal_jobs(store_dir, rules, code_builds):
        extraction = load_cached(store_dir, job.request.key, ProposalExtraction)
        if extraction is None:
            result.pending.append(f"제안서 정리: {job.request.target}")
            continue
        document = load_document(store_dir, job.document.file.file_id) or job.document
        for item in extraction.items:
            if not add_item(document, item, rules, tag, originals, result):
                result.problems.append((document.file.original_name, f"{QUOTE_PROBLEM} ({item.category})"))
    return result


def add_item(document: Document, item: ProposalItem, rules: Rules, tag: str, originals: list, result: ProposalLLMResult) -> bool:
    """항목 하나를 그 카테고리의 후보로 넣는다. 꼭 있어야 할 값이 원문 인용과 맞지 않으면 False."""
    def verified(quoted: QuotedValue | None, parse=keep_text) -> SourcedValue:
        """인용을 확인한 값 (맞지 않으면 빈칸이 아닌 판단 불가 값)."""
        return verify_quoted(document, quoted, parse)

    if item.category == "실적":
        title = verified(item.title)
        if title.value is None:
            return False
        result.performance.append(PerformanceCandidate(
            file_id=document.file.file_id, original_name=document.file.original_name,
            document_type=document.file.document_type,
            client=verified(item.client), title=title, period=verified(item.period, parse_period),
            amount=verified(item.amount, lambda text: parse_amount(text, rules)), content=verified(item.content),
            extracted_by=tag,
        ))
        return True
    if item.category == "인증·수상":
        name = verified(item.name)
        if name.value is None or item.certification_kind is None:
            return False
        result.history.append(HistoryCandidate(
            kind=item.certification_kind, name=name, when=verified(item.when, parse_period), rank=verified(item.rank),
            original_card_id=match_original_card(item.certification_kind, name.value, originals, rules),
            document=document, extracted_by=tag,
        ))
        return True
    if item.category == "인적 정보":
        name_block = quoted_block(document, item.person)
        if name_block is None:
            return False
        blocks_by_field = {"name": [name_block]}
        for field in ("affiliation", "position", "specialty", "career"):
            block = quoted_block(document, getattr(item, field))
            if block is not None:
                blocks_by_field[field] = [block]
        result.staff.append(StaffCandidate(name_block.text, blocks_by_field, find_document_date(document, rules),
                                           document, extracted_by=tag))
        return True
    topic, response = verified(item.topic), verified(item.response)
    if topic.value is None or response.value is None:
        return False
    result.responses.append(RequirementCard(
        card_id=make_stable_id("requirement", f"{document.file.file_id}|llm|{topic.value}|{response.value[:40]}"),
        kind="대응 사례", requirement=topic, response=response,
        sources=[make_card_source(document, response.evidence[0].location, extracted_by=tag)],
    ))
    return True
