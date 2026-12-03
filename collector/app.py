"""나라장터 공고 수집기 - 웹 서버.

실행:  python app.py   (브라우저가 자동으로 열립니다)
"""
from __future__ import annotations

import html
import os
import re
import subprocess
import sys
import threading
import time
import webbrowser
from datetime import date, datetime
from pathlib import Path

from flask import Flask, Response, abort, jsonify, render_template, request

import storage
import target_folder
from downloader import INFO_FILE, download_notice
from sources import SOURCES
from dataclasses import asdict

import sources.base as sources_base
from sources.base import Notice, SourceError
from sources.match import split_keywords

HOST = "127.0.0.1"
PORT = int(os.environ.get("PORT", "8766"))
MAX_COUNT_LIMIT = 500

app = Flask(__name__)
sources_base.api_call_hook = storage.record_api_call   # 공공데이터포털 API 호출 수를 날짜별로 기록
app.json.ensure_ascii = False
# 새 버전 파일로 바꿔도 예전 화면이 섞이지 않도록 캐시를 끈다.
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0


def _err(msg: str, status: int = 400):
    return jsonify({"ok": False, "error": msg}), status


# --- 다른 웹사이트가 수집기를 조작하지 못하게 -------------------------------------
# 수집기는 127.0.0.1 에서만 열리지만, 같은 PC의 브라우저에 열린 다른 사이트도 이 주소로 요청을 보낼 수 있다.
# 그래서 상태를 바꾸는 요청(POST·PUT·DELETE)은 (1) 허용한 화면에서 온 것만 받고 (2) 본문이 있으면 JSON 만 받는다.
# JSON 요청은 브라우저가 사전 확인(preflight)을 거치는데 수집기는 CORS 를 허용하지 않으므로, 다른 사이트의 요청은 거기서 막힌다.
# 허용: 수집기 자체 화면과 팀 화면(front 개발 서버 5173). 더 필요하면 COLLECTOR_ALLOWED_ORIGINS 에 쉼표로 적는다.
FRONT_DEV_PORT = 5173
ALLOWED_ORIGINS = {
    f"http://{HOST}:{PORT}", f"http://localhost:{PORT}",
    f"http://localhost:{FRONT_DEV_PORT}", f"http://127.0.0.1:{FRONT_DEV_PORT}",
    *(o.strip().rstrip("/") for o in os.environ.get("COLLECTOR_ALLOWED_ORIGINS", "").split(",") if o.strip()),
}


def _request_origin() -> str | None:
    """요청을 보낸 화면의 출처. Origin 헤더가 없으면 Referer 에서 'scheme://host:port' 만 떼어 낸다."""
    origin = request.headers.get("Origin")
    if origin:
        return origin.rstrip("/")
    referer = request.headers.get("Referer")
    if referer:
        m = re.match(r"^[a-zA-Z][\w+.-]*://[^/?#]+", referer)
        return m.group(0) if m else referer
    return None


