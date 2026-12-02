"""분석 기록과 사람의 검토.

분석 기록: 공고 묶음을 분석한 한 번 = 작업 폴더의 history/<기록 ID>/ 폴더 하나. 팀 전체가 같이 본다.
기록 폴더 안 (같은 파일을 두 사람이 고치지 않게: 공유 드라이브 동기화 충돌이 없도록)
- record.json: 묶음 이름, 파일 목록, 넣은 사람·때 (넣을 때 한 번 씀)
- upload/: 넣은 공고 파일 사본 (자료 폴더에는 쓰지 않음)
- store/: 공고 파일을 처리한 결과 (기초 정리와 같은 처리)
- progress.jsonl: 진행 알림 (실행하는 사람만 덧붙임)
- report.json: 자동 판정 (실행이 끝날 때 한 번 씀. 다시 분석하면 새 기록을 만든다)
- reviews/<시각>_<이름>.json: 사람의 최종 판정·정성평가 판단·메모 (저장할 때마다 새 파일, 화면에는 가장 최근 것)
상태는 파일로 정한다 (상태 파일을 따로 고치지 않음): 대기 → 실행 중 → 사람 판단 대기 → 검토 완료 (또는 오류, 취소됨).
지우기는 기록 폴더를 통째로 지운다 (delete_record).
"""
from __future__ import annotations

import datetime
import re
import shutil
from pathlib import Path

from pydantic import ValidationError

from ..llm_client import content_hash
from ..reading.read_files import file_hash
from ..schemas import (
    FINISHED,
    PROGRESS_FILE,
    HistoryRecord,
    JudgmentReport,
    ProgressEvent,
    QualitativeRating,
    RecordSummary,
    Review,
    State,
    Verdict,
    read_lines,
    read_model,
    timestamp,
    unique_path,
    write_model,
)

HISTORY_DIR = "history"
RECORD_FILE = "record.json"
REPORT_FILE = "report.json"
UPLOAD_DIR = "upload"
INPUT_STORE_DIR = "store"
REVIEWS_DIR = "reviews"

WAITING = "대기"
RUNNING = "실행 중"
FAILED = "오류"
CANCELLED = "취소됨"
NEEDS_REVIEW = "사람 판단 대기"
REVIEWED = "검토 완료"
OLD_FORMAT = "읽을 수 없음 (예전 형식의 보고서, 다시 분석 필요)"
REASON_REQUIRED = "자동 판정과 다른 최종 판정은 이유가 필요함"
RECORD_ID_PATTERN = re.compile(r"[0-9A-Za-z_\-]+")   # 기록 ID: 폴더 밖을 가리키지 못하게 (fullmatch로 봄)


class RecordBusy(Exception):
    """분석 중인 기록이라 지울 수 없음."""


def record_dir(workspace_dir: Path | str, record_id: str) -> Path:
    """기록 하나의 폴더."""
    return Path(workspace_dir) / HISTORY_DIR / record_id


def safe_name(text: str) -> str:
    """파일 이름에 쓸 수 있는 글자로."""
    return re.sub(r'[\\/:*?"<>|\s]+', "_", text).strip("_") or "이름없음"


def add_record(workspace_dir: Path | str, name: str, files: list[Path], user: str = "",
               source_record: str = "") -> HistoryRecord:
    """공고 파일들을 묶음 하나로 넣어 새 기록을 만든다 (분석은 run_record로)."""
    if not files:
        raise ValueError("묶음에 파일이 없음")
    now = datetime.datetime.now()
    record_id = f"{now:%Y%m%d-%H%M%S}_{content_hash(name, user, *sorted(file_hash(file) for file in files))[:6]}"
    while record_dir(workspace_dir, record_id).exists():   # 같은 사람이 같은 초에 같은 묶음을 넣은 경우
        record_id += "_"
    upload = record_dir(workspace_dir, record_id) / UPLOAD_DIR
    upload.mkdir(parents=True)
    names = []
    for file in files:
        target = unique_path(upload / file.name)   # 다른 폴더의 같은 이름 파일
        shutil.copyfile(file, target)
        names.append(target.name)
    record = HistoryRecord(record_id=record_id, name=name, files=names, added_by=user,
                           added_at=now.isoformat(timespec="seconds"), source_record=source_record)
    write_model(record_dir(workspace_dir, record_id) / RECORD_FILE, record)
    return record


def copy_record(workspace_dir: Path | str, record_id: str, user: str = "") -> HistoryRecord:
    """같은 공고 파일로 새 기록을 만든다 (다시 분석: 이전 기록은 그대로 둔다)."""
    record = load_record(workspace_dir, record_id)
    upload = record_dir(workspace_dir, record_id) / UPLOAD_DIR
    return add_record(workspace_dir, record.name, [upload / name for name in record.files], user, record_id)


