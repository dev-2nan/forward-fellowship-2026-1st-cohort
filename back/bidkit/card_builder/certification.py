"""인증·수상 카드 (카테고리 ①~④의 인증·수상): 원문 카드와, 연혁(LLM)에서 나온 기록을 원문 우선으로 합친다."""
from __future__ import annotations

import hashlib
import re
from collections.abc import Callable
from pathlib import Path, PurePosixPath
from typing import Any, Literal, NamedTuple

from pydantic import BaseModel, ConfigDict

from ..blocks import (
    STANDALONE_DATE_PATTERN,
    compact,
    group_cells_by_table,
    labels_to_fields,
    parse_period,
    parse_single_date,
    parse_validity,
)
from ..cards import CertificationCard, Difference, DifferenceKind, Period, SourcedValue
from ..ingest import load_documents_by_type
from ..llm import (
    LLMProvider,
    LLMRequest,
    QuotedValue,
    cache_key,
    load_cached,
    render_blocks,
    run_requests,
)
from ..records import Block, Document, Location
from ..rules import Rules, first_keyword_match
from .common import (
    CERTIFICATION,
    UNDECIDED,
    CardBuild,
    ValueType,
    display_value,
    evidence_grade,
    keep_text,
    labeled_blocks,
    make_card_source,
    make_evidence,
    make_sourced_field,
    make_sourced_value,
    make_stable_id,
    merge_same_differences,
    proof_document_types,
    read_each_document,
    same_period,
    verify_quoted,
)

CERTIFICATION_CARDS_FILE = "certification_cards.jsonl"
UNCLASSIFIED_KIND = "미분류"
UNCLASSIFIED_KIND_PROBLEM = f"{UNDECIDED}: 인증·수상 종류를 정하지 못함 (제목·파일명에 아는 키워드 없음)"
KIND_CONFLICT = f"{UNDECIDED}: 제목과 파일명이 가리키는 인증·수상 종류가 다름"
RANK_CONFLICT = f"{UNDECIDED}: 등급으로 보이는 줄이 여럿이고 서로 다름"
ISSUED_DATE_CONFLICT = f"{UNDECIDED}: 발급일로 보이는 날짜만 있는 줄이 여럿이고 서로 다름"


def classify_certification(document: Document, rules: Rules) -> tuple[str, Block | None, list[str]]:
    """인증·수상 종류를 정한다. 돌려주는 값: (종류, 제목 블록, 문제 목록).

    제목(첫 글자 블록)과 파일명을 띄어쓰기 없이 키워드와 비교한다.
    - 한쪽만 맞거나 둘이 같으면: 그 종류
    - 둘이 다른 종류를 가리키거나 둘 다 없으면: 미분류 + 판단 불가
    """
    title_block = next((block for block in document.blocks if block.text), None)
    title_kind = first_keyword_match(title_block.text, rules.certification.kinds) if title_block else None
    file_kind = first_keyword_match(Path(document.file.original_name).name, rules.certification.kinds)
    if title_kind and file_kind and title_kind != file_kind:
        return UNCLASSIFIED_KIND, title_block, [KIND_CONFLICT]
    if title_kind or file_kind:
        return title_kind or file_kind, title_block, []
    return UNCLASSIFIED_KIND, title_block, [UNCLASSIFIED_KIND_PROBLEM]


def find_award_rank_blocks(blocks: list[Block], rules: Rules) -> list[Block]:
    """상장에서 등급 단어(대상, 최우수상 등)로 시작하는 블록을 모두 찾는다."""
    ranks = [compact(rank) for rank in rules.certification.award_ranks]
    return [block for block in blocks if any(compact(block.text).startswith(rank) for rank in ranks)]


def find_standalone_date_blocks(blocks: list[Block]) -> list[Block]:
    """날짜만 있는 줄(증명서 아래쪽의 발급일 후보)을 모두 찾는다."""
    return [block for block in blocks if STANDALONE_DATE_PATTERN.match(block.text)]


def pick_one_or_undecided(
    document: Document, candidates: list[Block], same_value: Callable[[Block], Any], conflict_problem: str,
) -> list[Block] | SourcedValue:
    """후보 블록들이 모두 같은 값을 가리키면 첫 블록만 담은 목록을, 서로 다르면 판단 불가 값을 돌려준다.

    same_value는 후보가 가리키는 값을 비교용으로 꺼내는 함수다(예: 날짜 줄 → 날짜).
    후보가 없으면 빈 목록. 판단 불가 값에는 엇갈린 후보들을 근거로 남긴다.
    """
    if len({same_value(block) for block in candidates}) > 1:
        evidence = [make_evidence(document, block) for block in candidates]
        return SourcedValue(evidence=evidence, problem=conflict_problem)
    return candidates[:1]


