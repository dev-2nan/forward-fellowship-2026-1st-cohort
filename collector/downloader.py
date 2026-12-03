"""공고 한 건의 첨부파일을 '공고명_마감일' 폴더에 내려받는다."""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

import requests

from sources.base import Notice
from unzip import extract_zip, is_zip_name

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


def _numbered(path: Path, n: int) -> Path:
    """n 번째로 겹친 이름: '이름 (n).확장자'. n 이 0 이면 원래 이름."""
    return path if n == 0 else path.parent / f"{path.stem} ({n}){path.suffix}"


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
    # 같은 파일인지는 이름이 아니라 URL 로 가린다. 같은 URL 이 두 번 올라오면 한 번만 받고 skipped 에 적는다.
    # 다른 URL 인데 이름이 겹치면 '이름 (1)', '이름 (2)' 로 저장한다. 번호는 이번 목록 안의 순서로 정하므로
    # 다시 받아도 같은 URL 은 같은 파일 이름으로 가고, 그 파일을 최신본으로 덮어쓴다(사본이 쌓이지 않는다).
    seen_urls: set[str] = set()
    name_uses: dict[str, int] = {}   # 이번에 쓴 파일 이름(소문자) → 같은 이름을 쓴 횟수
    unzipped, unzip_failed = [], []

    def handle_zip(path: Path | None) -> None:
        """zip 이면 같은 폴더에 풀고 지운다(unzip.py). 풀지 못하면 zip 을 남기고 이유를 알린다."""
        if path is None or not is_zip_name(path.name) or not path.exists():
            return
        res = extract_zip(path, safe_name, name_uses, fit_name=fit_file_name)
        if res.error:
            unzip_failed.append({"zip": res.zip_name, "error": res.error})
        else:
            unzipped.append({"zip": res.zip_name, "files": res.files})

    for att in notice.attachments:
        label = att.name or att.doc or "첨부파일"
        if att.url in seen_urls:
            skipped.append(label)   # 목록에 같은 첨부가 두 번 올라온 경우
            continue
        seen_urls.add(att.url)
        part = None
        try:
            with session.get(att.url, headers=HEADERS, stream=True, timeout=60) as r:
                r.raise_for_status()
                name = att.name or _filename_from_response(r) or att.doc or "첨부파일"
                if "." not in name:  # 확장자가 없으면 서버가 알려준 이름에서 가져온다
                    server_name = _filename_from_response(r) or ""
                    if "." in server_name:
                        name += "." + server_name.rsplit(".", 1)[1]
                base = folder / fit_file_name(folder, safe_name(name, 120))
                n = name_uses.get(base.name.lower(), 0)
                name_uses[base.name.lower()] = n + 1
                target = _numbered(base, n)
                try:
                    size = int(r.headers.get("Content-Length") or -1)
                except ValueError:
                    size = -1
                if target.exists() and size >= 0 and target.stat().st_size == size:
                    skipped.append(target.name)   # 이미 받은 파일(크기가 같다)
                    handle_zip(target)   # 지난번에 풀지 못해 남은 zip 이면 다시 풀어 본다
                    continue
                # 임시 파일로 받은 뒤 바꿔 넣는다. 내용이 같으면 그대로 두고, 다르면 최신본으로 덮어쓴다.
                part = target.with_name(target.name + ".part")
                with open(part, "wb") as f:
                    for chunk in r.iter_content(chunk_size=64 * 1024):
                        f.write(chunk)
                if target.exists() and target.read_bytes() == part.read_bytes():
                    part.unlink()
                    skipped.append(target.name)
                    handle_zip(target)
                    continue
                part.replace(target)
                saved.append(target.name)
                handle_zip(target)
        except Exception as e:  # noqa: BLE001 - 한 파일 실패가 나머지를 막지 않게
            failed.append({"name": label, "error": str(e)[:200]})
            if part is not None:
                try:
                    part.unlink(missing_ok=True)
                except OSError:
                    pass

    if unzipped or unzip_failed:
        _append_unzip_info(folder, unzipped, unzip_failed)
    return {
        "notice_id": notice.notice_id,
        "folder": str(folder),
        "saved": saved,
        "skipped": skipped,
        "failed": failed,
        "unzipped": unzipped,
        "unzip_failed": unzip_failed,
    }


def _append_unzip_info(folder: Path, unzipped: list[dict], unzip_failed: list[dict]) -> None:
    """공고정보.txt 에 어떤 zip 에서 어떤 파일을 꺼냈는지 적는다(zip 은 지웠으므로 출처를 여기 남긴다)."""
    lines = ["", "압축 푼 첨부(zip → 꺼낸 파일, zip 은 지움):"]
    lines += [f"- {u['zip']} → {', '.join(u['files'])}" for u in unzipped]
    lines += [f"- {u['zip']} → 풀지 못함({u['error']}), zip 을 남겨 둠" for u in unzip_failed]
    with open(folder / INFO_FILE, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
