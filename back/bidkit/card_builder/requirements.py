"""⑥ 진입 요구 조건 카드: 샘플 공고와 지난 제안서를 공고 구조 파서(outline)로 읽어 요구 항목 카드를 만든다 (LLM 없음).

- 샘플 공고 (requirements.notice_document_types): 항목 나무의 항목마다 "요구" 카드
  제목만 있는 항목(아래 항목이 있고 글자가 짧음), 표지 줄, 표의 머리글 항목, 제외 종류(문의처 등)는 카드로 만들지 않는다.
- 지난 제안서 (requirements.proposal_document_types): 요구 → 대응 표의 행마다 "대응 사례" 카드,
  요구 말(과업지시서 등)이 있는 문장마다 "요구 언급" 카드 (출처 줄처럼 mention_skip_prefixes로 시작하는 문장은 뺌)
  제안서 카드의 요구 종류는 참고다 (제안서 목차는 공고 목차와 다르므로 못 정해도 판단 불가로 남기지 않음)

요구 종류(category)는 위 단계 제목을 가까운 것부터 보고, 없으면 항목 자기 글자를 본다 (config의 키워드).
정하지 못하면 판단 불가로 남긴다. 무엇에 대한 요구인지(subjects)는 항목 글자의 키워드와 숫자 조건 모양으로 붙인다.

B2 (LLM, 공고 묶음마다): 코드가 종류를 못 정한 요구 항목만 LLM에 보내 종류와 대상을 받는다 (env build --llm으로 실행, 결과 저장).
저장된 결과가 있으면 그 항목의 종류를 채우고 classified_by에 모델을 남긴다. 요구가 아니라고 한 항목(제외)은 카드에서 뺀다.
LLM이 목록에 없는 종류를 주면 쓰지 않고 판단 불가로 남긴다. 결과가 아직 없는 묶음은 LLM 미실행으로 알린다.

공고 묶음 (notice_groups, make_group): 공고 하나를 이루는 문서들 (공고문, 제안요청서, 과업지시서 등 1~3개).

- 공고 폴더 바로 아래의 하위 폴더 하나가 공고 하나다 (예: 06_성능테스트/1, 06_성능테스트/2).
  하위 폴더 없이 파일이 바로 있으면 그 폴더 전체가 공고 하나다 (예: 01_예시공고).
- 판단과 요구 정리는 묶음마다 따로 한다. 다른 묶음의 문서를 섞지 않는다.
- 같은 묶음 안에서 이름이 같고 형식만 다른 파일(예: 공고서.hwpx, 공고서.pdf)은 같은 공고로 보고 하나만 읽는다.
  어느 형식을 읽을지는 config의 notice_groups.format_priority 순서다. 읽지 않은 파일은 skipped에 이유와 함께 남긴다.
"""
from __future__ import annotations

from pathlib import Path, PurePosixPath
from typing import NamedTuple

from ..config import Rules
from ..llm_client import LLMRequest, cache_key, content_hash, load_cached
from ..reading.block_tools import (
    compact,
    first_keyword_match,
    has_any_word,
    marker_kind,
    mask_with_evidence,
)
from ..reading.document_outline import OutlineNode, build_outline, requirement_pairs
from ..reading.read_files import load_documents_by_type
from ..schemas import Document, RequirementCard, RequirementLabels, SourcedValue
from .common import (
    UNDECIDED,
    CardBuild,
    make_card_source,
    make_evidence,
    make_stable_id,
    read_each_document,
)

REQUIREMENT_CARDS_FILE = "requirement_cards.jsonl"
REQUIREMENT_UNCLASSIFIED = f"{UNDECIDED}: 요구 종류를 정하지 못함 (위 단계 제목과 항목 글자에 아는 키워드가 없음)"
TITLE_MATCH_LENGTH = 40   # 키워드는 제목·항목 글자의 앞부분에서만 찾는다 (긴 문장 속 낱말에 끌려가지 않게)
CONDITION_SUBJECTS = {"금액": "금액", "기간": "기간", "날짜": "기간", "등급": "신용"}   # 숫자 조건 모양 → 무엇에 대한 요구인지


