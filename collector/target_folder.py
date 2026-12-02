"""공고 파일을 어디에 받을지 정한다.

기본(자동): 분석 백엔드(bidkit)의 '자료 폴더'(내 컴퓨터 설정) 아래 '검토할 공고' 역할 폴더(팀 설정, 예: 06_성능테스트).
  수집기는 공고마다 '공고명_마감일' 폴더를 만들므로, 그대로 분석 백엔드가 읽는 '공고 하나 = 하위 폴더 하나' 모양이 된다.
  설정은 받을 때마다 분석 백엔드에 물어본다(짧게 기억). 팀 설정 · 내 컴퓨터 설정을 바꾸면 수집기를 다시 켜지 않아도 따라간다.
직접 지정: 설정 › 공고 수집에서 고른 폴더(config 의 download_dir).
자동인데 분석 백엔드가 꺼져 있거나 자료 폴더를 아직 정하지 않았으면 수집기 폴더의 '나라장터_공고'에 받고 그 이유를 돌려준다.
"""
from __future__ import annotations

import json
import os
import time
import urllib.request
from pathlib import Path

import storage

BACK_URL = os.environ.get("BIDKIT_URL", "http://127.0.0.1:8765").rstrip("/")
CACHE_SECONDS = 5
_cache: dict = {"at": 0.0, "value": None}

AUTO = "auto"
CUSTOM = "custom"


def _get(path: str) -> dict:
    with urllib.request.urlopen(BACK_URL + path, timeout=3) as r:
        return json.loads(r.read().decode("utf-8"))


def _field_current(local: dict, key: str) -> str:
    for f in local.get("fields") or []:
        if f.get("key") == key:
            return str(f.get("current") or "")
    return str((local.get("saved") or {}).get(key) or "")


def target_notices_folder() -> tuple[Path | None, str | None]:
    """(자료 폴더/검토할 공고 폴더, 못 구한 이유). 분석 백엔드에 물어보고 CACHE_SECONDS 동안 기억한다."""
    now = time.time()
    if _cache["value"] is not None and now - _cache["at"] < CACHE_SECONDS:
        return _cache["value"]
    try:
        source = _field_current(_get("/settings/local"), "source_dir").strip()
        team = _get("/settings")
        role = str(((team.get("current") or {}).get("input_folders") or {}).get("target_notices") or "").strip()
        if not source:
            value = (None, "자료 폴더를 아직 정하지 않았습니다. 설정 › 내 컴퓨터 설정에서 자료 폴더를 정하면 검토할 공고 폴더로 받습니다.")
        elif not role:
            value = (None, "팀 설정에 검토할 공고 폴더가 없습니다.")
        else:
            value = (Path(source).expanduser() / role, None)
    except Exception:  # noqa: BLE001 - 분석 백엔드가 꺼져 있거나 응답이 이상함
        value = (None, "분석 백엔드에 연결하지 못해 검토할 공고 폴더를 알 수 없습니다(꺼져 있으면 켜 주세요).")
    _cache.update(at=now, value=value)
    return value


def download_mode(cfg: dict) -> str:
    mode = cfg.get("download_mode")
    if mode in (AUTO, CUSTOM):
        return mode
    # 예전 설정: 기본 폴더가 아닌 곳을 골라 두었으면 직접 지정으로 본다
    saved = cfg.get("download_dir") or ""
    return CUSTOM if saved and Path(saved).expanduser() != Path(storage.DEFAULT_DOWNLOAD_DIR) else AUTO


def resolve(cfg: dict | None = None) -> dict:
    """지금 받을 곳. {path, mode, auto_path, auto_problem, fallback}"""
    cfg = cfg or storage.load_config()
    mode = download_mode(cfg)
    auto_path, problem = target_notices_folder()
    if mode == CUSTOM:
        path, fallback = Path(cfg["download_dir"]).expanduser(), False
    elif auto_path is not None:
        path, fallback = auto_path, False
    else:
        path, fallback = Path(storage.DEFAULT_DOWNLOAD_DIR), True
    return {"path": path, "mode": mode, "auto_path": str(auto_path) if auto_path else None,
            "auto_problem": problem, "fallback": fallback}


def search_roots(cfg: dict | None = None) -> list[Path]:
    """받아 둔 공고를 찾을 폴더들. 지금 받는 곳을 먼저 보고, 예전에 받던 곳(직접 지정 폴더 · 나라장터_공고)도 본다."""
    cfg = cfg or storage.load_config()
    roots = [resolve(cfg)["path"], Path(cfg.get("download_dir") or storage.DEFAULT_DOWNLOAD_DIR).expanduser(),
             Path(storage.DEFAULT_DOWNLOAD_DIR)]
    out: list[Path] = []
    for r in roots:
        if r not in out:
            out.append(r)
    return out
