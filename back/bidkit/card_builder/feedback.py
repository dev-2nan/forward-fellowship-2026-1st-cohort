"""결과 피드백 (카테고리 ⑧): 결과 통보와 평가의견을 이은 과거 입찰 결과. 판정 계산에는 쓰지 않는 참고 정보다."""
from __future__ import annotations

from pathlib import Path

from ..blocks import (
    compact,
    group_cells_by_table,
    labels_to_fields,
    parse_single_date,
)
from ..cards import BidResult, ItemOpinion, SourcedValue
from ..ingest import load_documents_by_type
from ..records import Document
from ..rules import Rules, first_keyword_match
from .common import (
    UNDECIDED,
    CardBuild,
    keep_text,
    labeled_blocks,
    make_card_source,
    make_evidence,
    make_sourced_field,
    make_sourced_value,
    make_stable_id,
)

BID_RESULTS_FILE = "bid_results.jsonl"
OUTCOME_FROM_FILE_NAME = "파일명 기준: 본문에 결과 표현이 없어 파일명으로 판단함"
OUTCOME_CONFLICT = f"{UNDECIDED}: 본문에 선정·탈락 표현이 엇갈림"
OUTCOME_MISSING = f"{UNDECIDED}: 본문·파일명에 결과 표현이 없음"
UNLINKED_EVALUATION = "연결 안 됨: 같은 사업 이름의 결과 통보가 없어 평가의견만 있음"


# ================================================================ 과거 입찰 결과 (참고 정보, 판정에 쓰지 않음)

def project_key(original_name: str) -> str:
    """결과 통보와 평가의견을 잇는 사업 이름: 파일명(확장자 제외)의 마지막 "_" 뒤.

    예: "04_결과자료/결과통보_02_탈락_이러닝플랫폼구축.txt" → "이러닝플랫폼구축"
    """
    return compact(Path(original_name).stem.rsplit("_", 1)[-1])


def find_outcome(document: Document, rules: Rules) -> SourcedValue[str]:
    """결과 통보에서 선정/탈락을 정한다. 확실할 때만 정하고, 아니면 판단 불가로 넘긴다.

    - 줄마다 결과 표현(config의 outcome_keywords)을 본다. 한 줄에 두 표현이 다 있으면 설정의 앞 것을 쓴다
      (예: "선정되지 못하였습니다"는 탈락).
    - 표현이 있는 줄들이 모두 같은 결과면: 그 결과, 근거는 그 줄들
    - 줄마다 결과가 엇갈리면: 판단 불가, 근거로 엇갈린 줄들을 남긴다
    - 본문에 없으면 파일명으로 정하고 "파일명 기준"으로 남긴다. 파일명에도 없으면 판단 불가.
    """
    keywords = rules.bid_results.outcome_keywords
    matched = [(first_keyword_match(block.text, keywords), block) for block in document.blocks]
    matched = [(outcome, block) for outcome, block in matched if outcome]
    evidence = [make_evidence(document, block) for _, block in matched]
    outcomes = {outcome for outcome, _ in matched}
    if len(outcomes) == 1:
        return SourcedValue(value=outcomes.pop(), evidence=evidence)
    if len(outcomes) > 1:
        return SourcedValue(evidence=evidence, problem=OUTCOME_CONFLICT)
    outcome = first_keyword_match(Path(document.file.original_name).name, keywords)
    if outcome:
        return SourcedValue(value=outcome, problem=OUTCOME_FROM_FILE_NAME)
    return SourcedValue(problem=OUTCOME_MISSING)


def read_item_opinions(document: Document, rules: Rules) -> list[ItemOpinion]:
    """평가의견 표에서 "평가 항목 → 의견" 행들을 읽는다.

    첫 칸이 머리글(config의 opinion_table_headers)인 행을 찾고, 같은 표의 그 아래 행마다
    첫 칸을 항목, 둘째 칸을 의견으로 읽는다. 항목이 빈 행은 건너뛴다.
    """
    headers = {compact(header) for header in rules.bid_results.opinion_table_headers}
    opinions = []
    for rows in group_cells_by_table(document.blocks).values():
        header_rows = sorted(number for number, row in rows.items() if 0 in row and compact(row[0].text) in headers)
        for header_row in header_rows:
            row_number = header_row + 1
            while row_number in rows and 0 in rows[row_number]:
                item_block, opinion_block = rows[row_number][0], rows[row_number].get(1)
                if item_block.text:
                    opinion_blocks = [opinion_block] if opinion_block else []
                    opinion = make_sourced_value(document, opinion_blocks, keep_text, [item_block])
                    opinions.append(ItemOpinion(item=item_block.text, opinion=opinion))
                row_number += 1
    return opinions


