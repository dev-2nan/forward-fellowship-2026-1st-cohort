"""설정과 검색 키워드 기록을 data/ 폴더의 JSON 파일로 보관한다.

API 키는 사용자가 고른 폴더(기본: data/)의 api_keys.json 에 따로 저장한다.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
CONFIG_FILE = DATA_DIR / "config.json"
KEYWORDS_FILE = DATA_DIR / "keywords.json"
USAGE_FILE = DATA_DIR / "api_usage.json"     # 날짜별 공공데이터포털 API 호출 수
DEFAULT_API_DAILY_LIMIT = 1000                # 개발계정 하루 한도 (운영계정은 설정에서 바꾼다)
USAGE_KEEP_DAYS = 7
KEY_FILE_NAME = "api_keys.json"
MAX_KEYWORDS = 100

# 받은 첨부파일은 기본으로 앱 폴더 안에 모은다(다음 단계 기능에서 바로 읽어 쓰기 위해).
DEFAULT_DOWNLOAD_DIR = str(Path(__file__).resolve().parent / "나라장터_공고")

_lock = threading.Lock()
_usage_lock = threading.Lock()


def _read(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def _write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


# --- 설정 -----------------------------------------------------------------
def key_file(cfg: dict) -> Path:
    return Path(cfg.get("key_dir") or DATA_DIR).expanduser() / KEY_FILE_NAME


def load_config() -> dict:
    cfg = _read(CONFIG_FILE, {})
    cfg.setdefault("download_dir", DEFAULT_DOWNLOAD_DIR)
    cfg.setdefault("key_dir", str(DATA_DIR))
    cfg.setdefault("hidden_sources", [])    # 플랫폼 목록에서 숨긴 출처 id
    cfg.setdefault("key_expiry", {})        # 출처 id -> API 키 만료일 "YYYY-MM-DD" (비밀 아님)
    legacy = cfg.pop("api_keys", None)      # 예전 버전은 config.json 에 키를 넣었다
    cfg["api_keys"] = _read(key_file(cfg), {}) or legacy or {}
    return cfg


def save_config(cfg: dict, old_key_dir: str | None = None) -> None:
    """키는 key_dir/api_keys.json 에, 나머지는 config.json 에 저장한다.
    키 저장 폴더를 바꾸면 예전 위치의 키 파일은 지운다."""
    cfg = dict(cfg)
    keys = cfg.pop("api_keys", {})
    with _lock:
        new_file = key_file(cfg)
        _write(new_file, keys)
        if old_key_dir:
            old_file = Path(old_key_dir).expanduser() / KEY_FILE_NAME
            if old_file.resolve() != new_file.resolve() and old_file.exists():
                old_file.unlink()
        _write(CONFIG_FILE, cfg)


def update_config(**values) -> None:
    """config.json 에 주어진 값만 바꿔 쓴다 (다른 설정과 API 키 파일은 건드리지 않음)."""
    with _lock:
        cfg = _read(CONFIG_FILE, {})
        cfg.update(values)
        _write(CONFIG_FILE, cfg)


# 처음 쓰는 사람의 기본 검색 조건 (2차 인터뷰: 실무자가 쓰는 키워드, AI=조류인플루엔자 오탐 제외)
BUILTIN_DEFAULT_SEARCH = {
    # 2차 인터뷰 키워드 + 전체 점검(2026-11-30)에서 놓친 공고를 잡는 키워드(연수·역량·디지털 교육)
    "include": ["AI 교육", "AI 컨설팅", "AX", "인공지능", "AI 연수", "AI 역량", "디지털 교육", "디지털 역량"],
    "exclude": ["조류", "가축", "방역", "인플루엔자"],
    "max_count": 20,
    "lookback_days": 60,
    "kinds": ["용역", "기타"],
}


def load_default_search() -> dict:
    saved = _read(CONFIG_FILE, {}).get("default_search") or {}
    return {**BUILTIN_DEFAULT_SEARCH, **{k: v for k, v in saved.items() if k in BUILTIN_DEFAULT_SEARCH}}


def save_default_search(values: dict) -> dict:
    clean = {k: values[k] for k in BUILTIN_DEFAULT_SEARCH if k in values}
    update_config(default_search=clean)
    return load_default_search()


# --- 최근 검색 기록 ---------------------------------------------------------
# 한 기록 = {"include": [...], "exclude": [...]}. 예전 형식(문자열 "AI, 역량강화")은 포함만 있는 기록으로 읽는다.
def _entry(item) -> dict:
    from sources.match import split_keywords
    if isinstance(item, dict):
        return {"include": split_keywords(item.get("include") or []),
                "exclude": split_keywords(item.get("exclude") or [])}
    return {"include": split_keywords(str(item or "")), "exclude": []}


def _key(entry: dict) -> tuple:
    return (tuple(k.lower() for k in entry["include"]), tuple(k.lower() for k in entry["exclude"]))


def load_keywords() -> list[dict]:
    out, seen = [], set()
    for item in _read(KEYWORDS_FILE, []):
        e = _entry(item)
        if e["include"] and _key(e) not in seen:
            seen.add(_key(e))
            out.append(e)
    return out


def add_keyword(entry) -> list[dict]:
    e = _entry(entry)
    with _lock:
        kws = [k for k in load_keywords() if _key(k) != _key(e)]
        if e["include"]:
            kws.insert(0, e)       # 가장 최근 것을 맨 위로
        kws = kws[:MAX_KEYWORDS]
        _write(KEYWORDS_FILE, kws)
    return kws


def delete_keyword(entry) -> list[dict]:
    """entry 가 None 이면 전체 삭제."""
    with _lock:
        kws = [] if entry is None else [k for k in load_keywords() if _key(k) != _key(_entry(entry))]
        _write(KEYWORDS_FILE, kws)
    return kws


# --- API 호출 수 (이 PC의 이 앱에서 부른 공공데이터포털 API 횟수) ----------------
def _today_kst() -> str:
    from datetime import datetime, timedelta, timezone
    return datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d")   # 포털 한도는 한국 시간 자정에 초기화


def record_api_call(n: int = 1) -> None:
    with _usage_lock:
        usage = _read(USAGE_FILE, {})
        today = _today_kst()
        usage[today] = int(usage.get(today, 0)) + n
        for day in sorted(usage)[:-USAGE_KEEP_DAYS]:   # 최근 7일만 남긴다
            usage.pop(day, None)
        _write(USAGE_FILE, usage)


def api_usage() -> dict:
    cfg = _read(CONFIG_FILE, {})
    try:
        limit = int(cfg.get("api_daily_limit") or DEFAULT_API_DAILY_LIMIT)
    except (TypeError, ValueError):
        limit = DEFAULT_API_DAILY_LIMIT
    return {"today": int(_read(USAGE_FILE, {}).get(_today_kst(), 0)), "limit": limit, "date": _today_kst()}
