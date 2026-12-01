"""보고서 글자: 기록 하나의 보고서를 줄 목록으로 (명령줄 run report로 터미널에서 확인할 때).

화면은 이 글자가 아니라 report.json(API의 보고서)으로 그리고, 보기 좋게 정돈된 PDF도 프론트가 그 화면을 인쇄해 만든다.
백엔드는 파일로 내보내지 않는다.
"""
from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

from ..card_builder import load_all_cards
from ..schemas import (
    CardSource,
    Evidence,
    ReasonItem,
    Timing,
)
from .records import (
    latest_review,
    load_record,
    load_report,
)
from .verdict import (
    BUCKETS,
    NOTICE,
    OTHER,
    PRICE,
    QUALITATIVE,
    QUANTITATIVE,
    CompanyCards,
)

TITLE, HEADING, TEXT, ITEM = "제목", "소제목", "글", "항목"


class ReportDocument(NamedTuple):
    """내보낼 문서: (종류, 글자) 줄들. 종류는 제목 / 소제목 / 글 / 항목."""
    title: str
    lines: list[tuple[str, str]]


def report_document(workspace_dir: Path | str, record_id: str) -> ReportDocument:
    """기록 하나의 보고서 줄들. 자동 판정이 아직 없으면 ValueError."""
    record = load_record(workspace_dir, record_id)
    report = load_report(workspace_dir, record_id)
    if report is None:
        raise ValueError(f"자동 판정이 아직 없음: {record_id} (run start로 분석)")
    review = latest_review(workspace_dir, record_id)
    company = CompanyCards(load_all_cards(workspace_dir))

    def label(card_id: str) -> str:
        """카드 한 줄 (환경세팅을 다시 해서 없어진 카드는 ID만)."""
        return f"{company.label(card_id)} [{card_id}]" if card_id in company.by_id else f"[{card_id}] (지금 환경세팅에 없음)"

    title = f"{record.name} 진입 판단 보고서"
    lines: list[tuple[str, str]] = [(TITLE, title)]
    lines += [(TEXT, f"기록 {record.record_id} · 넣은 사람 {record.added_by or '-'} · 분석 {report.created_at}"),
              (TEXT, f"공고 기준일 {report.notice_date or '-'} · 환경세팅 {report.environment_built_at or '-'}")]
    lines += [(TEXT, note) for note in report.environment_notes]
    if report.timing:
        lines.append((TEXT, f"걸린 시간: {timing_text(report.timing)}"))

    lines.append((HEADING, "판정"))
    lines.append((TEXT, f"자동 판정: {report.verdict}"))
    domains = f" ({', '.join(report.topic.domains)})" if report.topic.domains else ""
    lines.append((TEXT, f"사업 영역: {report.topic.fit}{domains} — {report.topic.reason}"))
    if report.judgment_memo:
        lines.append((TEXT, f"LLM 판정에 붙인 팀 판단 기준 메모: {report.judgment_memo}"))
    lines.append((TEXT, "판정 이유"))
    lines += reason_lines(report.verdict_reasons)
    if review:
        lines.append((TEXT, f"최종 판정: {review.final_verdict} ({review.reviewer}, {review.saved_at})"))
        if review.reason:
            lines.append((ITEM, f"자동 판정과 다른 이유: {review.reason}"))
    else:
        lines.append((TEXT, "최종 판정: 사람 판단 대기"))
    if report.conditions and report.conditions != report.verdict_reasons:
        lines.append((TEXT, "조건부 권장의 할 일"))
        lines += reason_lines(report.conditions)

    lines.append((HEADING, "자격 요구"))
    for result in report.requirements:
        if result.kind == OTHER or result.status == "제출 준비":
            continue
        lines.append((ITEM, f"{result.number} [{result.status}] {result.text}"))
        if result.reason:
            lines.append((TEXT, f"    이유: {result.reason} ({result.decided_by})"))
        lines += [(TEXT, f"    근거: {label(card_id)}") for card_id in result.card_ids]

    ratings = review.ratings if review else {}
    preparations = [result for result in report.requirements if result.status == "제출 준비"]
    if preparations:
        lines.append((HEADING, f"제출 때 할 일 ({len(preparations)}개)"))
        lines += [(ITEM, f"{result.number} {result.text[:100]}") for result in preparations]

    for type_name in (PRICE, QUANTITATIVE, QUALITATIVE, OTHER):
        items = [item for item in report.evaluations if item.type == type_name]
        heading = f"평가 항목 — {type_name} ({len(items)}개)"
        if type_name == QUANTITATIVE and report.quantitative_expected is not None:
            heading += f" · 예상 {report.quantitative_expected:g} / {report.quantitative_max:g}점 (LLM 추정)"
        lines.append((HEADING, heading))
        for item in items:
            points = ""
            if item.expected_points is not None:
                points = f" · 예상 {item.expected_points:g} / {item.max_points:g}점"
            lines.append((ITEM, f"{item.number} {item.text}{points}"))
            if type_name == OTHER:
                original = f" (원래 종류: {item.original_type})" if item.original_type else ""
                lines.append((TEXT, f"    기타로 둔 이유: {item.other_reason}{original}"))
            if item.links:
                lines.append((TEXT, f"    이을 근거 묶음: {', '.join(item.links)}"))
            lines += [(TEXT, f"    근거: {label(card_id)}") for card_id in item.card_ids]
            lines += [(TEXT, f"    강점: {text}") for text in item.strengths]
            lines += [(TEXT, f"    부족한 점: {text}") for text in item.gaps]
            lines += [(TEXT, f"    확인할 질문: {text}") for text in item.questions]
            lines += [(TEXT, f"    지난 평가의견: {text}") for text in item.past_opinions]
            if item.repeated_in:
                lines.append((TEXT, f"    공고의 다른 곳에도 나옴: {len(item.repeated_in)}곳 (같은 항목이라 하나로 봄)"))
            if item.number in ratings:
                rating = ratings[item.number]
                lines.append((TEXT, f"    사람 판단: {rating.rating or '-'} {rating.memo}".rstrip()))

    notices = [item for item in report.evaluations if item.type == NOTICE]
    if notices:
        lines.append((HEADING, f"평가 안내 (점수 항목 아님, {len(notices)}개)"))
        lines += [(ITEM, f"{item.number} {item.text[:100]}") for item in notices]

    lines.append((HEADING, f"유사 실적 ({len(report.similar_performance)}건)"))
    lines += [(ITEM, f"{use.origin} | {use.label} [{use.card_id}] — {', '.join(use.reasons)}")
              for use in report.similar_performance]

    for bucket in BUCKETS:
        uses = report.useful.get(bucket, [])
        lines.append((HEADING, f"활용 정보 — {bucket} ({len(uses)}개)"))
        lines += [(ITEM, f"{use.origin} | {use.label} [{use.card_id}] — {', '.join(use.reasons)}") for use in uses]
    lines.append((HEADING, f"결과 피드백 전체 (참고, {len(report.feedback_all)}건)"))
    lines += [(ITEM, use.label) for use in report.feedback_all]

    if review and review.memo:
        lines.append((HEADING, "메모"))
        lines.append((TEXT, review.memo))
    notes = ([f"LLM 미실행: {item}" for item in report.llm.pending] + report.problems
             + [f"LLM 사용: {item}" for item in report.llm.calls])
    if notes:
        lines.append((HEADING, "확인할 것"))
        lines += [(ITEM, note) for note in notes]
    return ReportDocument(title, lines)


