"""팀 도구 한 번에 켜기: 수집기 · 분석 백엔드 · 화면을 이 창 하나에서 함께 켜고 함께 끈다.

run_team_windows.bat 이 이 파일을 새 창("team screen")에서 실행한다. 직접 실행해도 된다: python run_team.py
- 셋이 다 준비되면 브라우저에 http://localhost:5173 을 연다.
- 이 창을 닫거나(X) Ctrl+C 를 누르면 이 창이 켠 프로그램을 모두 끈다.
- 이미 켜져 있는 프로그램은 새로 띄우지 않고 그대로 쓴다. 그것은 이 창을 닫아도 끄지 않는다.
- 이 창이 켠 수집기는 창이 열려 있는 동안 계속 켜져 있다(화면이 없을 때의 5분 자동 꺼짐을 쓰지 않는다).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP_URL = "http://localhost:5173"
WAIT_SECONDS = 120


def _get_json(url: str) -> dict | None:
    try:
        with urllib.request.urlopen(url, timeout=2) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:  # noqa: BLE001 - 응답이 없거나 JSON 이 아니면 꺼진 것으로 본다
        return None


def _get_ok(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=2):
            return True
    except Exception:  # noqa: BLE001
        return False


@dataclass
class Service:
    name: str          # 창에 보여 줄 이름
    port: int
    cmd: list[str]
    cwd: Path
    env: dict = field(default_factory=dict)
    proc: subprocess.Popen | None = None

    def up(self) -> bool:
        if self.name == "수집기":
            d = _get_json(f"http://127.0.0.1:{self.port}/api/ping")
            return bool(d and d.get("app") == "narajangteo-collector")
        if self.name == "분석 백엔드":
            d = _get_json(f"http://127.0.0.1:{self.port}/openapi.json")
            return bool(d and "openapi" in d)
        return _get_ok(APP_URL + "/")

    def other_on_port(self) -> str | None:
        """이 포트를 다른 프로그램이 쓰고 있으면 무엇인지(예: 예전 수집기가 8765 를 쓰는 경우)."""
        d = _get_json(f"http://127.0.0.1:{self.port}/api/ping")
        if d and d.get("app") == "narajangteo-collector" and self.name != "수집기":
            return "예전 수집기(8765번을 쓰던 버전)"
        return None

    def start(self) -> None:
        self.proc = subprocess.Popen(self.cmd, cwd=self.cwd, env={**os.environ, **self.env})

    def stop(self) -> None:
        if self.proc is None or self.proc.poll() is not None:
            return
        if os.name == "nt":   # 자식 프로세스까지 끈다
            subprocess.run(["taskkill", "/PID", str(self.proc.pid), "/T", "/F"], capture_output=True)
        else:
            self.proc.terminate()


def services() -> list[Service]:
    py = sys.executable
    vite = ROOT / "front" / "node_modules" / "vite" / "bin" / "vite.js"
    return [
        # COLLECTOR_IDLE_SECONDS: 이 창이 열려 있는 동안은 수집기가 스스로 꺼지지 않게 한다
        Service("수집기", 8766, [py, str(ROOT / "collector" / "app.py")], ROOT / "collector", {"COLLECTOR_IDLE_SECONDS": "86400"}),
        Service("분석 백엔드", 8765, [py, "-m", "bidkit", "serve"], ROOT / "back"),
        # npm 대신 vite 를 node 로 바로 실행한다(npm.cmd 는 Ctrl+C 때 "일괄 작업을 끝내시겠습니까?"를 물어 창이 멈춘다)
        Service("화면", 5173, ["node", str(vite), "--strictPort"], ROOT / "front"),
    ]


def check_requirements() -> list[str]:
    problems = []
    if sys.version_info < (3, 13):
        problems.append(f"분석 백엔드는 파이썬 3.13 이상이 필요합니다(지금 {sys.version.split()[0]}). python.org 에서 3.13 이상을 설치하세요.")
    if not (ROOT / "front" / "node_modules" / "vite").exists():
        problems.append("화면 패키지가 없습니다. front 폴더에서 npm install 을 실행하세요(run_team_windows.bat 은 자동으로 합니다).")
    try:
        subprocess.run(["node", "--version"], capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        problems.append("Node.js 가 없습니다. nodejs.org 에서 LTS 버전을 설치하세요.")
    return problems


def main() -> int:
    problems = check_requirements()
    if problems:
        print("켤 수 없습니다:\n" + "\n".join(f"  - {p}" for p in problems))
        input("\n엔터를 누르면 창을 닫습니다.")
        return 1

    svcs = services()
    try:
        for s in svcs:
            if s.up():
                print(f"[그대로 씀] {s.name} (이미 켜져 있음, 이 창을 닫아도 끄지 않음)")
                continue
            other = s.other_on_port()
            if other:
                raise RuntimeError(f"{s.name}이(가) 쓸 {s.port}번을 {other}이(가) 쓰고 있습니다. 그 프로그램을 끈 뒤 다시 실행하세요.")
            print(f"[켜는 중] {s.name} (포트 {s.port})")
            s.start()

        deadline = time.time() + WAIT_SECONDS
        waiting = [s for s in svcs if s.proc is not None]
        while waiting:
            for s in list(waiting):
                if s.up():
                    print(f"[준비됨] {s.name}")
                    waiting.remove(s)
                elif s.proc.poll() is not None:
                    raise RuntimeError(f"{s.name}이(가) 켜지지 못하고 꺼졌습니다. 위의 오류 메시지를 확인하세요.")
            if waiting and time.time() > deadline:
                raise RuntimeError(f"{WAIT_SECONDS}초 안에 준비되지 않았습니다: " + ", ".join(s.name for s in waiting))
            time.sleep(1)

        print(f"\n준비 완료. 화면: {APP_URL}\n끄려면 이 창을 닫거나 Ctrl+C 를 누르세요(이 창이 켠 프로그램이 모두 꺼집니다).\n")
        webbrowser.open(APP_URL)

        while True:
            time.sleep(1)
            for s in svcs:
                if s.proc is not None and s.proc.poll() is not None:
                    raise RuntimeError(f"{s.name}이(가) 꺼졌습니다. 나머지도 끕니다.")
    except KeyboardInterrupt:
        print("\nCtrl+C: 이 창이 켠 프로그램을 모두 끕니다.")
    except RuntimeError as e:
        print(f"\n[문제] {e}")
        for s in svcs:
            s.stop()
        input("엔터를 누르면 창을 닫습니다.")
        return 1
    finally:
        for s in svcs:
            s.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