def read_certification_card(document: Document, rules: Rules) -> CertificationCard | None:
    """인증·수상 원문 하나로 카드를 만든다. 읽을 값이 하나도 없으면 None.

    - "항목: 값" 줄과 표 칸은 공통 함수(find_labeled_values)로 읽는다.
    - 이름표가 없으면: 상장 등급은 등급 단어로 시작하는 줄, 발급일은 날짜만 있는 줄에서 찾는다.
    - 그 밖에 문장 속에만 있는 값(예: 대회명, 이름표 없는 발급 기관)은 빈칸으로 둔다.
    """
    kind, title_block, problems = classify_certification(document, rules)
    field_by_label = labels_to_fields(rules.certification.labels.model_dump())
    blocks_by_field = labeled_blocks(document.blocks, field_by_label)

    # 이름표가 없을 때만 쓰는 보조 규칙. 후보가 서로 다르면 고르지 않고 판단 불가로 넘긴다.
    fallbacks = []
    if kind == "수상" and "rank" not in blocks_by_field:
        rank_blocks = find_award_rank_blocks(document.blocks, rules)
        fallbacks.append(("rank", rank_blocks, lambda block: compact(block.text), RANK_CONFLICT))
    if "issued" not in blocks_by_field:
        date_blocks = find_standalone_date_blocks(document.blocks)
        fallbacks.append(("issued", date_blocks, lambda block: parse_single_date(block.text), ISSUED_DATE_CONFLICT))
    undecided: dict[str, SourcedValue] = {}
    for field, candidates, same_value, conflict_problem in fallbacks:
        picked = pick_one_or_undecided(document, candidates, same_value, conflict_problem)
        if isinstance(picked, SourcedValue):
            undecided[field] = picked
        elif picked:
            blocks_by_field[field] = picked
    if not blocks_by_field and not undecided:
        return None

    def sourced(field: str, parse: Callable[[str], ValueType | None]) -> SourcedValue[ValueType]:
        """항목 하나의 근거가 붙은 값. 판단 불가로 넘긴 항목은 그 값을 그대로 쓴다."""
        if field in undecided:
            return undecided[field]
        return make_sourced_field(document, blocks_by_field, field, parse)

    title = make_sourced_value(document, [title_block] if title_block else [], lambda text: "".join(text.split()))
    name = sourced("name", keep_text)
    issued = sourced("issued", parse_single_date)
    identity = f"{kind}|{compact(name.value or title.value or '')}|{issued.value or ''}"
    return CertificationCard(
        card_id=make_stable_id("cert", identity),
        grade=evidence_grade([document.file.document_type], rules, CERTIFICATION),
        kind=kind,
        title=title,
        name=name,
        holder=sourced("holder", keep_text),
        scope=sourced("scope", keep_text),
        rank=sourced("rank", keep_text),
        first_certified=sourced("first_certified", parse_single_date),
        issued=issued,
        validity=sourced("validity", parse_validity),
        issuer=sourced("issuer", keep_text),
        sources=[make_card_source(document, title_block.location if title_block else None)],
        problems=problems,
    )


# ---------------------------------------------------------------- 인증·수상: 연혁 (코드 먼저, LLM은 고를 때만)
# 소개서·제안서의 연혁 표에서 "날짜 칸 + 인증·수상 말이 있는 칸"인 행을 코드가 인증·수상 기록으로 읽고,
# 원문 카드와는 이름·파일명의 낱말로 잇는다. LLM 결과가 저장돼 있으면(cards llm) 그 문서는 LLM 결과를 쓴다.

class HistoryItem(BaseModel):
    """LLM이 연혁에서 고른 인증·수상 기록 하나 (LLM 답의 모양)."""
    model_config = ConfigDict(extra="forbid")
    kind: Literal["인증", "인정", "확인", "수상", "등록"]
    name: QuotedValue                         # 기록 내용 (원문 그대로)
    when: QuotedValue                         # 시기 칸 (원문 그대로)
    rank: QuotedValue | None = None           # 수상 등급이 적혀 있을 때만
    original_card_id: str | None = None       # 같은 대상을 가리키는 원문 카드 ID, 없으면 None