def duration_text(seconds: int) -> str:
    """걸린 시간 글자. 예: "5분 17초", "6초"."""
    minutes, rest = divmod(seconds, 60)
    return f"{minutes}분 {rest}초" if minutes else f"{rest}초"


def timing_text(timing: Timing) -> str:
    """전체와 단계별 걸린 시간. 저장된 결과를 쓴 단계는 표시한다."""
    stages = " · ".join(f"{stage.stage_name} {duration_text(stage.seconds)}{'[저장된 결과]' if stage.reused else ''}"
                        for stage in timing.stages)
    return f"{duration_text(timing.seconds)} ({stages})" if stages else duration_text(timing.seconds)


def source_text(source: Evidence | CardSource) -> str:
    """출처 한 줄. 예: "[실적증명서] 03_회사자료/실적증명/A.pdf 1쪽 3줄 \"용역명: …\""."""
    kind = f"[{source.document_type}] " if source.document_type else ""
    quote = getattr(source, "quote", "")
    quote = f' "{quote[:80]}"' if quote else ""
    return f"{kind}{source.original_name} {source.location.text if source.location else ''}".rstrip() + quote


def reason_lines(items: list[ReasonItem]) -> list[tuple[str, str]]:
    """판정 이유 항목마다: 규칙·대상·설명, 공고 쪽 출처, 회사 쪽 출처."""
    lines = []
    for item in items:
        decided = f" ({item.decided_by})" if item.decided_by else ""
        lines.append((ITEM, f"[{item.rule}] {item.subject}: {item.explanation}{decided}".rstrip(": ")))
        lines += [(TEXT, f"    공고 근거: {source_text(source)}") for source in item.notice_sources]
        lines += [(TEXT, f"    회사 근거: {source_text(source)}") for source in item.company_sources]
    return lines
