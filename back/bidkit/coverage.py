"""읽힘 보고서: 지난 제안서의 절마다 어느 카드 묶음이 그 절의 블록을 근거로 썼는지, 아무도 읽지 않은 절은 무엇인지.

- 절은 공고 구조 파서(outline)의 항목 나무에서 위 두 단계까지다 (예: "Ⅲ. 수행 실적 > □ 최근 3년 유사사업 실적").
- 카드 근거의 위치를 블록 위치와 맞춰 센다. 표지 줄과 잡음 줄(목차, 쪽 번호)은 세지 않는다.
- 절 제목 말로 나와야 할 카드 묶음을 config(coverage.expected)에 적어 두면, 그 절을 아무 기대 묶음도 읽지 않았을 때
  "읽지 못함"으로 표시한다 (예: "학생 유형별 교육 운영 실적" 절인데 실적 카드가 없음).
- 카드로 정리되지 않은 절(회사 역량 서술 등)은 나중에 LLM 단계(제안서 → 카드에 없는 역량)가 읽을 후보다.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import NamedTuple

from .blocks import compact
from .card_builder.common import CardBuild
from .cards import Evidence, SourcedValue
from .ingest import load_documents_by_type
from .outline import COVER, read_outline
from .records import Location
from .rules import Rules


class SectionCoverage(NamedTuple):
    """절 하나의 읽힘."""
    section: str                   # 절 이름 (위 두 단계 경로)
    blocks: int                    # 글자 있는 블록 수
    used_by: Counter               # 카드 묶음 → 그 묶음이 근거로 쓴 블록 수
    expected: list[str]            # 절 제목 말로 기대한 카드 묶음 (config coverage.expected)
    block_indexes: list[int] = []  # 절의 글자 있는 블록 순번들 (문서 순서). LLM에 보낼 글자를 고를 때 쓴다

    @property
    def missing(self) -> list[str]:
        """기대한 카드 묶음 가운데 하나도 이 절을 읽지 않았으면 그 묶음들, 하나라도 읽었으면 [].

        (예: "회사연혁(수상실적 포함)"은 인증·수상과 실적을 기대하지만 인증·수상이 읽었으면 읽은 절이다.)
        """
        if any(self.used_by[collection] for collection in self.expected):
            return []
        return list(self.expected)


class DocumentCoverage(NamedTuple):
    """문서 하나의 읽힘."""
    original_name: str
    blocks: int                    # 절에 든 글자 있는 블록 수 (표지·잡음 줄 빼고)
    used_blocks: int               # 그 가운데 어느 카드든 근거로 쓴 블록 수
    sections: list[SectionCoverage]


def location_key(location: Location) -> tuple:
    """블록 위치를 비교용 값으로."""
    return tuple(location.model_dump().values())


def evidence_of(card) -> list[Evidence]:
    """카드 안의 모든 근거 (항목 값, 차이, 의견, 회차)."""
    found = []
    for field in type(card).model_fields:
        value = getattr(card, field)
        if isinstance(value, SourcedValue):
            found += value.evidence
    for difference in getattr(card, "differences", []):
        found += difference.evidence
    for opinion in getattr(card, "opinions", []):
        found += opinion.opinion.evidence
    for session in getattr(card, "sessions", []):
        found += session.topic.evidence + session.content.evidence + session.hours.evidence
    return found


def used_positions(builds: dict[str, CardBuild]) -> dict[tuple[str, tuple], set[str]]:
    """(파일 ID, 블록 위치) → 그 블록을 근거로 쓴 카드 묶음들.

    값의 근거와 함께 출처의 대표 위치도 센다 (원본 카드에 출처로만 붙은 연혁 행처럼, 값은 원본에서 오는 경우).
    """
    used: dict[tuple[str, tuple], set[str]] = {}
    for collection, build in builds.items():
        for card in build.cards:
            positions = [(evidence.file_id, evidence.location) for evidence in evidence_of(card)]
            positions += [(source.file_id, source.location) for source in card.sources if source.location is not None]
            for file_id, location in positions:
                used.setdefault((file_id, location_key(location)), set()).add(collection)
    return used


def expected_collections(section: str, rules: Rules) -> list[str]:
    """절 이름에 든 말로 기대하는 카드 묶음들."""
    text = compact(section)
    return [collection for collection, words in rules.coverage.expected.items()
            if any(compact(word) in text for word in words)]


def proposal_coverage(
    store_dir: Path | str, rules: Rules, builds: dict[str, CardBuild] | None = None,
) -> list[DocumentCoverage]:
    """지난 제안서마다 절별 읽힘 (builds를 주지 않으면 카드를 새로 만든다)."""
    if builds is None:
        from .card_builder import build_all_cards   # card_builder가 이 모듈을 쓰므로 여기서 불러 순환을 피한다
        builds = build_all_cards(store_dir, rules)
    used = used_positions(builds)
    reports = []
    for document in load_documents_by_type(store_dir, set(rules.requirements.proposal_document_types)):
        file_id = document.file.file_id
        blocks_by_section: dict[str, list[int]] = {}
        for node in read_outline(document, rules).nodes:
            if node.kind == COVER:
                continue
            steps = node.path[:2] if node.path else [node.text]
            section = " > ".join(step if len(step) <= 30 else step[:30] + "…" for step in steps)
            blocks_by_section.setdefault(section, []).extend(node.block_indexes)
        sections, total, used_total = [], 0, 0
        for section, indexes in blocks_by_section.items():
            filled = [index for index in dict.fromkeys(indexes) if document.blocks[index].text]
            counter = Counter()
            for index in filled:
                collections = used.get((file_id, location_key(document.blocks[index].location)), set())
                for collection in collections:
                    counter[collection] += 1
                used_total += bool(collections)
            total += len(filled)
            sections.append(SectionCoverage(section, len(filled), counter, expected_collections(section, rules), filled))
        reports.append(DocumentCoverage(document.file.original_name, total, used_total, sections))
    return reports
