"""팀 화면용 한 번에 켜기: 수집기(자체 화면 없이)와 팀 화면(front 개발 서버)을 이 창 하나에서 함께 켜고 함께 끈다.

run_with_front_windows.bat 이 이 파일을 새 창에서 실행한다.
- 이 창을 닫거나(X) Ctrl+C 를 누르면 수집기와 팀 화면이 함께 꺼진다.
- 수집기는 창이 열려 있는 동안 계속 켜져 있다(브라우저 탭을 닫거나 새로고침해도 꺼지지 않는다).
- 수집기나 팀 화면이 이미 켜져 있으면 새로 띄우지 않고 그대로 쓴다. 이때 이미 켜져 있던 것은 이 창을 닫아도 끄지 않는다.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRONT = HERE.parent / "front"
COLLECTOR_URL = "http://127.0.0.1:8765"
FRONT_URL = "http://localhost:5173"


def _up(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=2):
            return True
    except Exception:  # noqa: BLE001 - 응답이 없으면 꺼진 것으로 본다
        return False


def _stop(proc: subprocess.Popen | None) -> None:
    """프로세스와 그 자식들을 끈다(윈도우에서는 taskkill /T 로 자식까지)."""
    if proc is None or proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
    else:
        proc.terminate()


def main() -> int:
    collector = front = None
    if _up(FRONT_URL):
        print(f"팀 화면이 이미 켜져 있어 브라우저만 엽니다: {FRONT_URL}")
        webbrowser.open(FRONT_URL)
        return 0
    try:
        if _up(COLLECTOR_URL + "/api/ping"):
            print("수집기가 이미 켜져 있어 그대로 씁니다(이 창을 닫아도 그 수집기는 끄지 않습니다).")
        else:
            env = {**os.environ, "NO_BROWSER": "1", "COLLECTOR_IDLE_SECONDS": "86400"}
            collector = subprocess.Popen([sys.executable, str(HERE / "app.py")], cwd=HERE, env=env)
        # npm 대신 vite 를 node 로 바로 실행한다(npm.cmd 는 Ctrl+C 때 "일괄 작업을 끝내시겠습니까?"를 물어 창이 멈춘다)
        front = subprocess.Popen(["node", str(FRONT / "node_modules" / "vite" / "bin" / "vite.js"), "--strictPort"], cwd=FRONT)

        for _ in range(60):
            if _up(FRONT_URL):
                break
            if front.poll() is not None:
                raise RuntimeError("팀 화면(개발 서버)이 켜지지 못했습니다. 위의 오류를 확인하세요.")
            time.sleep(1)
        print(f"\n팀 화면: {FRONT_URL}   (끄려면 이 창을 닫거나 Ctrl+C)\n")
        webbrowser.open(FRONT_URL)

        while True:
            time.sleep(1)
            if front.poll() is not None:
                print("팀 화면이 꺼져서 수집기도 끕니다.")
                break
            if collector is not None and collector.poll() is not None:
                print("수집기가 꺼져서 팀 화면도 끕니다.")
                break
    except KeyboardInterrupt:
        print("\nCtrl+C: 수집기와 팀 화면을 끕니다.")
    except RuntimeError as e:
        print(e)
        input("엔터를 누르면 창을 닫습니다.")
    finally:
        _stop(front)
        _stop(collector)
    return 0


if __name__ == "__main__":
    sys.exit(main())