def build_requirement_cards(store_dir: Path | str, rules: Rules) -> CardBuild[RequirementCard]:
    """샘플 공고의 요구 카드와 지난 제안서의 대응 사례·요구 언급 카드를 만든다 (저장은 하지 않음, LLM은 부르지 않음).

    공고는 공고 묶음(notice_groups)으로 읽는다: 카드마다 묶음 이름이 붙고, 같은 공고의 다른 형식 파일은 하나만 읽는다.
    저장된 B2 결과(공고 묶음마다 요구 종류)가 있으면 반영한다.
    """
    notices, proposals, unread = read_requirement_cards(store_dir, rules)
    labeled, pending, problems = [], [], []
    for group_name in dict.fromkeys(card.group for card in notices):
        group_cards = [card for card in notices if card.group == group_name]
        group_cards, group_pending, group_problems = label_group_requirements(store_dir, group_name, group_cards, rules)
        labeled += group_cards
        pending += group_pending
        problems += group_problems
    return CardBuild(labeled + proposals, unread, pending, problems)


def read_group_requirements(group: NoticeGroup, rules: Rules) -> tuple[list[RequirementCard], list[str]]:
    """공고 묶음 하나의 요구 카드 (코드만, 문서 순서)와 요구를 하나도 읽지 못한 문서.

    샘플 공고(환경세팅)와 실행 때 넣은 공고 묶음이 같은 함수를 쓴다 (요구 뽑는 방법이 하나뿐이게).
    """
    cards, unread = [], []
    for document in group.documents:
        document_cards = [card.model_copy(update={"group": group.name}) for card in read_notice(document, rules)]
        if not document_cards:
            unread.append(document.file.original_name)
        cards += document_cards
    return cards, unread


def label_group_requirements(
    llm_store_dir: Path | str, group_name: str, cards: list[RequirementCard], rules: Rules,
) -> tuple[list[RequirementCard], list[str], list[tuple[str, str]]]:
    """공고 묶음 하나의 요구 카드에 저장된 B2 결과를 반영한다. 돌려주는 값: (카드들, LLM 미실행, (카드 ID, 문제)들).

    llm_store_dir는 LLM 결과가 저장된 store다 (환경세팅 store를 실행 묶음도 같이 쓴다).
    """
    pending, problems = [], []
    for part in requirement_label_parts(group_name, cards, rules):
        labels = load_cached(llm_store_dir, part.request.key, RequirementLabels)
        if labels is None:
            pending.append(f"요구 종류 붙이기: {part.request.target}")
            continue
        cards, part_problems = apply_requirement_labels(cards, part.cards, labels, rules)
        problems += part_problems
    return cards, pending, problems


def read_requirement_cards(
    store_dir: Path | str, rules: Rules,
) -> tuple[list[RequirementCard], list[RequirementCard], list[str]]:
    """코드만으로 읽은 요구 카드: (공고의 요구 카드, 지난 제안서의 대응 사례·요구 언급 카드, 읽지 못한 문서)."""
    settings = rules.requirements
    notices, unread_notices = [], []
    for group in notice_groups(store_dir, set(settings.notice_document_types), rules):
        group_cards, group_unread = read_group_requirements(group, rules)
        notices += group_cards
        unread_notices += group_unread
    proposals, unread_proposals = read_each_document(
        store_dir, set(settings.proposal_document_types), lambda document: read_proposal(document, rules),
    )
    return notices, proposals, unread_notices + unread_proposals


# ---------------------------------------------------------------- B2: LLM이 요구 종류 붙이기

REQUIREMENT_LABEL_TASK = "requirements"
REQUIREMENT_LABEL_VERSION = 2
REQUIREMENT_LABEL_INSTRUCTION = """당신은 입찰 공고의 요구 항목마다 요구 종류를 붙이는 일을 한다.
입력은 "[번호] 위 단계 제목 | 항목 글자" 줄들이다. 한 공고의 항목 가운데 종류를 정하지 못한 것만 들어 있다.
- category: 아래 요구 종류 가운데 하나를 글자 그대로 쓴다. 요구가 아닌 줄(인사말, 기관 소개, 서식 작성 안내 등)은 "{excluded}".
  공고 뒤에 붙은 제출 서식(채워 낼 양식) 안의 글도 "{excluded}"다: 서식 번호·제목(예: 【서식 제3호】 서약서), 수신자("○○ 귀하"),
  서명·날짜 칸, 빈칸과 체크 칸, 제출자가 서약하거나 동의하는 문구. 그 서식을 내라는 요구는 공고의 제출 서류 목록에 따로 있다.
  다만 서식 안이라도 자격·실적 조건(건수, 기간, 인정 범위 등)을 정한 문장은 제외하지 않는다.
  공고 본문의 사업 개요 줄("건명: …", "발주기관: …", "용역명: …")은 서식이 아니다.
- subjects: 무엇에 대한 요구인지 아래 대상 가운데 해당하는 것만 쓴다 (없으면 빈 목록).
- 줄마다 하나씩 그 줄의 번호(number)를 붙여 답한다. 항목 글자를 다시 쓰지 않는다.
요구 종류: {categories}
대상: {subjects}"""
LABEL_NOT_IN_LIST = "판단 불가: LLM이 준 요구 종류가 설정의 목록에 없음 (쓰지 않음)"