class HistoryExtraction(BaseModel):
    """연혁 문서 하나에 대한 LLM 답."""
    model_config = ConfigDict(extra="forbid")
    items: list[HistoryItem] = []


class HistoryCandidate(NamedTuple):
    """인용을 확인한 연혁 기록 하나."""
    kind: str
    name: SourcedValue[str]
    when: SourcedValue[Period]
    rank: SourcedValue[str]
    original_card_id: str | None
    document: Document
    extracted_by: str = "코드"      # 읽은 방법: "코드" 또는 "LLM:<모델>"


HISTORY_TASK = "certification_history"
HISTORY_LLM_TASK = "history"   # 설정(llm.models)의 작업 이름
HISTORY_TASK_VERSION = 1
HISTORY_INSTRUCTION = """당신은 회사 연혁 표에서 인증·인정·확인·수상·등록 기록만 골라내는 일을 한다.
입력은 "[블록 번호] 위치 | 글자" 줄들이다. 같은 행의 칸들이 한 기록이다.
- 인증(예: ISO 인증), 인정(예: 기업부설연구소 인정), 확인(예: 벤처기업 확인), 수상, 등록(예: 공급기관 등록)에 해당하는 기록만 고른다.
  설립, 제품 출시, 사업 수행, 과정 개발 같은 기록은 고르지 않는다.
- name(기록 내용), when(그 행의 시기 칸), rank(수상 등급이 적혀 있을 때만, 예: 최우수상, 대상)는 원문 글자 그대로 쓴다.
  값마다 그 값이 있는 블록 번호(block)와 그 블록 글자의 일부(quote, 값을 포함)를 붙인다. 원문에 없는 값은 만들지 않는다.
- original_card_id: 아래 원문 카드 가운데 같은 인증·수상을 가리키면 그 ID를 쓴다. 날짜나 등급이 원문과 달라도 같은 대상이면 그 ID다.
  해당하는 원문 카드가 없으면 null.
원문 카드:
{cards}"""
UNKNOWN_ORIGINAL_CARD = f"{UNDECIDED}: LLM이 가리킨 원문 카드가 없음 (미증명 카드로 둠)"


def is_date_cell(text: str) -> bool:
    """날짜만 적힌 칸인지 (예: "2023.05", "2021. 08.", "2018년 4월"). 날짜 뒤에 긴 글이 붙은 칸은 아니다."""
    return bool(text) and len(compact(text)) <= 12 and parse_period(text) is not None


def history_tables(document: Document, rules: Rules) -> list[dict[int, dict[int, Block]]]:
    """연혁 표: 날짜 칸이 있는 행이 min_date_rows개 이상인 문서 표 (날짜 칸이 몇 번째 열이든)."""
    tables = []
    for table_key, rows in group_cells_by_table(document.blocks).items():
        if isinstance(table_key, str):   # 엑셀 시트는 연혁 표로 보지 않는다
            continue
        date_rows = sum(1 for row in rows.values() if any(is_date_cell(cell.text) for cell in row.values()))
        if date_rows >= rules.certification.history.min_date_rows:
            tables.append(rows)
    return tables


def find_history_block_indexes(document: Document, rules: Rules) -> list[int]:
    """연혁 표의 블록 순번들 (LLM에 보낼 글자). 없으면 빈 목록."""
    index_of = {id(block): index for index, block in enumerate(document.blocks)}
    return [
        index_of[id(block)]
        for rows in history_tables(document, rules)
        for block in sorted((block for row in rows.values() for block in row.values()), key=lambda block: index_of[id(block)])
    ]


def original_card_words(card: CertificationCard, rules: Rules) -> set[str]:
    """원문 카드를 알아볼 낱말: 이름과 원문 파일명의 낱말에서 증명 문서 이름(인증서, 상장 …)과 연도를 뺀 것.

    예: 기업부설연구소_인정서.pdf → {"기업부설연구소"}, 상장_AI교육경진대회_2024.pdf → {"ai교육경진대회"}.
    """
    generic = {compact(word) for words in rules.certification.kinds.values() for word in words}
    texts = [card.name.value or "", card.title.value or ""]
    texts += [PurePosixPath(source.original_name).stem for source in card.sources]
    words = set()
    for text in texts:
        for word in re.split(r"[\s_()\[\]·,:/-]+", text):
            word = compact(word)
            for name in generic:   # "벤처기업확인서" → "벤처기업"
                if word.endswith(name) and len(word) > len(name):
                    word = word[: -len(name)]
            if len(word) >= 3 and word not in generic and not word.isdigit():
                words.add(word)
    return words