def delete_record(workspace_dir: Path | str, record_id: str, force: bool = False) -> HistoryRecord:
    """기록 폴더를 통째로 지운다: 넣은 공고 사본, 처리 결과, 보고서, 사람의 검토까지 (되돌릴 수 없음).
    다른 기록은 건드리지 않는다 (이 기록을 다시 분석한 기록의 source_record는 그대로 남음).
    없으면 FileNotFoundError. 진행 알림상 실행 중이면 RecordBusy: force는 실행이 멈춰 '실행 중'으로 남은 기록을 지울 때."""
    if not RECORD_ID_PATTERN.fullmatch(record_id):
        raise FileNotFoundError(f"기록 없음: {record_id}")
    record = load_record(workspace_dir, record_id)
    status, progress = record_status(workspace_dir, record_id)
    if status == RUNNING and not force:
        raise RecordBusy(f"분석 중인 기록: {record_id} ({progress}). 실행이 멈춘 기록이면 force로 지움")
    shutil.rmtree(record_dir(workspace_dir, record_id))
    return record


def load_record(workspace_dir: Path | str, record_id: str) -> HistoryRecord:
    """기록 하나 (없으면 FileNotFoundError)."""
    record = read_model(record_dir(workspace_dir, record_id) / RECORD_FILE, HistoryRecord)
    if record is None:
        raise FileNotFoundError(f"기록 없음: {record_id}")
    return record


def load_report(workspace_dir: Path | str, record_id: str) -> JudgmentReport | None:
    """자동 판정 보고서 (아직 없으면 None)."""
    return read_model(record_dir(workspace_dir, record_id) / REPORT_FILE, JudgmentReport)


def load_reviews(workspace_dir: Path | str, record_id: str) -> list[Review]:
    """사람의 검토들 (저장한 순서)."""
    folder = record_dir(workspace_dir, record_id) / REVIEWS_DIR
    reviews = [read_model(path, Review) for path in folder.glob("*.json")] \
        if folder.exists() else []
    return sorted(reviews, key=lambda review: review.saved_at)


def latest_review(workspace_dir: Path | str, record_id: str) -> Review | None:
    """가장 최근 검토 (없으면 None)."""
    reviews = load_reviews(workspace_dir, record_id)
    return reviews[-1] if reviews else None


def save_review(
    workspace_dir: Path | str, record_id: str, reviewer: str, final_verdict: Verdict, reason: str = "",
    ratings: dict[str, QualitativeRating] | None = None, memo: str = "",
) -> Review:
    """사람의 검토를 새 파일로 저장한다. 자동 판정이 아직 없거나, 자동과 다른데 이유가 없거나,
    정성평가 항목이 아닌 번호에 판단을 적으면 ValueError."""
    report = load_report(workspace_dir, record_id)
    if report is None:
        raise ValueError("자동 판정이 아직 없음 (먼저 분석을 실행)")
    if final_verdict is not report.verdict and not reason.strip():
        raise ValueError(REASON_REQUIRED)
    qualitative = {item.number for item in report.evaluations if item.type == "정성"}
    unknown = sorted(set(ratings or {}) - qualitative)
    if unknown:
        raise ValueError(f"정성평가 항목이 아님: {', '.join(unknown)}")
    now = datetime.datetime.now()
    review = Review(reviewer=reviewer, saved_at=timestamp("microseconds"), automatic_verdict=report.verdict,
                    final_verdict=final_verdict, reason=reason.strip(), ratings=ratings or {}, memo=memo)
    folder = record_dir(workspace_dir, record_id) / REVIEWS_DIR
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{now:%Y%m%d-%H%M%S-%f}_{safe_name(reviewer)}.json"   # 같은 초에 두 사람이 저장해도 순서가 남게
    write_model(unique_path(path), review)
    return review


def record_status(workspace_dir: Path | str, record_id: str) -> tuple[str, str]:
    """(상태, 실행 중이면 마지막 진행 알림 글자)."""
    directory = record_dir(workspace_dir, record_id)
    if (directory / REVIEWS_DIR).exists() and any((directory / REVIEWS_DIR).glob("*.json")):
        return REVIEWED, ""
    if (directory / REPORT_FILE).exists():
        return NEEDS_REVIEW, ""
    events = read_lines(directory / PROGRESS_FILE, ProgressEvent)
    if not events:
        return WAITING, ""
    last = events[-1]
    if last.stage == FINISHED and last.state == State.FAILED:
        return FAILED, last.message
    if last.stage == FINISHED and last.state == State.CANCELLED:
        return CANCELLED, last.message
    return RUNNING, f"{last.stage_number}/{last.stage_count} {last.stage_name}: {last.message}"


def list_records(workspace_dir: Path | str) -> list[RecordSummary]:
    """기록 목록 (넣은 순서). 상태, 자동 판정, 최종 판정을 함께."""
    folder = Path(workspace_dir) / HISTORY_DIR
    records = [read_model(path, HistoryRecord)
               for path in folder.glob(f"*/{RECORD_FILE}")] if folder.exists() else []
    summaries = []
    for record in sorted(records, key=lambda record: record.record_id):
        status, progress = record_status(workspace_dir, record.record_id)
        try:
            report = load_report(workspace_dir, record.record_id)
        except ValidationError:   # 보고서 모양이 바뀌기 전에 만든 기록
            report, status = None, OLD_FORMAT
        review = latest_review(workspace_dir, record.record_id)
        summaries.append(RecordSummary(
            record=record, status=status, progress=progress,
            automatic_verdict=report.verdict if report else None,
            seconds=report.timing.seconds if report and report.timing else None,
            final_verdict=review.final_verdict if review else None,
            reviewed_by=review.reviewer if review else "",
        ))
    return summaries