def known_subjects(rules: Rules) -> list[str]:
    """요구 대상 이름들 (키워드로 붙이는 것 + 숫자 조건 모양으로 붙이는 것)."""
    return list(dict.fromkeys(list(rules.requirements.subjects) + list(CONDITION_SUBJECTS.values())))


def unlabeled_cards(cards: list[RequirementCard], group_name: str) -> list[RequirementCard]:
    """그 공고 묶음에서 코드가 종류를 못 정한 요구 카드들 (문서 순서)."""
    return [card for card in cards
            if card.group == group_name and card.kind == "요구" and REQUIREMENT_UNCLASSIFIED in card.problems]


class LabelPart(NamedTuple):
    """B2 요청 하나와 그 요청에 들어간 요구 카드들 (답의 번호는 이 카드들 안에서 1부터)."""
    cards: list[RequirementCard]
    request: LLMRequest


def requirement_label_parts(group_name: str, cards: list[RequirementCard], rules: Rules) -> list[LabelPart]:
    """공고 묶음 하나의 B2 요청들. 종류를 못 정한 요구가 없으면 빈 목록.

    보내는 글자는 "[번호] 위 단계 제목 | 항목 글자"뿐이다 (개인정보는 근거의 표시로 가림, 회사 정보는 보내지 않음).
    글자가 llm.max_chars_per_call을, 항목이 requirements.label_items_per_call을 넘으면 나눠 부른다
    (답이 길어져 모양이 깨지지 않게). 지시문은 설정이 같으면 늘 같은 글자라 프롬프트 캐시에 맞는다.
    저장 이름에는 묶음 이름을 넣지 않는다 (같은 공고면 이름이 달라도 다시 씀).
    """
    unlabeled = unlabeled_cards(cards, group_name)
    lines = [f"{card.path[-1] if card.path else '-'} | {mask_with_evidence(card.requirement.value or '', card.requirement.evidence)}"
             for card in unlabeled]
    parts: list[list[int]] = []
    for index, line in enumerate(lines):
        current = parts[-1] if parts else None
        too_long = current is not None and (len(current) >= rules.requirements.label_items_per_call or
                                            sum(len(lines[i]) for i in current) + len(line) > rules.llm.max_chars_per_call)
        if current is None or too_long:
            parts.append([])
        parts[-1].append(index)
    instruction = (REQUIREMENT_LABEL_INSTRUCTION
                   .replace("{excluded}", rules.requirements.excluded_category)
                   .replace("{categories}", ", ".join(rules.requirements.categories))
                   .replace("{subjects}", ", ".join(known_subjects(rules))))
    model = rules.llm.models[REQUIREMENT_LABEL_TASK]
    result = []
    for number, indexes in enumerate(parts, start=1):
        text = "\n".join(f"[{position}] {lines[index]}" for position, index in enumerate(indexes, start=1))
        key = cache_key(REQUIREMENT_LABEL_TASK, REQUIREMENT_LABEL_VERSION, model, content_hash(instruction, text))
        target = group_name if len(parts) == 1 else f"{group_name} ({number}/{len(parts)})"
        result.append(LabelPart([unlabeled[index] for index in indexes],
                                LLMRequest(REQUIREMENT_LABEL_TASK, target, key, instruction, text, RequirementLabels)))
    return result


