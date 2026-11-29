"""공고 묶음: 공고 하나를 이루는 문서들 (공고문, 제안요청서, 과업지시서 등 1~3개).

- 공고 폴더 바로 아래의 하위 폴더 하나가 공고 하나다 (예: 06_성능테스트/1, 06_성능테스트/2).
  하위 폴더 없이 파일이 바로 있으면 그 폴더 전체가 공고 하나다 (예: 01_예시공고).
- 판단과 요구 정리는 묶음마다 따로 한다. 다른 묶음의 문서를 섞지 않는다.
- 같은 묶음 안에서 이름이 같고 형식만 다른 파일(예: 공고서.hwpx, 공고서.pdf)은 같은 공고로 보고 하나만 읽는다.
  어느 형식을 읽을지는 config의 notice_groups.format_priority 순서다. 읽지 않은 파일은 skipped에 이유와 함께 남긴다.
"""
from __future__ import annotations

from pathlib import Path, PurePosixPath
from typing import NamedTuple

from .blocks import compact
from .ingest import load_documents_by_type
from .records import Document
from .rules import Rules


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
    priority = {name: number for number, name in enumerate(rules.notice_groups.format_priority)}
    groups = []
    for name, documents in by_group.items():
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
        groups.append(NoticeGroup(name, sorted(keep, key=lambda document: order[id(document)]), skipped))
    return groups