LOCAL_ORIGIN_RE = re.compile(r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$")


@app.before_request
def _guard_cross_site():
    if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
        return None
    origin = _request_origin()
    # Origin·Referer 가 둘 다 없는 요청(명령줄 도구 등)은 브라우저가 보낸 것이 아니므로 출처 검사는 건너뛴다
    if origin is not None and origin not in ALLOWED_ORIGINS and not LOCAL_ORIGIN_RE.match(origin):
        return _err("허용하지 않은 출처의 요청입니다.", 403)
    if request.content_length and request.mimetype != "application/json":
        return _err("JSON 요청만 받습니다.", 415)
    return None


def _needs_key(source_id: str) -> bool:
    return source_id != "demo"


def _make_source(source_id: str):
    cls = SOURCES.get(source_id)
    if not cls:
        raise SourceError(f"알 수 없는 출처입니다: {source_id}")
    key = storage.load_config()["api_keys"].get(source_id, "")
    return cls(api_key=key)


# --- 화면 -----------------------------------------------------------------
@app.get("/")
def index():
    return render_template("index.html")


def _parse_day(value) -> date | None:
    """'2028-11-28', '2028.11.28', '2028/11/28' 을 날짜로. 아니면 None."""
    text = str(value or "").strip().replace(".", "-").replace("/", "-")
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return None


def _expiry_info(cfg: dict, sid: str) -> dict:
    """API 키 만료일과 오늘부터 남은 일수 (화면 상단 만료 알림용)."""
    expiry = _parse_day(cfg.get("key_expiry", {}).get(sid))
    return {
        "key_expiry": expiry.isoformat() if expiry else None,
        "days_left": (expiry - date.today()).days if expiry else None,
    }


@app.get("/api/state")
def state():
    cfg = storage.load_config()
    return jsonify({
        "ok": True,
        "sources": [
            {"id": sid, "name": cls.name, "needs_key": _needs_key(sid),
             "has_key": bool(cfg["api_keys"].get(sid)), **_expiry_info(cfg, sid),
             "enabled": sid not in cfg["hidden_sources"], "options": list(cls.options)}
            for sid, cls in SOURCES.items()
        ],
        "download_dir": cfg["download_dir"],
        # 받을 곳: mode(auto=검토할 공고 폴더로 자동 · custom=직접 지정), path(지금 실제로 받는 곳),
        # auto_path(자동일 때의 폴더), auto_problem(자동 폴더를 못 구한 이유), fallback(그래서 나라장터_공고에 받는 중)
        "download": {k: str(v) if isinstance(v, Path) else v for k, v in target_folder.resolve(cfg).items()},
        "key_dir": cfg["key_dir"],
        "keywords": storage.load_keywords(),
        "default_search": storage.load_default_search(),
        "api_usage": storage.api_usage(),
    })


# --- 설정 (API 키, 저장 폴더) --------------------------------------------
@app.post("/api/settings")
def save_settings():
    data = request.get_json(silent=True) or {}
    # 모르는 플랫폼이면 아무것도 바꾸기 전에 거절한다(SOURCES[...] 에서 KeyError 로 500 이 나지 않게)
    source_id = data.get("source", "g2b")
    if source_id not in SOURCES:
        return _err(f"알 수 없는 플랫폼입니다: {source_id}")
    cfg = storage.load_config()
    old_key_dir = cfg["key_dir"]
    warning = None

    for field in ("download_dir", "key_dir"):
        value = (data.get(field) or "").strip()
        if value:
            try:
                Path(value).expanduser().mkdir(parents=True, exist_ok=True)
            except OSError as e:
                return _err(f"폴더를 만들 수 없습니다: {value} ({e})")
            cfg[field] = value
            if field == "download_dir" and "download_mode" not in data:
                cfg["download_mode"] = target_folder.CUSTOM   # 폴더를 직접 고르면 직접 지정
    # 받는 방식: auto(검토할 공고 폴더로 자동) · custom(직접 지정한 download_dir)
    if "download_mode" in data:
        mode = data.get("download_mode")
        if mode not in (target_folder.AUTO, target_folder.CUSTOM):
            return _err("받는 방식은 auto 또는 custom 이어야 합니다.")
        cfg["download_mode"] = mode

    # 플랫폼 보이기/숨기기 (모르는 id 는 무시, 전부 숨기는 건 막는다)
    if "hidden_sources" in data:
        hidden = [sid for sid in (data.get("hidden_sources") or []) if sid in SOURCES]
        if len(set(hidden)) >= len(SOURCES):
            return _err("플랫폼을 하나 이상은 보이게 해주세요.")
        cfg["hidden_sources"] = sorted(set(hidden))

    key = (data.get("api_key") or "").strip()
    if key:
        try:
            SOURCES[source_id](api_key=key).check_key()
        except SourceError as e:
            msg = str(e)
            # 막 승인된 키는 1~2시간 뒤에야 통하므로, 확인에 실패해도 키는 저장해 둔다.
            warning = "키는 저장했지만 아직 나라장터 API가 이 키를 받지 않습니다. " + msg
        cfg["api_keys"][source_id] = key

    # 하루 API 호출 한도 (개발계정 1,000. 운영계정은 더 크다)
    if "api_daily_limit" in data:
        try:
            limit = int(data.get("api_daily_limit") or storage.DEFAULT_API_DAILY_LIMIT)
            if limit < 1:
                raise ValueError
        except (TypeError, ValueError):
            return _err("하루 API 호출 한도는 1 이상의 숫자로 입력해주세요.")
        cfg["api_daily_limit"] = limit

    # API 키 만료일 (공공데이터포털 '활용신청 현황'의 만료예정일). 키는 따로 두고 config.json 에 저장한다.
    # 요청에 key_expiry 가 없으면 기존 값을 그대로 두고, 빈 문자열이면 지운다.
    if "key_expiry" in data:
        raw = (data.get("key_expiry") or "").strip()
        expiries = cfg.setdefault("key_expiry", {})
        if not raw:
            expiries.pop(source_id, None)
        else:
            expiry = _parse_day(raw)
            if not expiry:
                return _err("만료일은 2028-11-28 형식으로 입력해주세요.")
            expiries[source_id] = expiry.isoformat()

    try:
        storage.save_config(cfg, old_key_dir=old_key_dir)
    except OSError as e:
        return _err(f"설정을 저장하지 못했습니다: {e}")
    return jsonify({"ok": True, "warning": warning})


PICK_FOLDER_SCRIPT = r"""
import sys, tkinter as tk
from tkinter import filedialog
root = tk.Tk(); root.withdraw(); root.attributes("-topmost", True)
path = filedialog.askdirectory(initialdir=sys.argv[1] or None, title=sys.argv[2], mustexist=False)
sys.stdout.buffer.write((path or "").encode("utf-8"))
"""


@app.post("/api/pick-folder")
def pick_folder():
    """내 컴퓨터의 폴더 선택 창을 띄운다(브라우저는 폴더 경로를 알려주지 않아서 서버가 띄움)."""
    data = request.get_json(silent=True) or {}
    initial = data.get("initial") or ""
    if initial and not Path(initial).expanduser().exists():
        initial = str(Path(initial).expanduser().parent)
    try:
        out = subprocess.run(
            [sys.executable, "-c", PICK_FOLDER_SCRIPT, initial, data.get("title") or "폴더 선택"],
            capture_output=True, timeout=600,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return _err(f"폴더 선택 창을 열지 못했습니다: {e}")
    if out.returncode != 0:
        return _err("폴더 선택 창을 열지 못했습니다. 경로를 직접 입력해주세요.")
    path = out.stdout.decode("utf-8").strip()
    return jsonify({"ok": True, "path": str(Path(path)) if path else ""})


# --- 키워드 기록 ----------------------------------------------------------
@app.get("/api/keywords")
def get_keywords():
    return jsonify({"ok": True, "keywords": storage.load_keywords()})


@app.delete("/api/keywords")
def delete_keywords():
    data = request.get_json(silent=True) or {}
    kws = storage.delete_keyword(None if data.get("all") else (data.get("entry") or data.get("keyword", "")))
    return jsonify({"ok": True, "keywords": kws})


# --- 기본 검색 조건 (포함·제외 키워드, 검색 공고 수, 조회 기간, 업무구분) ----------
@app.post("/api/default-search")
def save_default_search():
    data = request.get_json(silent=True) or {}
    include = split_keywords(data.get("include") or [])
    if not include:
        return _err("포함 키워드를 하나 이상 넣어주세요.")
    try:
        values = {
            "include": include,
            "exclude": split_keywords(data.get("exclude") or []),
            "max_count": max(1, min(int(data.get("max_count", 20)), MAX_COUNT_LIMIT)),
            "lookback_days": max(1, min(int(data.get("lookback_days", 60)), 365)),
            "kinds": [k for k in (data.get("kinds") or ["용역"]) if k in ("용역", "물품", "공사", "외자", "기타")] or ["용역"],
        }
    except (TypeError, ValueError):
        return _err("검색 공고 수와 조회 기간은 숫자로 입력해주세요.")
    try:
        saved = storage.save_default_search(values)
    except OSError as e:
        return _err(f"기본 조건을 저장하지 못했습니다: {e}")
    return jsonify({"ok": True, "default_search": saved})


# --- 검색 -----------------------------------------------------------------
@app.post("/api/search")
def search():
    data = request.get_json(silent=True) or {}
    # 포함 키워드: 하나라도 공고명에 있으면 찾는다(OR). 제외 키워드: 하나라도 있으면 뺀다.
    keywords = split_keywords(data.get("include") or data.get("keyword") or [])
    exclude = split_keywords(data.get("exclude") or [])
    if not keywords:
        return _err("포함 키워드를 입력해주세요.")
    try:
        max_count = max(1, min(int(data.get("max_count", 20)), MAX_COUNT_LIMIT))
        lookback = max(1, min(int(data.get("lookback_days", 60)), 365))
    except (TypeError, ValueError):
        return _err("검색 공고 수와 조회 기간은 숫자로 입력해주세요.")

    source_id = data.get("source", "g2b")
    try:
        source = _make_source(source_id)
        notices = source.search(keywords, max_count, {
            "kinds": data.get("kinds") or ["용역"],
            "lookback_days": lookback,
            "exclude": exclude,
            "demo_base": request.host_url.rstrip("/"),
        })
    except SourceError as e:
        return _err(str(e))

    storage.add_keyword({"include": keywords, "exclude": exclude})
    return jsonify({
        "ok": True,
        "notices": [n.to_dict() for n in notices],
        "excluded": getattr(source, "last_excluded", 0),
        "warnings": getattr(source, "last_warnings", []),
        "api_calls": source.api_calls,
        "api_usage": storage.api_usage(),
        "keywords": storage.load_keywords(),
    })


# --- 다운로드 -------------------------------------------------------------
@app.post("/api/download")
def download():
    data = request.get_json(silent=True) or {}
    try:
        notice = Notice.from_dict(data["notice"])
    except (KeyError, TypeError) as e:
        return _err(f"공고 정보가 올바르지 않습니다: {e}")
    # 검색 결과에 없는 첨부(나라장터는 e발주 '제안요청정보'의 제안요청서 등)를 받을 때 함께 찾는다.
    warning = None
    extra = []
    api_calls = 0
    if notice.source in SOURCES:
        src = None
        try:
            src = _make_source(notice.source)
            extra = src.extra_attachments(notice)
        except SourceError as e:
            warning = f"제안요청정보(e발주) 첨부를 확인하지 못했습니다: {e}"
        except Exception as e:  # noqa: BLE001 - 추가 첨부 실패가 기본 다운로드를 막지 않게
            warning = f"제안요청정보(e발주) 첨부를 확인하지 못했습니다({type(e).__name__})."
        api_calls = src.api_calls if src else 0
    known = {a.url for a in notice.attachments}
    extra = [a for a in extra if a.url not in known]
    notice.attachments = list(notice.attachments) + extra

    where = target_folder.resolve()
    try:
        where["path"].mkdir(parents=True, exist_ok=True)
        result = download_notice(notice, where["path"])
    except OSError as e:
        return _err(f"폴더를 만들거나 파일을 저장하지 못했습니다: {e}")
    # 풀지 못한 zip 은 화면 2단계의 "확인할 것"으로 알린다(zip 은 공고 폴더에 남아 있다)
    if result.get("unzip_failed"):
        bad = " · ".join(f"{u['zip']}: {u['error']}" for u in result["unzip_failed"])
        note = f"zip을 풀지 못했습니다. 공고 폴더에서 직접 열어 보세요({bad})."
        warning = f"{warning} {note}" if warning else note
    if where["fallback"] and where["auto_problem"]:
        note = f"검토할 공고 폴더 대신 나라장터_공고 폴더에 받았습니다. {where['auto_problem']}"
        warning = f"{warning} {note}" if warning else note
    return jsonify({"ok": True, **result, "warning": warning, "extra_count": len(extra),
                    "api_calls": api_calls, "api_usage": storage.api_usage(),
                    "attachments": [asdict(a) for a in notice.attachments]})


def _all_downloaded() -> dict:
    """받아 둔 공고를 모든 저장 폴더(지금 받는 곳 → 예전에 받던 곳 순)에서 찾는다. 같은 공고면 앞의 것을 쓴다."""
    index: dict = {}
    for root in reversed(target_folder.search_roots()):
        index.update(_downloaded_index(root))
    return index


def _downloaded_index(root: Path) -> dict:
    """저장 폴더 바로 아래 공고 폴더들의 공고정보.txt 를 읽어 {공고번호: 정보} 를 만든다.
    폴더 이름을 바꿨거나 _공고번호 가 붙은 폴더도 내용(공고번호)으로 찾는다."""
    index = {}
    try:
        folders = [d for d in root.iterdir() if d.is_dir()]
    except OSError:
        return index
    for folder in folders:
        info = folder / INFO_FILE
        try:
            m = re.search(r"^공고번호:\s*(\S+)", info.read_text(encoding="utf-8", errors="ignore"), re.M)
            if not m:
                continue
            files = [f for f in folder.iterdir() if f.is_file() and f.name != INFO_FILE and not f.name.endswith(".part")]
        except OSError:
            continue
        if files:
            index[m.group(1)] = {
                "folder": str(folder),
                "files": len(files),
                "date": datetime.fromtimestamp(info.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
            }
    return index


@app.post("/api/downloaded")
def downloaded():
    """검색 결과 공고 중 첨부파일을 이미 받은 공고를 알려준다 (받음 표시용)."""
    data = request.get_json(silent=True) or {}
    index = _all_downloaded()
    ids = {str((d or {}).get("notice_id", "")) for d in data.get("notices") or []}
    return jsonify({"ok": True, "downloaded": {i: index[i] for i in ids if i in index}})


@app.get("/api/notice-files")
def notice_files():
    """받아 둔 공고 한 건의 파일 이름과 크기 (front 3단계 파일 업로드 화면이 쓴다).
    공고정보.txt 와 받는 중인 .part 파일은 뺀다. 아직 받지 않은 공고면 files 가 빈 목록이다."""
    notice_id = str(request.args.get("notice_id", "")).strip()
    if not notice_id:
        return _err("notice_id 가 필요합니다.")
    index = _all_downloaded()
    found = index.get(notice_id)
    if not found:
        return jsonify({"ok": True, "folder": None, "files": []})
    folder = Path(found["folder"])
    files = []
    for f in sorted(folder.iterdir()):
        if f.is_file() and f.name != INFO_FILE and not f.name.endswith(".part"):
            try:
                files.append({"name": f.name, "size": f.stat().st_size})
            except OSError:
                continue
    return jsonify({"ok": True, "folder": str(folder), "files": files})


@app.get("/api/notice-file")
def notice_file():
    """받아 둔 공고 한 건의 파일 하나의 내용 (front 3단계가 받아서 분석 백엔드에 올린다).
    /api/notice-files 가 보여 주는 파일만 준다: 그 공고 폴더 바로 아래의 파일, 공고정보.txt · .part 제외.
    이름에 경로가 섞여 있으면(../, 하위 폴더) 거절한다."""
    notice_id = str(request.args.get("notice_id", "")).strip()
    name = str(request.args.get("name", ""))
    if not notice_id or not name:
        return _err("notice_id 와 name 이 필요합니다.")
    if name != Path(name).name or name in (".", "..") or name == INFO_FILE or name.endswith(".part"):
        return _err("받을 수 없는 파일 이름입니다.")
    found = _all_downloaded().get(notice_id)
    if not found:
        return _err("받아 둔 공고가 아닙니다.", 404)
    folder = Path(found["folder"]).resolve()
    target = (folder / name).resolve()
    if target.parent != folder or not target.is_file():
        return _err("받아 둔 파일이 아닙니다.", 404)
    try:
        body = target.read_bytes()
    except OSError as e:
        return _err(f"파일을 읽지 못했습니다: {e}", 500)
    return Response(body, mimetype="application/octet-stream", headers={"Cache-Control": "no-store"})


@app.post("/api/open-folder")
def open_folder():
    data = request.get_json(silent=True) or {}
    roots = [r.expanduser().resolve() for r in target_folder.search_roots()]
    root = roots[0]
    target = Path(data.get("path") or root).expanduser().resolve()
    if not any(target == r or r in target.parents for r in roots):
        return _err("저장 폴더 밖은 열 수 없습니다.")
    target.mkdir(parents=True, exist_ok=True)
    try:
        if sys.platform.startswith("win"):
            os.startfile(target)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(target)])
        else:
            subprocess.Popen(["xdg-open", str(target)])
    except Exception as e:  # noqa: BLE001
        return _err(f"폴더를 열지 못했습니다: {e}")
    return jsonify({"ok": True})


# --- 데모용 가짜 공고/첨부파일 -------------------------------------------
DEMO_NOTICE_PAGE = """<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><title>{title} - 입찰공고 상세 (데모)</title>
<style>
  body {{ margin: 0; background: #f1f3f6; font-family: "Malgun Gothic", "맑은 고딕", sans-serif; color: #222; }}
  .bar {{ background: #1f3a68; color: #fff; padding: 14px 24px; font-size: 18px; font-weight: bold; }}
  .card {{ max-width: 860px; margin: 24px auto; background: #fff; border-radius: 8px;
          box-shadow: 0 1px 4px rgba(0,0,0,.12); padding: 24px 28px; }}
  .note {{ background: #fff8d6; border: 1px solid #e8d375; border-radius: 6px; padding: 10px 14px;
          font-size: 14px; margin-bottom: 18px; }}
  h1 {{ font-size: 20px; margin: 0 0 16px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
  th, td {{ border: 1px solid #d5dae1; padding: 9px 12px; text-align: left; vertical-align: top; }}
  th {{ width: 140px; background: #f5f7fa; font-weight: bold; }}
  ul {{ margin: 0; padding-left: 18px; }}
</style></head>
<body>
<div class="bar">입찰공고 상세 (데모)</div>
<div class="card">
  <div class="note">시연용 가상 공고입니다. 실제 나라장터를 쓰면 이 창에 나라장터 공고 원문이 열립니다.</div>
  <h1>{title}</h1>
  <table>
    <tr><th>공고번호</th><td>{no}</td></tr>
    <tr><th>공고기관</th><td>{org}</td></tr>
    <tr><th>업무구분</th><td>{kind}</td></tr>
    <tr><th>공고일시</th><td>{posted}</td></tr>
    <tr><th>입찰마감일시</th><td>{close}</td></tr>
    <tr><th>추정가격</th><td>{price}</td></tr>
    <tr><th>제안요청정보</th><td><ul>{eorder}</ul></td></tr>
    <tr><th>첨부파일</th><td><ul>{files}</ul></td></tr>
  </table>
</div>
</body></html>"""


@app.get("/demo-notice/<no>")
def demo_notice(no):
    from sources.demo import find_item
    it = find_item(no)
    if it is None:
        abort(404)
    e = html.escape
    return DEMO_NOTICE_PAGE.format(
        title=e(it["title"]),
        no=e(f"{no}-000"),
        org=e(it["org"]),
        kind=e(it["kind"]),
        posted=it["posted"].strftime("%Y-%m-%d %H:%M"),
        close=it["close"].strftime("%Y-%m-%d %H:%M"),
        price=e(f"{it['price']:,}원" if it["price"] else "공고문 참조"),
        files="".join(f"<li>{e(f)}</li>" for f in it["files"]),
        eorder="".join(f"<li>{e(f)}</li>" for f in it["eorder"]) or "<li>없음</li>",
    )


@app.get("/demo-files/<no>/<path:name>")
def demo_file(no, name):
    from sources.demo import find_item
    it = find_item(no)
    if it is None or name not in it["files"] + it["eorder"]:
        abort(404)
    body = "\n".join([
        "[데모 첨부파일]",
        f"공고명: {it['title']}",
        f"공고번호: {no}-000",
        f"파일명: {name}",
        "",
        "시연용 가상 파일이라 내용이 비어 있습니다. 실제 공고에서는 이 자리에 원본 파일이 저장됩니다.",
        "",
    ]).encode("utf-8")
    return Response(body, mimetype="application/octet-stream")


APP_ID = "narajangteo-collector"
APP_DIR = Path(__file__).resolve().parent


def code_version() -> str:
    """앱 코드 파일(py·html·js·css)의 이름·크기·수정 시각으로 만든 버전 값. 코드가 바뀌면 달라진다."""
    import hashlib
    h = hashlib.sha1()
    files = sorted([*APP_DIR.glob("*.py"), *APP_DIR.glob("sources/*.py"),
                    *APP_DIR.glob("templates/*.html"), *APP_DIR.glob("static/*.js"), *APP_DIR.glob("static/*.css")])
    for f in files:
        try:
            st = f.stat()
        except OSError:
            continue
        h.update(f"{f.relative_to(APP_DIR)}|{st.st_size}|{int(st.st_mtime)}".encode("utf-8"))
    return h.hexdigest()[:12]


SERVER_VERSION = code_version()     # 이 서버가 켜질 때의 코드 버전

# --- 화면이 모두 닫히면 자동 종료 ----------------------------------------------
# 열린 화면은 30초마다 /api/heartbeat 로 살아 있다고 알린다. 아무 화면도 없이 IDLE_SECONDS 가 지나면 서버가 꺼진다.
# (창 없이 뒤에서 도는 서버가 브라우저만 닫았을 때 계속 남아 있지 않게.) 검색·다운로드 중에는 끄지 않는다.
IDLE_SECONDS = int(os.environ.get("COLLECTOR_IDLE_SECONDS", "300"))
STARTUP_GRACE_SECONDS = int(os.environ.get("COLLECTOR_STARTUP_GRACE", "120"))
_started_at = time.time()
_last_seen = time.time()
_busy = 0
_busy_lock = threading.Lock()
BUSY_PATHS = ("/api/search", "/api/download", "/api/settings", "/api/pick-folder")


@app.before_request
def _track_activity():
    global _last_seen, _busy
    if request.path != "/api/ping":
        _last_seen = time.time()
    if request.path in BUSY_PATHS:
        with _busy_lock:
            _busy += 1
        request.environ["collector.busy"] = True


@app.teardown_request
def _track_done(_exc=None):
    global _busy, _last_seen
    if request.environ.get("collector.busy"):
        with _busy_lock:
            _busy = max(0, _busy - 1)
        _last_seen = time.time()


@app.post("/api/heartbeat")
def heartbeat():
    return jsonify({"ok": True})


def _idle_watchdog():
    while True:
        time.sleep(min(15, max(1, IDLE_SECONDS // 4)))
        now = time.time()
        if now - _started_at < STARTUP_GRACE_SECONDS or _busy:
            continue
        if now - _last_seen > IDLE_SECONDS:
            span = f"{IDLE_SECONDS // 60}분" if IDLE_SECONDS >= 60 else f"{IDLE_SECONDS}초"
            print(f"[종료] 열린 화면이 {span} 넘게 없어서 수집기를 자동으로 끝냅니다.", flush=True)
            os._exit(0)


@app.get("/api/ping")
def ping():
    """이미 켜진 수집기인지 확인할 때 쓰는 주소 (두 번 실행해도 서버를 하나만 띄우려고).
    version 이 지금 파일과 다르면 실행 파일이 예전 서버를 끄고 새로 띄운다.
    idle_seconds: 화면에서 마지막 요청(heartbeat 포함)이 온 뒤 지난 초. 끌지는 run.py 가 정한다."""
    return jsonify({"ok": True, "app": APP_ID, "version": SERVER_VERSION, "busy": _busy > 0,
                    "idle_seconds": int(time.time() - _last_seen)})


@app.post("/api/shutdown")
def shutdown():
    """화면의 '프로그램 종료' 버튼: 응답을 보낸 뒤 서버 프로세스를 끈다. 이 PC 안에서 온 요청만 받는다."""
    if request.remote_addr not in ("127.0.0.1", "::1"):
        return _err("이 PC에서만 종료할 수 있습니다.", 403)
    print("[종료] 화면의 '프로그램 종료' 버튼으로 수집기를 끝냅니다.", flush=True)
    threading.Timer(0.5, lambda: os._exit(0)).start()
    return jsonify({"ok": True})


# --- 실행 -------------------------------------------------------------------
LOG_FILE = storage.DATA_DIR / "server.log"
LOG_MAX_BYTES = 1024 * 1024


def _use_log_file_if_no_console() -> None:
    """pythonw(검은 창 없이 실행)에는 출력 창이 없어서, 출력·오류를 data/server.log 로 보낸다.
    1MB 가 넘으면 이전 로그를 server.log.1 로 돌리고 새로 시작한다."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > LOG_MAX_BYTES:
            LOG_FILE.replace(LOG_FILE.with_name("server.log.1"))
    except OSError:
        pass
    log = open(LOG_FILE, "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = log


def _show_error(message: str) -> None:
    """창 없이 실행 중이면 윈도우 메시지 창으로, 아니면 콘솔에 알린다."""
    print(f"[오류] {message}", flush=True)
    if sys.platform.startswith("win") and getattr(sys, "_no_console", False):
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, message, "나라장터 공고 수집기", 0x10)
        except Exception:  # noqa: BLE001
            pass


def _ping(url: str) -> dict | None:
    import json
    import urllib.request
    try:
        with urllib.request.urlopen(f"{url}/api/ping", timeout=2) as r:
            data = json.loads(r.read().decode("utf-8"))
            return data if data.get("app") == APP_ID else None
    except Exception:  # noqa: BLE001
        return None


def _replace_old_server(url: str, info: dict) -> bool:
    """켜져 있는 수집기가 예전 코드면 끄고 True. 같은 코드이거나 작업 중이면 False(그대로 둔다)."""
    import urllib.request
    if info.get("version") == code_version():
        return False
    if info.get("busy"):
        print("[시작] 예전 버전 수집기가 작업 중이라 그대로 둡니다. 끝난 뒤 '프로그램 종료' 후 다시 실행해주세요.", flush=True)
        return False
    print("[시작] 켜져 있는 수집기가 예전 버전이라 끄고 새 버전으로 다시 켭니다.", flush=True)
    try:
        urllib.request.urlopen(urllib.request.Request(f"{url}/api/shutdown", data=b"{}", method="POST",
                                                      headers={"Content-Type": "application/json"}), timeout=3).read()
    except Exception:  # noqa: BLE001
        pass
    for _ in range(40):          # 최대 10초 기다린다
        time.sleep(0.25)
        if _ping(url) is None:
            time.sleep(0.5)
            return True
    return False


def _already_running(url: str) -> bool | None:
    """True: 수집기가 이미 켜져 있음 / False: 포트가 비어 있음 / None: 다른 프로그램이 포트를 쓰는 중."""
    import socket
    info = _ping(url)
    if info is not None and not _replace_old_server(url, info):
        return True
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((HOST, PORT))
        except OSError:
            return None
    return False


def json_app_id(raw: bytes) -> str:
    import json
    try:
        return json.loads(raw.decode("utf-8")).get("app", "")
    except (ValueError, AttributeError):
        return ""


def _open_browser_wanted() -> bool:
    """수집기 자체 화면을 브라우저로 열지. 화면은 팀 화면(front/)만 쓰므로 기본은 열지 않는다.
    수집기 화면이 필요하면 COLLECTOR_OPEN_BROWSER=1 로 실행한다(NO_BROWSER 가 있으면 여전히 열지 않음)."""
    return bool(os.environ.get("COLLECTOR_OPEN_BROWSER")) and not os.environ.get("NO_BROWSER")


def main():
    sys._no_console = sys.stdout is None   # pythonw 로 실행됐는지 (오류를 메시지 창으로 보여줄지)
    _use_log_file_if_no_console()
    url = f"http://{HOST}:{PORT}"
    state = _already_running(url)
    if state is True:   # 이미 켜져 있으면 새로 띄우지 않는다
        print(f"[시작] 수집기가 이미 켜져 있습니다: {url}", flush=True)
        if _open_browser_wanted():
            webbrowser.open(url)
        return
    if state is None:
        _show_error(f"{PORT}번 포트를 다른 프로그램이 쓰고 있어서 수집기를 켤 수 없습니다.\n"
                    "그 프로그램을 끄거나 컴퓨터를 다시 시작한 뒤 다시 실행해주세요.")
        sys.exit(1)
    print(f"[시작] {datetime.now():%Y-%m-%d %H:%M:%S} 나라장터 공고 수집기: {url}", flush=True)
    if not sys._no_console:
        print("  (끝내려면 화면의 '프로그램 종료' 버튼 또는 이 창에서 Ctrl+C)\n", flush=True)
    if _open_browser_wanted():
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    threading.Thread(target=_idle_watchdog, daemon=True).start()
    app.run(host=HOST, port=PORT, debug=False, threaded=True)


if __name__ == "__main__":
    main()