def apply_requirement_labels(
    cards: list[RequirementCard], part_cards: list[RequirementCard], labels: RequirementLabels, rules: Rules,
) -> tuple[list[RequirementCard], list[tuple[str, str]]]:
    """저장된 B2 결과(요청 하나)를 그 요청의 카드들에 반영한다. 돌려주는 값: (카드들, (카드 ID, 문제)들).

    - 목록에 있는 종류: 종류를 채우고 판단 불가를 지운다. 대상은 코드가 붙인 것에 더한다 (목록에 있는 것만).
    - 제외: 요구가 아니므로 카드에서 뺀다.
    - 목록에 없는 종류: 쓰지 않고 판단 불가로 남긴다.
    """
    by_number = {number: card for number, card in enumerate(part_cards, start=1)}
    model = rules.llm.models[REQUIREMENT_LABEL_TASK]
    subjects = set(known_subjects(rules))
    replaced: dict[str, RequirementCard | None] = {}
    problems = []
    for label in labels.items:
        card = by_number.get(label.number)
        if card is None:
            continue
        if label.category == rules.requirements.excluded_category:
            replaced[card.card_id] = None
        elif label.category in rules.requirements.categories:
            replaced[card.card_id] = card.model_copy(update={
                "category": SourcedValue(value=label.category, evidence=card.requirement.evidence),
                "subjects": list(dict.fromkeys(card.subjects + [subject for subject in label.subjects if subject in subjects])),
                "classified_by": f"LLM:{model}",
                "problems": [problem for problem in card.problems if problem != REQUIREMENT_UNCLASSIFIED],
            })
        else:
            problems.append((card.card_id, f"{LABEL_NOT_IN_LIST} ('{label.category}')"))
    updated = []
    for card in cards:
        if card.card_id not in replaced:
            updated.append(card)
        elif replaced[card.card_id] is not None:
            updated.append(replaced[card.card_id])
    return updated, problems


def requirement_label_requests(store_dir: Path | str, rules: Rules) -> list[LLMRequest]:
    """B2 요청들 (공고 묶음마다, 종류를 못 정한 요구가 있는 묶음만)."""
    notices, _, _ = read_requirement_cards(store_dir, rules)
    return [part.request for group_name in dict.fromkeys(card.group for card in notices)
            for part in requirement_label_parts(group_name, notices, rules)]


def read_notice(document: Document, rules: Rules) -> list[RequirementCard]:
    """공고 문서 하나의 요구 카드들 (문서 순서). 샘플 공고와 실행 때 넣은 공고가 같이 쓴다."""
    nodes = build_outline(document, rules)
    by_id = {node.node_id: node for node in nodes}
    parent_ids = {node.parent_id for node in nodes if node.parent_id}
    cards = []
    for node in nodes:
        if node.kind in ("제목", "표지") or (node.kind == "표" and node.node_id in parent_ids):
            continue   # 장 제목, 표지 줄(공고 번호·사업명·날짜), 표 머리글 (행 카드에 머리글이 들어 있음)
        if node.node_id in parent_ids and len(marker_kind(node.text)[1]) <= rules.requirements.heading_max_length:
            continue   # 아래 항목을 묶는 제목일 뿐인 항목 (예: "2. 입찰참가자격")
        card = make_requirement_card(document, node, by_id, "요구", rules)
        if card.category.value != rules.requirements.excluded_category:
            cards.append(card)
    return cards


def read_proposal(document: Document, rules: Rules) -> list[RequirementCard]:
    """지난 제안서 하나의 대응 사례(요구 → 대응 표의 행)와 요구 언급(요구 말이 있는 문장) 카드들."""
    nodes = build_outline(document, rules)
    by_id = {node.node_id: node for node in nodes}
    cards = []
    for node in requirement_pairs(nodes):
        cards.append(make_requirement_card(
            document, node, by_id, "대응 사례", rules, requirement=node.requirement, response=node.response,
        ))
    skip_prefixes = tuple(rules.requirements.mention_skip_prefixes)
    for node in nodes:
        if node.requirement_hint == "요구 언급" and not marker_kind(node.text)[1].startswith(skip_prefixes):
            cards.append(make_requirement_card(document, node, by_id, "요구 언급", rules))
    return cards


def make_requirement_card(
    document: Document,
    node: OutlineNode,
    by_id: dict[str, OutlineNode],
    kind: str,
    rules: Rules,
    requirement: str | None = None,
    response: str = "",
) -> RequirementCard:
    """항목 하나로 요구 카드를 만든다. 근거는 항목의 원문 블록들이다 (요구·대응 글자는 원문 그대로)."""
    evidence = [make_evidence(document, document.blocks[index]) for index in node.block_indexes]
    category = find_category(document, node, by_id, rules)
    text = node.text if requirement is None else requirement
    return RequirementCard(
        card_id=make_stable_id("requirement", f"{document.file.file_id}|{node.node_id}"),
        kind=kind,
        category=category,
        subjects=find_subjects(text, node, rules),
        path=node.path,
        requirement=SourcedValue(value=text, evidence=evidence),
        response=SourcedValue(value=response, evidence=evidence) if response else SourcedValue(),
        conditions=node.conditions,
        sources=[make_card_source(document, node.location)],
        # 종류를 꼭 정해야 하는 것은 공고의 요구뿐이다. 제안서는 제안서 자체의 목차를 따르므로 참고로만 붙인다.
        problems=[REQUIREMENT_UNCLASSIFIED] if kind == "요구" and not category.value else [],
    )


