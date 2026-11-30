"""공고 한 건의 첨부파일을 '공고명_마감일' 폴더에 내려받는다."""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

import requests

from sources.base import Notice

INFO_FILE = "공고정보.txt"
MAX_NAME_LEN = 80
# 윈도우는 전체 경로가 260자를 넘으면 파일을 만들지 못한다. 여유를 두고 이 길이 안에 맞춘다.
MAX_PATH_LEN = 240
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; notice-collector/1.0)"}


def safe_name(name: str, max_len: int = MAX_NAME_LEN) -> str:
    """윈도우·맥에서 폴더/파일 이름으로 못 쓰는 문자를 바꾼다."""
    name = re.sub(r'[\\/:*?"<>|\r\n\t]', " ", name or "")
    name = re.sub(r"\s+", " ", name).strip(" .")
    if len(name) > max_len:
        stem, dot, ext = name.rpartition(".")
        if dot and len(ext) <= 6:
            name = stem[: max_len - len(ext) - 1].rstrip() + "." + ext
        else:
            name = name[:max_len].rstrip()
    return name or "이름없음"


def folder_name(notice: Notice) -> str:
    close = notice.close_at[:10] if notice.close_at else "마감일미상"
    return f"{safe_name(notice.title)}_{close}"


def _fit_folder_name(root: Path, name: str) -> str:
    """저장 폴더가 깊을 때(예: G:\\내 드라이브\\...) 공고 폴더 이름을 줄여 파일 이름이 들어갈 자리를 남긴다."""
    room = MAX_PATH_LEN - len(str(root)) - 1 - 60   # 파일 이름 몫으로 최소 60자 남긴다
    if room < len(name):
        name = name[: max(room, 20)].rstrip(" ._")
    return name or "공고"


def fit_file_name(folder: Path, name: str) -> str:
    """폴더 경로 + 파일 이름이 MAX_PATH_LEN 을 넘으면 확장자는 남기고 이름 앞부분만 쓴다."""
    room = MAX_PATH_LEN - len(str(folder)) - 1 - 6   # ' (12)' 같은 번호 붙일 자리
    return safe_name(name, max(room, 12)) if len(name) > room else name


def notice_folder(root: Path, notice: Notice) -> Path:
    folder = root / _fit_folder_name(root, folder_name(notice))
    info = folder / INFO_FILE
    # 이름·마감일이 같은 다른 공고가 이미 있으면 공고번호를 붙여 구분한다.
    if info.exists() and f"공고번호: {notice.notice_id}" not in info.read_text(encoding="utf-8", errors="ignore"):
        folder = root / _fit_folder_name(root, f"{folder_name(notice)}_{safe_name(notice.notice_id)}")
    return folder


def _filename_from_response(r: requests.Response) -> str | None:
    cd = r.headers.get("Content-Disposition", "")
    m = re.search(r"filename\*\s*=\s*[^']*''([^;]+)", cd)
    if m:
        return unquote(m.group(1))
    m = re.search(r'filename\s*=\s*"?([^";]+)"?', cd)
    if m:
        raw = m.group(1)
        for enc in ("utf-8", "cp949"):
            try:
                return unquote(raw.encode("latin-1").decode(enc))
            except (UnicodeEncodeError, UnicodeDecodeError):
                continue
        return unquote(raw)
    return None


def _unique(path: Path) -> Path:
    if not path.exists():
        return path
    stem, suffix = path.stem, path.suffix
    i = 1
    while (path.parent / f"{stem} ({i}){suffix}").exists():
        i += 1
    return path.parent / f"{stem} ({i}){suffix}"


def write_info(folder: Path, notice: Notice) -> None:
    lines = [
        f"공고명: {notice.title}",
        f"공고번호: {notice.notice_id}",
        f"공고기관: {notice.org}",
        f"업무구분: {notice.kind}",
        f"공고일시: {notice.posted_at or ''}",
        f"마감일시: {notice.close_at or ''}",
        f"공고 바로가기: {notice.url}",
        f"출처: {notice.source}",
        f"저장일시: {datetime.now().isoformat(timespec='seconds')}",
        "",
        "첨부파일 목록:",
        *[f"- [{'제안요청정보(e발주)' if a.origin == 'e발주' else '공고 첨부'}] "
          f"{a.name or (a.doc + ' (파일명은 받을 때 확인)')}: {a.url}"
          for a in notice.attachments],
    ]
    (folder / INFO_FILE).write_text("\n".join(lines), encoding="utf-8")


def download_notice(notice: Notice, root: str | Path, session: requests.Session | None = None) -> dict:
    session = session or requests.Session()
    root = Path(root).expanduser()
    folder = notice_folder(root, notice)
    folder.mkdir(parents=True, exist_ok=True)
    write_info(folder, notice)

    saved, skipped, failed = [], [], []
    done_names = set()   # 이번에 처리한 파일 이름 (같은 파일이 두 번 올라온 경우 한 번만 받는다)
    for att in notice.attachments:
        part = None
        try:
            with session.get(att.url, headers=HEADERS, stream=True, timeout=60) as r:
                r.raise_for_status()
                name = att.name or _filename_from_response(r) or att.doc or "첨부파일"
                if not att.name and fit_file_name(folder, safe_name(name, 120)) in done_names:
                    continue   # 이름 없이 올라온 중복 파일
                if "." not in name:  # 확장자가 없으면 서버가 알려준 이름에서 가져온다
                    server_name = _filename_from_response(r) or ""
                    if "." in server_name:
                        name += "." + server_name.rsplit(".", 1)[1]
                target = folder / fit_file_name(folder, safe_name(name, 120))
                done_names.add(target.name)
                size = int(r.headers.get("Content-Length") or -1)
                if target.exists() and size >= 0 and target.stat().st_size == size:
                    skipped.append(target.name)   # 이미 받은 파일
                    continue
                # 임시 파일로 받은 뒤, 같은 이름·같은 크기 파일이 이미 있으면 복사본을 만들지 않는다.
                part = target.with_name(target.name + ".part")
                with open(part, "wb") as f:
                    for chunk in r.iter_content(chunk_size=64 * 1024):
                        f.write(chunk)
                if target.exists() and target.stat().st_size == part.stat().st_size:
                    part.unlink()
                    skipped.append(target.name)
                    continue
                target = _unique(target)
                part.replace(target)
                saved.append(target.name)
        except Exception as e:  # noqa: BLE001 - 한 파일 실패가 나머지를 막지 않게
            failed.append({"name": att.name or att.doc, "error": str(e)[:200]})
            if part is not None:
                try:
                    part.unlink(missing_ok=True)
                except OSError:
                    pass

    return {
        "notice_id": notice.notice_id,
        "folder": str(folder),
        "saved": saved,
        "skipped": skipped,
        "failed": failed,
    }