def build_bid_results(store_dir: Path | str, rules: Rules) -> CardBuild[BidResult]:
    """결과 통보와 평가의견을 읽어 과거 입찰 결과 목록을 만든다 (저장은 하지 않음).

    같은 사업 이름(project_key)의 결과 통보와 평가의견을 하나로 잇는다.
    평가의견만 있고 결과 통보가 없으면 결과를 빈칸으로 두고 "연결 안 됨"을 남긴다.
    결과 통보에서 아무 값도 읽지 못하면 읽지 못한 문서로 돌려준다.
    """
    settings = rules.bid_results
    notice_labels = labels_to_fields(settings.labels.model_dump(include={"notice_date", "subject"}))
    evaluation_labels = labels_to_fields(settings.labels.model_dump(include={"evaluation_result"}))
    evaluations = {
        project_key(document.file.original_name): document
        for document in load_documents_by_type(
            store_dir, set(settings.evaluation_document_types),
        )
    }

    results, unread_names, linked_keys = [], [], set()
    notices = load_documents_by_type(store_dir, set(settings.notice_document_types))
    for notice in notices:
        key = project_key(notice.file.original_name)
        values = labeled_blocks(notice.blocks, notice_labels)
        outcome = find_outcome(notice, rules)
        if not values and outcome.value is None:
            unread_names.append(notice.file.original_name)
            continue
        result = BidResult(
            result_id=make_stable_id("result", key),
            project_key=key,
            notice_date=make_sourced_field(notice, values, "notice_date", parse_single_date),
            subject=make_sourced_field(notice, values, "subject", keep_text),
            outcome=outcome,
            sources=[make_card_source(notice)],
        )
        evaluation = evaluations.get(key)
        if evaluation:
            linked_keys.add(key)
            result = add_evaluation(result, evaluation, evaluation_labels, rules)
        results.append(result)

    for key, evaluation in evaluations.items():
        if key in linked_keys:
            continue
        result = BidResult(result_id=make_stable_id("result", key), project_key=key, sources=[], problems=[UNLINKED_EVALUATION])
        results.append(add_evaluation(result, evaluation, evaluation_labels, rules))
    return CardBuild(results, unread_names)


def add_evaluation(
    result: BidResult, evaluation: Document, evaluation_labels: dict[str, str], rules: Rules
) -> BidResult:
    """결과에 평가의견(평가 결과 원문, 항목별 의견)과 그 출처를 더한다."""
    values = labeled_blocks(evaluation.blocks, evaluation_labels)
    return result.model_copy(update={
        "evaluation_result": make_sourced_field(evaluation, values, "evaluation_result", keep_text),
        "opinions": read_item_opinions(evaluation, rules),
        "sources": result.sources + [make_card_source(evaluation)],
    })


def count_repeated_opinion_items(results: list[BidResult]) -> list[tuple[str, int]]:
    """여러 입찰에서 두 번 이상 지적된 평가 항목과 횟수. 많은 순서, 같으면 처음 나온 순서.

    항목 이름은 띄어쓰기를 무시하고 비교하며, 처음 나온 표기로 돌려준다. 의견 내용은 비교하지 않는다(원문은 결과에서 본다).
    """
    counts: dict[str, int] = {}
    display_names: dict[str, str] = {}
    for result in results:
        # 한 입찰 안에서 같은 항목이 두 번 나와도 한 번으로 센다
        items_in_result = {compact(opinion.item): opinion.item for opinion in result.opinions}
        for item_key, item_name in items_in_result.items():
            display_names.setdefault(item_key, item_name)
            counts[item_key] = counts.get(item_key, 0) + 1
    repeated = [(display_names[item_key], count) for item_key, count in counts.items() if count >= 2]
    return sorted(repeated, key=lambda pair: -pair[1])
