"""받은 zip 첨부를 공고 폴더에 푼다.

나라장터 공고는 제안요청서 · 제출서식을 zip 으로 묶어 올리는 경우가 많다. 화면(3단계)과 분석 백엔드는 zip 을 읽지 못하므로
수집기가 받자마자 같은 공고 폴더에 풀어 둔다.

- 폴더 구조는 버리고 파일만 공고 폴더 바로 아래에 둔다(화면 · /api/notice-file 이 폴더 바로 아래 파일만 다루므로).
  zip 안의 경로는 이름만 쓰므로 '../' 나 절대 경로로 폴더 밖에 쓰는 일이 생기지 않는다.
- 윈도우에서 만든 zip 은 한글 이름을 cp949 로 적고 UTF-8 표시를 하지 않는다. 그런 이름은 cp949 로 다시 읽는다.
- zip 안의 zip 은 한 번 더 푼다(MAX_DEPTH).
- 너무 크거나 파일이 너무 많은 zip(압축 폭탄)은 풀지 않는다.
- 다 풀면 zip 을 지운다. 비밀번호가 걸렸거나 깨진 zip 은 지우지 않고 남겨 두고 이유를 돌려준다.
- 같은 이름은 '이름 (1)' 처럼 번호를 붙인다. 번호는 zip 안의 순서로 정하므로 다시 받아도 같은 파일 이름이 되고,
  내용이 같으면 그대로 둔다(사본이 쌓이지 않는다).
"""
from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

MAX_DEPTH = 2                       # zip 안의 zip 까지
MAX_FILES = 500                     # zip 하나에서 꺼낼 파일 수
MAX_TOTAL_BYTES = 500 * 1024 * 1024  # zip 하나에서 꺼낼 전체 크기
MAX_RATIO = 200                     # 파일 하나의 압축률(풀린 크기 / 압축 크기) 상한
SKIP_PARTS = {"__MACOSX"}
SKIP_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini"}


class UnzipError(Exception):
    """zip 을 풀 수 없음(사람이 읽을 이유가 메시지)."""


@dataclass
class UnzipResult:
    zip_name: str
    files: list[str] = field(default_factory=list)      # 꺼낸(또는 이미 같은 내용이 있던) 파일 이름
    error: str | None = None                             # 풀지 못한 이유. 있으면 zip 은 남겨 둔다


def is_zip_name(name: str) -> bool:
    # hwpx · docx · xlsx 도 속은 zip 이지만 문서이므로 확장자가 .zip 인 것만 푼다
    return name.lower().endswith(".zip")


def member_name(info: zipfile.ZipInfo) -> str:
    """zip 안의 이름을 바르게 읽는다. UTF-8 표시(0x800)가 없으면 파이썬은 cp437 로 읽으므로 cp949 로 다시 읽어 본다."""
    if info.flag_bits & 0x800:
        return info.filename
    raw = info.filename.encode("cp437", errors="replace")
    for enc in ("utf-8", "cp949"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return info.filename


def _members(archive: zipfile.ZipFile) -> list[tuple[zipfile.ZipInfo, str]]:
    out = []
    for info in archive.infolist():
        if info.is_dir():
            continue
        path = PurePosixPath(member_name(info).replace("\\", "/"))
        if any(p in SKIP_PARTS for p in path.parts) or path.name in SKIP_NAMES or path.name.startswith("._"):
            continue
        if not path.name:
            continue
        out.append((info, path.name))
    if len(out) > MAX_FILES:
        raise UnzipError(f"파일이 너무 많습니다({len(out)}개, 최대 {MAX_FILES}개)")
    total = sum(i.file_size for i, _ in out)
    if total > MAX_TOTAL_BYTES:
        raise UnzipError(f"풀면 너무 큽니다({total // (1024 * 1024)}MB, 최대 {MAX_TOTAL_BYTES // (1024 * 1024)}MB)")
    for info, name in out:
        if info.flag_bits & 0x1:
            raise UnzipError(f"비밀번호가 걸려 있습니다({name})")
        if info.compress_size and info.file_size / info.compress_size > MAX_RATIO and info.file_size > 10 * 1024 * 1024:
            raise UnzipError(f"압축률이 비정상적으로 높습니다({name})")
    return out


def _read_all(archive: zipfile.ZipFile, depth: int) -> list[tuple[str, bytes]]:
    """zip 안의 파일을 (이름, 내용)으로 모두 읽는다. 안의 zip 은 depth 가 남아 있으면 그 안의 파일로 바꾼다."""
    files: list[tuple[str, bytes]] = []
    for info, name in _members(archive):
        data = archive.read(info)
        if is_zip_name(name) and depth < MAX_DEPTH:
            try:
                with zipfile.ZipFile(io.BytesIO(data)) as inner:
                    files.extend(_read_all(inner, depth + 1))
                continue
            except (zipfile.BadZipFile, UnzipError, RuntimeError, NotImplementedError):
                pass   # 깨졌거나 암호가 걸린 안쪽 zip 은 파일 그대로 둔다
        files.append((name, data))
    return files


def _numbered(path: Path, n: int) -> Path:
    return path if n == 0 else path.parent / f"{path.stem} ({n}){path.suffix}"


def extract_zip(zip_path: Path, safe_name, used: dict[str, int], fit_name=None) -> UnzipResult:
    """zip_path 를 그 폴더에 풀고, 다 풀면 zip 을 지운다. safe_name 은 파일 이름 정리 함수(downloader.safe_name).
    fit_name 이 있으면 Windows 경로 길이 제한에 맞춰 파일 이름을 줄인다.
    used: 이번 받기에서 쓴 파일 이름(소문자) → 횟수. 다른 첨부와 이름이 겹치면 번호를 붙이는 데 쓴다."""
    result = UnzipResult(zip_path.name)
    folder = zip_path.parent
    try:
        with zipfile.ZipFile(zip_path) as archive:
            files = _read_all(archive, 1)
    except UnzipError as e:
        result.error = str(e)
        return result
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, OSError) as e:
        msg = str(e)
        result.error = "비밀번호가 걸려 있습니다" if "encrypted" in msg.lower() or "password" in msg.lower() else f"압축 파일이 깨졌거나 읽을 수 없습니다({type(e).__name__})"
        return result
    if not files:
        result.error = "압축 안에 파일이 없습니다"
        return result

    part: Path | None = None
    try:
        for name, data in files:
            cleaned = safe_name(name, 120)
            if fit_name is not None:
                cleaned = fit_name(folder, cleaned)
            base = folder / cleaned
            n = used.get(base.name.lower(), 0)
            used[base.name.lower()] = n + 1
            target = _numbered(base, n)
            if not (target.exists() and target.read_bytes() == data):
                part = target.with_name(target.name + ".part")
                part.write_bytes(data)
                part.replace(target)
                part = None
            result.files.append(target.name)
        zip_path.unlink()
    except OSError as e:
        if part is not None:
            try:
                part.unlink(missing_ok=True)
            except OSError:
                pass
        result.error = f"압축을 푸는 중 파일을 저장하지 못했습니다({type(e).__name__})"
    return result