def find_category(
    document: Document, node: OutlineNode, by_id: dict[str, OutlineNode], rules: Rules,
) -> SourcedValue[str]:
    """요구 종류: 처음 맞는 키워드의 종류. 보는 순서는
    1. 항목이 "제목 : 내용" 모양이면 그 제목 (예: "2. 업체선정방법 : 일반경쟁입찰"은 위 장 제목보다 자기 제목이 맞다)
    2. 위 단계 항목을 가까운 것부터 (예: 입찰일정 표의 "우선협상대상자 통보" 행은 입찰일정)
    3. 자기 글자의 앞부분

    근거는 키워드가 맞은 항목의 첫 블록이다 (왜 그 종류인지 보이게). 못 정하면 빈칸.
    """
    texts: list[tuple[str, OutlineNode]] = []
    if node.kind == "항목" and ":" in node.text:
        texts.append((node.text.split(":")[0], node))
    current = node
    while current.parent_id:
        current = by_id[current.parent_id]
        texts.append((current.text, current))
    texts.append((node.text, node))
    for text, item in texts:
        category = first_keyword_match(text[:TITLE_MATCH_LENGTH], rules.requirements.categories)
        if category:
            return SourcedValue(value=category, evidence=[make_evidence(document, document.blocks[item.block_indexes[0]])])
    return SourcedValue()


def find_subjects(text: str, node: OutlineNode, rules: Rules) -> list[str]:
    """무엇에 대한 요구인지: 글자의 키워드(설정 순서)와 숫자 조건 모양 (예: 금액 조건이 있으면 금액)."""
    subjects = [
        subject for subject, words in rules.requirements.subjects.items()
        if has_any_word(text, words)
    ]
    for condition in node.conditions:
        subject = CONDITION_SUBJECTS.get(condition.kind)
        if subject and subject not in subjects:
            subjects.append(subject)
    return subjects


class NoticeGroup(NamedTuple):
    """공고 묶음 하나."""
    name: str                          # 묶음 이름 (예: "06_성능테스트/1", "01_예시공고")
    documents: list[Document]          # 읽을 문서 (자료 폴더 순서)
    skipped: list[tuple[str, str]]     # (읽지 않은 문서의 원본 이름, 이유)


def group_name(original_name: str) -> str:
    """문서가 든 공고 묶음 이름: 역할 폴더 아래 하위 폴더가 있으면 "역할 폴더/하위 폴더", 없으면 역할 폴더."""
    parts = PurePosixPath(original_name).parts
    return "/".join(parts[:2]) if len(parts) >= 3 else parts[0]


def notice_groups(store_dir: Path | str, document_types: set[str], rules: Rules) -> list[NoticeGroup]:
    """문서 유형이 document_types인 문서들을 공고 묶음으로 나눈다 (자료 폴더 순서)."""
    by_group: dict[str, list[Document]] = {}
    for document in load_documents_by_type(store_dir, document_types):
        by_group.setdefault(group_name(document.file.original_name), []).append(document)
    return [make_group(name, documents, rules) for name, documents in by_group.items()]


def make_group(name: str, documents: list[Document], rules: Rules) -> NoticeGroup:
    """문서들을 공고 묶음 하나로: 이름이 같고 형식만 다른 파일은 format_priority 순서로 하나만 읽는다.

    샘플 공고(폴더로 나눈 묶음)와 실행 때 넣은 묶음(store 하나가 묶음 하나)이 같이 쓴다.
    """
    priority = {format_name: number for number, format_name in enumerate(rules.notice_groups.format_priority)}
    by_stem: dict[str, list[Document]] = {}
    for document in documents:
        by_stem.setdefault(compact(PurePosixPath(document.file.original_name).stem), []).append(document)
    keep, skipped = [], []
    for same_name in by_stem.values():
        chosen = min(same_name, key=lambda document: priority.get(document.file.file_format, len(priority)))
        keep.append(chosen)
        skipped += [
            (document.file.original_name, f"같은 이름의 다른 형식이라 {chosen.file.file_format}를 읽음")
            for document in same_name if document is not chosen
        ]
    order = {id(document): number for number, document in enumerate(documents)}
    return NoticeGroup(name, sorted(keep, key=lambda document: order[id(document)]), skipped)
