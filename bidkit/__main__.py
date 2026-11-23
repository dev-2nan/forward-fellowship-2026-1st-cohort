"""명령줄 진입점.

사용법: python -m bidkit ingest --source <자료 폴더> --store <결과 폴더> [--config <규칙 설정 파일>]
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import click

from .ingest import ingest
from .rules import DEFAULT_CONFIG_PATH, load_rules


@click.group()
def cli() -> None:
    """bidkit: 정부사업 제안 업무 지원."""


@cli.command("ingest")
@click.option("--source", required=True, type=click.Path(exists=True, file_okay=False, path_type=Path),
              help="자료 폴더 (읽기만 함)")
@click.option("--store", default="store", show_default=True, type=click.Path(file_okay=False, path_type=Path),
              help="결과 폴더")
@click.option("--config", default=DEFAULT_CONFIG_PATH, show_default=True,
              type=click.Path(exists=True, dir_okay=False, path_type=Path), help="규칙 설정 파일")
def ingest_command(source: Path, store: Path, config: Path) -> None:
    """자료 폴더를 수집·추출해 store에 저장하고, 파일별 결과와 합계를 출력한다."""
    entries = ingest(source, store, load_rules(config))
    for entry in entries:
        personal_info = f"  개인정보 {entry.personal_info_count}곳" if entry.personal_info_count else ""
        line = (
            f"[{entry.status}] {entry.file.file_format:5} {entry.file.document_type:8} "
            f"{entry.file.original_name}  {entry.reason}{personal_info}"
        )
        click.echo(line.rstrip())

    count_by_status = Counter(str(entry.status) for entry in entries)
    summary = ", ".join(f"{status} {count}" for status, count in count_by_status.items())
    click.echo(f"\n총 {len(entries)}개: {summary}")


def main() -> None:
    """콘솔 출력을 UTF-8로 맞춘 뒤 명령을 실행한다 (Windows에서 한글 파일명이 깨지지 않게)."""
    sys.stdout.reconfigure(encoding="utf-8")
    cli()


if __name__ == "__main__":
    main()