def match_original_card(kind: str, name: str, original_cards: list[CertificationCard], rules: Rules) -> str | None:
    """연혁 기록과 같은 대상을 가리키는 원문 카드 ID: 종류가 같고 낱말(original_card_words)이 기록 이름에 가장 많이 든 카드.

    맞는 낱말이 없거나, 가장 많이 맞는 카드가 둘 이상이면 None (미증명 카드로 둔다).
    """
    compact_name = compact(name)
    scores = [
        (sum(word in compact_name for word in original_card_words(card, rules)), card.card_id)
        for card in original_cards if card.kind == kind
    ]
    best = max((score for score, _ in scores), default=0)
    winners = [card_id for score, card_id in scores if score == best]
    return winners[0] if best > 0 and len(winners) == 1 else None


def read_code_history_candidates(
    document: Document, original_cards: list[CertificationCard], rules: Rules,
) -> list[HistoryCandidate]:
    """연혁 표의 행마다: 날짜 칸이 있고, 그 행의 다른 칸에 인증·수상 말(history.kind_keywords)이 있으면 기록 하나.

    내용은 날짜 아닌 칸 가운데 가장 긴 칸이다. 종류는 내용 칸의 말로 정하고, 없으면 그 행의 다른 칸(구분 칸)의 말로 정한다.
    시기는 날짜 칸. 등급은 수상 기록의 내용에 상장 등급 단어(award_ranks)가 있을 때만이다
    ("대상"은 "교직원 대상"처럼 다른 뜻으로도 쓰이므로 등급 단어만으로는 수상으로 보지 않는다).
    """
    keywords = rules.certification.history.kind_keywords
    candidates = []
    for rows in history_tables(document, rules):
        for row in rows.values():
            cells = [row[column] for column in sorted(row) if row[column].text]
            date_cells = [cell for cell in cells if is_date_cell(cell.text)]
            text_cells = [cell for cell in cells if cell not in date_cells]
            if not date_cells or not text_cells:
                continue
            content = max(text_cells, key=lambda cell: len(cell.text))
            # 종류는 내용 칸의 말을 먼저 본다 ("인증 | 벤처기업 확인"은 확인). 내용 칸에 말이 없으면 행의 다른 칸 (구분 칸)
            kind = first_keyword_match(content.text, keywords) or first_keyword_match(
                " ".join(cell.text for cell in text_cells), keywords)
            if kind is None:
                continue
            rank = award_rank_word(content.text, rules) if kind == "수상" else None
            candidates.append(HistoryCandidate(
                kind=kind,
                name=make_sourced_value(document, [content], keep_text),
                when=make_sourced_value(document, [date_cells[0]], parse_period),
                rank=SourcedValue(value=rank, evidence=[make_evidence(document, content)]) if rank else SourcedValue(),
                original_card_id=match_original_card(kind, content.text, original_cards, rules),
                document=document,
            ))
    return candidates


def describe_original_cards(cards: list[CertificationCard]) -> str:
    """LLM에 알려 줄 원문 카드 목록 (ID, 종류, 이름, 날짜, 등급)."""
    lines = []
    for card in cards:
        name = card.name.value or card.title.value or ""
        dates = [f"{label} {value.value}" for label, value in (("발급", card.issued), ("최초", card.first_certified))
                 if value.value is not None]
        rank = f" | 등급 {card.rank.value}" if card.rank.value else ""
        lines.append(f"- {card.card_id} | {card.kind} | {name} | {', '.join(dates) or '날짜 없음'}{rank}")
    return "\n".join(lines) or "(없음)"


def history_request(
    document: Document, original_cards: list[CertificationCard], rules: Rules,
) -> tuple[str, str, str] | None:
    """문서 하나의 연혁 LLM 요청: (저장 이름, 지시문, 보낼 글자). 연혁 표가 없으면 None.

    저장 이름에는 원문 카드 목록도 들어간다. 원문 카드가 바뀌면 잇는 판단이 달라질 수 있어 다시 부른다.
    """
    indexes = find_history_block_indexes(document, rules)
    if not indexes:
        return None
    cards_text = describe_original_cards(original_cards)
    cards_hash = hashlib.sha256(cards_text.encode("utf-8")).hexdigest()[:12]
    key = cache_key(HISTORY_TASK, HISTORY_TASK_VERSION, rules.llm.models["history"], f"{document.file.file_id}|{cards_hash}")
    return key, HISTORY_INSTRUCTION.replace("{cards}", cards_text), render_blocks(document, indexes)


def history_requests(store_dir: Path | str, rules: Rules) -> list[LLMRequest]:
    """연혁 LLM 요청들 (연혁 표가 있는 문서마다)."""
    original_cards = build_original_certification_cards(store_dir, rules).cards
    requests = []
    for document in load_documents_by_type(store_dir, set(rules.certification.history.document_types)):
        request = history_request(document, original_cards, rules)
        if request is not None:
            key, instruction, text = request
            requests.append(LLMRequest(HISTORY_LLM_TASK, document.file.original_name, key, instruction, text,
                                       HistoryExtraction))
    return requests


def run_history_llm(store_dir: Path | str, rules: Rules, provider: LLMProvider) -> tuple[list[str], list[str]]:
    """저장본이 없는 연혁 문서마다 LLM을 불러 결과를 저장한다. 돌려주는 값: (새로 처리한 문서, 거절된 문서).

    이미 저장본이 있는 문서는 다시 부르지 않는다 (비용, 외부 전송을 줄이기 위해).
    """
    return run_requests(store_dir, history_requests(store_dir, rules), lambda task: provider)


def read_history_candidates(
    store_dir: Path | str, rules: Rules, original_cards: list[CertificationCard],
) -> tuple[list[HistoryCandidate], list[str]]:
    """연혁 기록을 읽는다. 돌려주는 값: (기록들, 아직 LLM을 부르지 않은 문서 — 늘 빈 목록).

    문서마다 저장된 LLM 결과가 있으면 그것(인용 확인)을, 없으면 코드가 읽은 기록(read_code_history_candidates)을 쓴다.
    LLM은 고를 때만 쓰는 것이라(cards llm) 부르지 않았다고 확인할 것에 올리지 않는다.
    """
    candidates, pending = [], []
    history_types = set(rules.certification.history.document_types)
    for document in load_documents_by_type(store_dir, history_types):
        request = history_request(document, original_cards, rules)
        if request is None:
            continue
        extraction = load_cached(store_dir, request[0], HistoryExtraction)
        if extraction is None:
            candidates += read_code_history_candidates(document, original_cards, rules)
            continue
        for item in extraction.items:
            candidates.append(HistoryCandidate(
                kind=item.kind,
                name=verify_quoted(document, item.name, keep_text),
                when=verify_quoted(document, item.when, parse_period),
                rank=verify_quoted(document, item.rank, keep_text),
                original_card_id=item.original_card_id,
                document=document,
                extracted_by=f"LLM:{rules.llm.models['history']}",
            ))
    return candidates, pending


def award_rank_word(text: str | None, rules: Rules) -> str | None:
    """글자에서 상장 등급 단어를 찾는다 (긴 것부터). 예: "2위(최우수상)" → 최우수상. 없으면 None."""
    for rank in sorted(rules.certification.award_ranks, key=len, reverse=True):
        if text and compact(rank) in compact(text):
            return rank
    return None


def original_date(card: CertificationCard) -> Period | None:
    """원문 카드의 대표 날짜: 발급일 → 최초 인증일 → 유효기간 시작. 없으면 None."""
    for value in (card.issued.value, card.first_certified.value, card.validity.value and card.validity.value.start):
        if value:
            return parse_period(value.isoformat())
    return None


def merge_history(
    original_cards: list[CertificationCard], candidates: list[HistoryCandidate], rules: Rules,
) -> list[CertificationCard]:
    """연혁 기록을 인증·수상 카드에 합친다 (원문 우선).

    - 원문 카드를 가리키는 기록: 원문 값은 그대로 두고 출처만 더한다. 시기가 원문 날짜와 다르거나
      수상 등급이 다르면 불일치로 남긴다 (예: 소개서의 연구소 2021.08 ↔ 원문 2022-08-17, Q29).
    - 원문이 없는 기록: 미증명 카드가 된다 (예: 공급기관 등록, Q13). 같은 종류·이름의 기록은 한 카드로 묶는다.
    - LLM이 없는 원문 카드 ID를 가리키면 미증명 카드로 두고 판단 불가를 남긴다.
    """
    cards = {card.card_id: card for card in original_cards}
    unmatched: dict[tuple[str, str], list[tuple[HistoryCandidate, list[str]]]] = {}
    for candidate in candidates:
        if candidate.original_card_id in cards:
            card = cards[candidate.original_card_id]
            cards[card.card_id] = card.model_copy(update={
                "sources": card.sources + [make_card_source(candidate.document, first_location(candidate),
                                                            extracted_by=candidate.extracted_by)],
                "differences": merge_same_differences(card.differences + history_differences(card, candidate, rules)),
                "problems": card.problems + [
                    f"{value.problem} (연혁, {candidate.document.file.original_name})"
                    for value in (candidate.name, candidate.when, candidate.rank) if value.problem
                ],
            })
            continue
        problems = [UNKNOWN_ORIGINAL_CARD] if candidate.original_card_id else []
        name_key = compact(candidate.name.value) if candidate.name.value else f"{candidate.document.file.file_id}|{id(candidate)}"
        unmatched.setdefault((candidate.kind, name_key), []).append((candidate, problems))

    new_cards = []
    for (kind, name_key), group in unmatched.items():
        first = group[0][0]
        differences = [
            Difference(field="when", kind=DifferenceKind.MISMATCH, other_value=display_value(other.when.value),
                       evidence=other.when.evidence)
            for other, _ in group[1:]
            if other.when.value and first.when.value and not same_period(other.when.value, first.when.value)
        ]
        problems = [problem for _, group_problems in group for problem in group_problems]
        problems += [value.problem for value in (first.name, first.when, first.rank) if value.problem]
        new_cards.append(CertificationCard(
            card_id=make_stable_id("cert", f"history|{kind}|{name_key}"),
            grade=evidence_grade([candidate.document.file.document_type for candidate, _ in group], rules, CERTIFICATION),
            kind=kind,
            name=first.name,
            when=first.when,
            rank=first.rank,
            sources=[make_card_source(candidate.document, first_location(candidate), extracted_by=candidate.extracted_by)
                     for candidate, _ in group],
            differences=merge_same_differences(differences),
            problems=list(dict.fromkeys(problems)),
        ))
    return list(cards.values()) + new_cards


def first_location(candidate: HistoryCandidate) -> Location | None:
    """연혁 기록의 대표 위치 (기록 내용 칸)."""
    return candidate.name.evidence[0].location if candidate.name.evidence else None


def history_differences(card: CertificationCard, candidate: HistoryCandidate, rules: Rules) -> list[Difference]:
    """원문 카드와 연혁 기록의 차이: 시기(원문 날짜와 거친 쪽 정밀도로 비교), 수상 등급(등급 단어로 비교)."""
    differences = []
    card_date = original_date(card)
    if card_date and candidate.when.value and not same_period(card_date, candidate.when.value):
        differences.append(Difference(field="when", kind=DifferenceKind.MISMATCH,
                                      other_value=display_value(candidate.when.value), evidence=candidate.when.evidence))
    if card.rank.value and candidate.rank.value:
        if award_rank_word(card.rank.value, rules) != award_rank_word(candidate.rank.value, rules):
            differences.append(Difference(field="rank", kind=DifferenceKind.MISMATCH,
                                          other_value=candidate.rank.value, evidence=candidate.rank.evidence))
    return differences


def build_original_certification_cards(store_dir: Path | str, rules: Rules) -> CardBuild[CertificationCard]:
    """store의 인증·수상 원문(proof_documents의 "인증·수상" 문서)으로 카드를 만든다. 원문 하나가 카드 하나다."""
    def read_document(document: Document) -> list[CertificationCard]:
        """원문 하나 → 카드 하나 (읽을 값이 없으면 빈 목록)."""
        card = read_certification_card(document, rules)
        return [card] if card else []

    return CardBuild(*read_each_document(
        store_dir, proof_document_types(rules, CERTIFICATION), read_document,
    ))


def build_certification_cards(
    store_dir: Path | str, rules: Rules, extra_candidates: list[HistoryCandidate] | None = None,
) -> CardBuild[CertificationCard]:
    """인증·수상 카드: 원문 카드에 연혁 기록(저장된 LLM 결과, 없으면 코드가 읽은 기록)을 합친다 (저장은 하지 않음).

    extra_candidates는 다른 곳(지난 제안서 A2)에서 읽은 인증·수상 기록이다. 같은 규칙으로 원문 카드와 잇는다.
    """
    originals = build_original_certification_cards(store_dir, rules)
    candidates, pending = read_history_candidates(store_dir, rules, originals.cards)
    merged = merge_history(originals.cards, candidates + list(extra_candidates or []), rules)
    return CardBuild(merged, originals.unread_names, pending)
