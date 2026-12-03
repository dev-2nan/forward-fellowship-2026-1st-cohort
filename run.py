"""제안서 분석 AI 켜기: 공고 수집기 · 공고 분석기 · 화면을 함께 켜고 함께 끈다.

실행 방법 세 가지 (모두 이 파일):
- run.bat (처음 한 번, 업데이트 뒤): python run.py --setup
  패키지를 설치하고, 이 폴더에 바로가기 "제안서 분석 AI"를 만들고, 그 바로가기를 실행한 뒤 창을 닫는다.
- 바로가기 "제안서 분석 AI": pythonw run.py --tray
  콘솔 창 없이 켠다. 켜는 동안 화면 가운데에 시작 창으로 진행 상황을 보여 주고, 준비되면 그 창을 닫고 브라우저를 연다.
  브라우저 화면이 모두 닫히고 5분이 지나면 스스로 끈다(분석 · 기초 정리 · 공고 검색이 도는 중이면 끝난 뒤).
  오른쪽 아래 트레이 아이콘으로 화면을 다시 열거나 바로 끌 수 있다. 프로그램 로그는 .run/logs/ 에 남는다.
- run_console.bat: python run.py
  이 창에 로그가 보이는 실행 (문제를 확인할 때). 창을 닫거나 Ctrl+C 를 누르면 모두 끈다.

공통:
- 셋이 다 준비되면 브라우저에 http://localhost:5173 을 연다.
- 이미 켜져 있는 프로그램은 새로 띄우지 않고 그대로 쓰고, 끌 때도 그것은 끄지 않는다.
- 여기서 켠 수집기는 스스로 꺼지지 않는다(수집기 자체의 자동 꺼짐은 막고, 끌지는 이 파일이 정한다).
  화면은 열려 있는 동안 30초마다 수집기에 신호(heartbeat)를 보내고, 수집기는 /api/ping 의 idle_seconds 로
  마지막 신호 뒤 지난 시간을 알려 줄 뿐이다.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

APP_NAME = "제안서 분석 AI"
ROOT = Path(__file__).resolve().parent
APP_URL = "http://localhost:5173"
COLLECTOR_URL = "http://127.0.0.1:8766"
BACK_URL = "http://127.0.0.1:8765"
WAIT_SECONDS = 120
IDLE_LIMIT_SECONDS = 300                # 화면이 모두 닫히고 이만큼 지나면 끈다
BUSY_LIMIT_SECONDS = 3600               # 화면 없이 '진행 중'이 이만큼 이어지면 그래도 끈다 (멈춘 채 남은 '실행 중' 기록 대비)
CHECK_SECONDS = 15
RUN_DIR = ROOT / ".run"                 # 이 컴퓨터에서만 쓰는 것: 로그, 아이콘 (git에 올리지 않음)
LOG_DIR = RUN_DIR / "logs"
ICON_FILE = RUN_DIR / "app.ico"
SHORTCUT = ROOT / f"{APP_NAME}.lnk"
CREATE_NO_WINDOW = 0x08000000           # 윈도우: 자식 프로그램의 콘솔 창을 띄우지 않음


def get_json(url: str) -> dict | list | None:
    """주소의 JSON (응답이 없거나 JSON이 아니면 None: 꺼진 것으로 본다)."""
    try:
        with urllib.request.urlopen(url, timeout=2) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception:  # noqa: BLE001
        return None


def port_open(port: int) -> bool:
    """이 컴퓨터의 포트에 무엇이 떠 있는지 빨리 본다.
    윈도우는 닫힌 포트에 연결하면 거절까지 2초쯤 걸리므로, 짧게 기다리고 안 되면 닫힌 것으로 본다."""
    for family, kind, protocol, _, address in socket.getaddrinfo("localhost", port, type=socket.SOCK_STREAM):
        with socket.socket(family, kind, protocol) as connection:
            connection.settimeout(0.1)   # 이 컴퓨터 안이라 열린 포트는 바로 응답한다
            if connection.connect_ex(address) == 0:
                return True
    return False


def with_subject(name: str) -> str:
    """이름에 맞는 주격 조사를 붙인다 (화면이 / 공고 수집기가). 괄호 설명은 앞 낱말로 본다."""
    last = name.split("(")[0].rstrip()[-1]
    if "가" <= last <= "힣" and (ord(last) - ord("가")) % 28:
        return name + "이"
    return name + "가"


def get_ok(url: str) -> bool:
    """주소가 응답하는지."""
    try:
        with urllib.request.urlopen(url, timeout=2):
            return True
    except Exception:  # noqa: BLE001
        return False


def console_python() -> str:
    """서버를 켤 파이썬. 트레이(pythonw)에서도 python.exe를 쓴다.
    pythonw로 켠 서버가 claude 같은 콘솔 프로그램을 부르면 그때마다 검은 창이 뜨기 때문이다."""
    python = Path(sys.executable).with_name("python.exe")
    return str(python) if python.exists() else sys.executable


@dataclass
class Service:
    name: str          # 사람에게 보여 줄 이름
    key: str           # 로그 파일 이름
    port: int
    command: list[str]
    folder: Path
    env: dict = field(default_factory=dict)
    process: subprocess.Popen | None = None
    log: object = None
    state: str = "확인 중"   # 시작 창에 보일 상태: 확인 중 / 켜는 중 / 준비됨 / 이미 켜져 있음

    def up(self) -> bool:
        """이 프로그램이 이미 응답하는지."""
        if not port_open(self.port):
            return False
        if self.key == "collector":
            answer = get_json(f"http://127.0.0.1:{self.port}/api/ping")
            return isinstance(answer, dict) and answer.get("app") == "narajangteo-collector"
        if self.key == "back":
            answer = get_json(f"http://127.0.0.1:{self.port}/openapi.json")
            return isinstance(answer, dict) and "openapi" in answer
        return get_ok(APP_URL + "/")

    def other_on_port(self) -> str | None:
        """이 포트를 다른 프로그램이 쓰고 있으면 무엇인지 (예: 예전 수집기가 8765를 쓰는 경우)."""
        if not port_open(self.port):
            return None
        answer = get_json(f"http://127.0.0.1:{self.port}/api/ping")
        if isinstance(answer, dict) and answer.get("app") == "narajangteo-collector" and self.key != "collector":
            return "예전 수집기(8765번을 쓰던 버전)"
        return None

    def start(self, hidden: bool) -> None:
        """켠다. hidden이면 창 없이 켜고 출력은 로그 파일로 보낸다."""
        env = {**os.environ, **self.env}
        if not hidden:
            self.process = subprocess.Popen(self.command, cwd=self.folder, env=env)
            return
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        self.log = open(LOG_DIR / f"{self.key}.log", "w", encoding="utf-8")  # noqa: SIM115 - 끌 때 닫는다
        self.process = subprocess.Popen(self.command, cwd=self.folder, env={**env, "PYTHONUTF8": "1"},
                                        stdout=self.log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                        creationflags=CREATE_NO_WINDOW)

    def stop(self) -> None:
        """여기서 켠 것만 끈다 (자식 프로그램까지)."""
        if self.process is not None and self.process.poll() is None:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(self.process.pid), "/T", "/F"], capture_output=True,
                               creationflags=CREATE_NO_WINDOW)
            else:
                self.process.terminate()
        if self.log is not None:
            self.log.close()
            self.log = None


def services() -> list[Service]:
    """켤 프로그램 셋."""
    python = console_python()
    vite = ROOT / "front" / "node_modules" / "vite" / "bin" / "vite.js"
    return [
        # COLLECTOR_IDLE_SECONDS: 여기서 켠 동안은 수집기가 스스로 꺼지지 않게 한다
        Service("공고 수집기", "collector", 8766, [python, str(ROOT / "collector" / "app.py")], ROOT / "collector",
                {"COLLECTOR_IDLE_SECONDS": "86400"}),
        Service("공고 분석기", "back", 8765, [python, "-m", "bidkit", "serve"], ROOT / "back"),
        # npm 대신 vite를 node로 바로 실행한다 (npm.cmd는 Ctrl+C 때 "일괄 작업을 끝내시겠습니까?"를 물어 창이 멈춘다)
        Service("화면", "front", 5173, [shutil.which("node") or "node", str(vite), "--strictPort"], ROOT / "front"),
    ]


def check_requirements() -> list[str]:
    """켤 수 없는 이유들 (없으면 빈 목록)."""
    problems = []
    if sys.version_info < (3, 13):
        problems.append(f"공고 분석기는 파이썬 3.13 이상이 필요합니다(지금 {sys.version.split()[0]}). "
                        "python.org 에서 3.13 이상을 설치하세요.")
    if not shutil.which("node"):
        problems.append("Node.js 가 없습니다. nodejs.org 에서 LTS 버전을 설치하세요.")
    if not (ROOT / "front" / "node_modules" / "vite").exists():
        problems.append("화면 패키지가 없습니다. run.bat 을 실행하세요(자동으로 설치합니다).")
    return problems


class Cancelled(Exception):
    """사람이 시작 창을 닫아 켜기를 그만둠."""


def bring_up(running: list[Service], say: Callable[[str], None], hidden: bool,
             cancel: threading.Event | None = None) -> None:
    """꺼진 것만 켜고 모두 준비될 때까지 기다린다. 안 되면 RuntimeError, cancel이 켜지면 Cancelled."""
    cancel = cancel or threading.Event()
    for service in running:
        if cancel.is_set():
            raise Cancelled
        if port_open(service.port):   # 포트에 무엇이 떠 있으면: 이 프로그램이면 그대로 쓰고, 다른 것이면 알린다
            if service.up():
                service.state = "이미 켜져 있음"
                say(f"[그대로 씀] {service.name} (이미 켜져 있음, 끌 때도 끄지 않음)")
                continue
            other = service.other_on_port()
            if other:
                raise RuntimeError(f"{with_subject(service.name)} 쓸 {service.port}번을 {with_subject(other)} 쓰고 있습니다. "
                                   "그 프로그램을 끈 뒤 다시 실행하세요.")
        if cancel.is_set():   # 위의 확인 동안 창이 닫혔으면 새로 켜지 않는다
            raise Cancelled
        service.state = "켜는 중"
        say(f"[켜는 중] {service.name} (포트 {service.port})")
        service.start(hidden)

    deadline = time.time() + WAIT_SECONDS
    waiting = [service for service in running if service.process is not None]
    while waiting:
        if cancel.is_set():
            raise Cancelled
        for service in list(waiting):
            if service.up():
                service.state = "준비됨"
                say(f"[준비됨] {service.name}")
                waiting.remove(service)
            elif service.process.poll() is not None:
                service.state = "켜지지 못함"
                where = f"\n자세한 내용은 로그 폴더의 {service.key}.log 를 보세요." if hidden else " 위의 오류 메시지를 확인하세요."
                raise RuntimeError(f"{with_subject(service.name)} 켜지지 못하고 꺼졌습니다.{where}")
        if waiting and time.time() > deadline:
            raise RuntimeError(f"{WAIT_SECONDS}초 안에 준비되지 않았습니다: " + ", ".join(s.name for s in waiting))
        time.sleep(1)


def stopped_one(running: list[Service]) -> Service | None:
    """여기서 켰는데 꺼져 버린 프로그램."""
    return next((service for service in running if service.process is not None and service.process.poll() is not None),
                None)


def stop_all(running: list[Service]) -> None:
    """여기서 켠 것을 모두 끈다."""
    for service in running:
        service.stop()


# ---------------------------------------------------------------- 콘솔 실행 (run_console.bat)

def console() -> int:
    """이 창에 로그를 보이며 켠다."""
    problems = check_requirements()
    if problems:
        print("켤 수 없습니다:\n" + "\n".join(f"  - {problem}" for problem in problems))
        input("\n엔터를 누르면 창을 닫습니다.")
        return 1
    running = services()
    try:
        bring_up(running, print, hidden=False)
        print(f"\n준비 완료. 화면: {APP_URL}\n끄려면 이 창을 닫거나 Ctrl+C 를 누르세요(여기서 켠 프로그램이 모두 꺼집니다).\n")
        webbrowser.open(APP_URL)
        while True:
            time.sleep(1)
            gone = stopped_one(running)
            if gone:
                raise RuntimeError(f"{with_subject(gone.name)} 꺼졌습니다. 나머지도 끕니다.")
    except KeyboardInterrupt:
        print("\nCtrl+C: 여기서 켠 프로그램을 모두 끕니다.")
    except RuntimeError as error:
        print(f"\n[문제] {error}")
        stop_all(running)
        input("엔터를 누르면 창을 닫습니다.")
        return 1
    finally:
        stop_all(running)
    return 0


# ---------------------------------------------------------------- 아이콘 · 바로가기 · 설치 (run.bat)

def draw_icon(size: int):
    """회사 로고가 아닌 일반 아이콘: 짙은 남색 바탕에 흰 문서와 파랑 돋보기."""
    from PIL import Image, ImageDraw

    scale = size / 64
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    def box(left, top, right, bottom):
        return [round(left * scale), round(top * scale), round(right * scale), round(bottom * scale)]

    draw.rounded_rectangle(box(2, 2, 62, 62), radius=round(10 * scale), fill="#12284a")
    draw.rounded_rectangle(box(15, 11, 42, 49), radius=round(3 * scale), fill="#ffffff")
    for y in (20, 27, 34):
        draw.rectangle(box(20, y, 37, y + 2.5), fill="#9ca7b7")
    draw.ellipse(box(31, 30, 51, 50), outline="#2160c4", width=max(1, round(4 * scale)), fill="#eaf1fc")
    draw.line(box(47, 46, 56, 55), fill="#2160c4", width=max(1, round(5 * scale)))
    return image


def make_icon() -> None:
    """바로가기용 아이콘 파일."""
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    draw_icon(256).save(ICON_FILE, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])


def make_shortcut() -> None:
    """이 폴더에 바로가기 "제안서 분석 AI"를 만든다 (창 없는 파이썬으로 run.py --tray)."""
    windowless = Path(sys.executable).with_name("pythonw.exe")
    script = ("$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:LNK); $s.TargetPath = $env:TARGET; "
              "$s.Arguments = $env:ARGS; $s.WorkingDirectory = $env:WD; $s.IconLocation = $env:ICON; "
              "$s.Description = $env:DESC; $s.Save()")
    env = {**os.environ, "LNK": str(SHORTCUT), "TARGET": str(windowless), "ARGS": f'"{ROOT / "run.py"}" --tray',
           "WD": str(ROOT), "ICON": str(ICON_FILE), "DESC": f"{APP_NAME} 켜기 (트레이 아이콘으로 열고 끔)"}
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script], env=env, check=True,
                   capture_output=True)


def setup() -> int:
    """패키지 설치 → 바로가기 만들기 → 바로가기 실행."""
    def fail(message: str) -> int:
        print(f"\n[문제] {message}")
        input("엔터를 누르면 창을 닫습니다.")
        return 1

    print(f"{APP_NAME} 준비\n")
    print("[1/4] 파이썬 패키지 확인 · 설치 (처음에는 몇 분 걸릴 수 있습니다)")
    install = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check",
                              "-r", str(ROOT / "requirements.txt"), "-r", str(ROOT / "collector" / "requirements.txt"),
                              "-r", str(ROOT / "back" / "requirements.txt")])
    if install.returncode != 0:
        return fail("패키지 설치에 실패했습니다. 인터넷 연결과 파이썬 3.13 이상 설치를 확인하세요.")

    print("[2/4] 화면 패키지 확인")
    if not (ROOT / "front" / "node_modules").exists():
        npm = shutil.which("npm")
        if not npm:
            return fail("Node.js 가 없습니다. nodejs.org 에서 LTS 버전을 설치한 뒤 다시 실행하세요.")
        print("      처음이라 설치합니다 (몇 분 걸릴 수 있습니다)")
        if subprocess.run([npm, "install", "--no-audit", "--no-fund"], cwd=ROOT / "front").returncode != 0:
            return fail("화면 패키지 설치에 실패했습니다. 인터넷 연결을 확인하세요.")
    problems = check_requirements()
    if problems:
        return fail("켤 수 없습니다:\n" + "\n".join(f"  - {problem}" for problem in problems))

    print(f"[3/4] 바로가기 만들기: {SHORTCUT.name}")
    try:
        make_icon()
        make_shortcut()
    except Exception as error:  # noqa: BLE001
        return fail(f"바로가기를 만들지 못했습니다: {error}")

    print(f"[4/4] {APP_NAME} 실행")
    os.startfile(SHORTCUT)  # noqa: S606 - 방금 만든 바로가기
    print("\n화면 가운데에 시작 창이 뜨고, 준비되면 브라우저가 열립니다.")
    print(f"다음부터는 이 폴더의 \"{APP_NAME}\" 바로가기를 더블클릭하세요. 이 창은 잠시 뒤 닫힙니다.")
    time.sleep(5)
    return 0


# ---------------------------------------------------------------- 트레이 실행 (바로가기)

MB_ICONERROR, MB_TOPMOST, MB_SETFOREGROUND = 0x10, 0x40000, 0x10000


def message_box(text: str, flags: int) -> int:
    """윈도우 기본 알림 창 (맨 앞에). 단추가 하나뿐인 오류 알림에만 쓴다."""
    import ctypes

    return ctypes.windll.user32.MessageBoxW(0, text, APP_NAME, flags | MB_TOPMOST | MB_SETFOREGROUND)


def already_in_tray() -> bool:
    """이 컴퓨터에서 트레이 실행이 이미 떠 있는지 (이름 붙은 뮤텍스로 하나만)."""
    import ctypes

    global TRAY_MUTEX
    TRAY_MUTEX = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\ProposalAnalysisAI.tray")
    return ctypes.windll.kernel32.GetLastError() == 183   # ERROR_ALREADY_EXISTS


TRAY_MUTEX = None


def screen_idle_seconds() -> int | None:
    """브라우저 화면이 마지막 신호를 보낸 뒤 지난 초 (수집기가 알려 줌). 모르면 None: 끄지 않는다."""
    answer = get_json(COLLECTOR_URL + "/api/ping")
    if isinstance(answer, dict) and isinstance(answer.get("idle_seconds"), int):
        return answer["idle_seconds"]
    return None


def work_in_progress() -> list[str]:
    """끄면 멈출 작업들 (없으면 빈 목록). 응답하지 않는 프로그램은 작업이 없는 것으로 본다."""
    found = []
    records = get_json(BACK_URL + "/records")
    if isinstance(records, list):
        count = sum(1 for record in records if isinstance(record, dict) and record.get("status") in ("대기", "실행 중"))
        if count:
            found.append(f"분석 {count}건")
    environment = get_json(BACK_URL + "/environment")
    if isinstance(environment, dict) and (environment.get("job") or {}).get("state") == "running":
        found.append("회사 자료 기초 정리")
    collector = get_json(COLLECTOR_URL + "/api/ping")
    if isinstance(collector, dict) and collector.get("busy"):
        found.append("공고 검색 · 내려받기")
    return found


FONT = "Malgun Gothic"


def new_window():
    """이 실행기의 작은 창 (맨 앞, 크기 고정, 앱 아이콘)."""
    import tkinter as tk

    try:   # 화면 배율(125% 등)에서 글자가 흐리지 않게
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:  # noqa: BLE001
        pass
    window = tk.Tk()
    window.title(APP_NAME)
    window.resizable(False, False)
    window.attributes("-topmost", True)
    if ICON_FILE.exists():
        window.iconbitmap(str(ICON_FILE))
    return window


def put_in_middle(window) -> None:
    """창을 화면 가운데(조금 위)에 둔다."""
    window.update_idletasks()
    width, height = window.winfo_reqwidth(), window.winfo_reqheight()
    window.geometry(f"+{(window.winfo_screenwidth() - width) // 2}+{(window.winfo_screenheight() - height) // 3}")


def ask_to_quit(text: str) -> bool:
    """확인 · 취소 창. 윈도우 기본 창은 단추 글자가 컴퓨터 언어를 따라 영어(OK / Cancel)로 나올 수 있어 직접 그린다."""
    import tkinter as tk

    answer = {"quit": False}
    window = new_window()

    def agree(event=None) -> None:
        answer["quit"] = True
        window.destroy()

    body = tk.Frame(window, padx=28, pady=22)
    body.pack()
    tk.Label(body, text=text, font=(FONT, 10), anchor="w", justify="left").pack(fill="x")
    buttons = tk.Frame(body)
    buttons.pack(fill="x", pady=(20, 0))
    tk.Button(buttons, text="취소", width=10, command=window.destroy).pack(side="right")
    tk.Button(buttons, text="확인", width=10, command=agree).pack(side="right", padx=6)
    window.bind("<Return>", agree)
    window.bind("<Escape>", lambda event: window.destroy())
    put_in_middle(window)
    window.focus_force()
    window.mainloop()
    return answer["quit"]


def start_with_window(running: list[Service]) -> str | None:
    """화면 가운데 시작 창에 진행 상황을 보이며 켠다. 다 켜지면 창을 닫고 None, 안 되면 이유(창을 닫으면 "")."""
    import tkinter as tk
    from tkinter import ttk

    cancel = threading.Event()
    outcome: dict[str, str | None] = {}

    def work() -> None:
        try:
            bring_up(running, lambda message: None, hidden=True, cancel=cancel)
            outcome["result"] = None
        except Cancelled:
            outcome["result"] = ""
        except Exception as error:  # noqa: BLE001 - 무엇이든 창에 보여 준다
            outcome["result"] = str(error)

    window = new_window()
    body = tk.Frame(window, padx=28, pady=22)
    body.pack()
    heading = tk.Label(body, text=f"{APP_NAME}를 켜는 중입니다", font=(FONT, 13, "bold"), anchor="w")
    heading.pack(fill="x")
    note = tk.Label(body, text="1분쯤 걸릴 수 있습니다.\n준비되면 이 창이 닫히고 브라우저가 열립니다.",
                    font=(FONT, 9), fg="#5d6a80", anchor="w", justify="left")
    note.pack(fill="x", pady=(4, 14))
    rows = {}
    for service in running:
        row = tk.Frame(body)
        row.pack(fill="x", pady=2)
        tk.Label(row, text=service.name, font=(FONT, 10), width=12, anchor="w").pack(side="left")
        rows[service.key] = tk.Label(row, text=service.state, font=(FONT, 10), fg="#5d6a80", anchor="w")
        rows[service.key].pack(side="left")
    bar = ttk.Progressbar(body, mode="indeterminate", length=380)
    bar.pack(fill="x", pady=(14, 0))
    bar.start(12)
    buttons = tk.Frame(body)

    def close() -> None:
        cancel.set()
        window.destroy()

    window.protocol("WM_DELETE_WINDOW", close)
    put_in_middle(window)

    def show_error(message: str) -> None:
        bar.stop()
        bar.pack_forget()
        heading.config(text="켜지 못했습니다", fg="#b42318")
        note.config(text=message, fg="#162033", wraplength=400)
        buttons.pack(fill="x", pady=(16, 0))
        tk.Button(buttons, text="닫기", width=10, command=window.destroy).pack(side="right")
        tk.Button(buttons, text="로그 폴더 열기", command=lambda: os.startfile(LOG_DIR)).pack(side="right", padx=6)  # noqa: S606
        window.attributes("-topmost", False)

    def poll() -> None:
        for service in running:
            done = service.state in ("준비됨", "이미 켜져 있음")
            failed = service.state == "켜지지 못함"
            mark, color = ("✓ ", "#184a9b") if done else ("✕ ", "#b42318") if failed else ("… ", "#5d6a80")
            rows[service.key].config(text=mark + service.state, fg=color)
        if "result" not in outcome:
            window.after(300, poll)
        elif outcome["result"] is None:
            window.after(400, window.destroy)
        elif outcome["result"]:
            show_error(outcome["result"])

    worker = threading.Thread(target=work, daemon=True)
    worker.start()
    window.after(100, poll)
    window.mainloop()
    cancel.set()
    worker.join(timeout=15)   # 켜던 중이면 멈출 때까지 기다린다 (그 뒤에 끄는 쪽이 모두 끌 수 있게)
    return outcome.get("result", "")


def tray() -> int:
    """시작 창으로 켜고, 트레이 아이콘을 두고, 화면이 모두 닫히면 스스로 끈다."""
    if already_in_tray():
        webbrowser.open(APP_URL)
        return 0
    problems = check_requirements()
    if problems:
        message_box("켤 수 없습니다.\n\n" + "\n".join(f"- {problem}" for problem in problems), MB_ICONERROR)
        return 1
    running = services()
    if all(service.up() for service in running):   # 다른 곳에서 이미 다 켜 둠: 화면만 연다
        webbrowser.open(APP_URL)
        return 0

    try:
        failure = start_with_window(running)
    except BaseException:
        stop_all(running)
        raise
    if failure is not None:   # 켜지 못했거나 사람이 시작 창을 닫음
        stop_all(running)
        return 1
    webbrowser.open(APP_URL)

    import pystray

    quitting = threading.Event()
    asking = threading.Lock()

    def open_app(icon=None, item=None) -> None:
        webbrowser.open(APP_URL)

    def open_logs(icon=None, item=None) -> None:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        os.startfile(LOG_DIR)  # noqa: S606

    def quit_app(icon, item=None) -> None:
        """메뉴 처리 스레드를 막지 않도록 확인은 따로 한다 (막으면 확인 창 단추가 먹지 않는다)."""
        if asking.locked():   # 확인 창이 이미 떠 있음
            return
        threading.Thread(target=confirm_quit, args=(icon,), daemon=True).start()

    def confirm_quit(icon) -> None:
        with asking:
            busy = work_in_progress()
            if busy:   # 진행 중인 작업이 있을 때만 묻는다
                if not ask_to_quit(f"진행 중인 작업이 있습니다: {', '.join(busy)}\n끄면 멈춥니다. 끌까요?"):
                    return
        shut_down(icon)

    def shut_down(icon, notice: str = "") -> None:
        if quitting.is_set():
            return
        quitting.set()
        stop_all(running)
        if notice:
            icon.notify(notice, APP_NAME)
            time.sleep(4)   # 알림이 보일 틈
        icon.stop()

    def watch(icon) -> None:
        """여기서 켠 프로그램이 꺼지지 않는지, 화면이 모두 닫혔는지 지켜본다 (트레이 아이콘과 따로 도는 스레드)."""
        icon.visible = True
        busy_since = None
        try:
            while not quitting.wait(CHECK_SECONDS):
                gone = stopped_one(running)
                if gone:
                    raise RuntimeError(f"{with_subject(gone.name)} 꺼졌습니다. 나머지도 끕니다.\n\n"
                                       f"자세한 내용은 로그 폴더({LOG_DIR})의 {gone.key}.log 를 보세요.")
                idle = screen_idle_seconds()
                if idle is None or idle < IDLE_LIMIT_SECONDS:
                    busy_since = None
                    icon.title = f"{APP_NAME} · 실행 중"
                    continue
                busy = work_in_progress()
                if busy:
                    busy_since = busy_since or time.time()
                    if time.time() - busy_since < BUSY_LIMIT_SECONDS:
                        icon.title = f"{APP_NAME} · 화면 없음, {', '.join(busy)} 끝나면 꺼짐"
                        continue
                shut_down(icon, f"브라우저 화면이 {IDLE_LIMIT_SECONDS // 60}분 넘게 닫혀 있어 {APP_NAME}를 껐습니다. "
                                "다시 쓰려면 바로가기를 누르세요.")
        except Exception as error:  # noqa: BLE001 - 무엇이든 사람에게 알리고 끈다
            if quitting.is_set():
                return
            quitting.set()
            stop_all(running)
            message_box(f"{error}", MB_ICONERROR)
            icon.stop()

    menu = pystray.Menu(
        pystray.MenuItem("화면 열기", open_app, default=True),
        pystray.MenuItem("로그 폴더 열기", open_logs),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("종료", quit_app),
    )
    icon = pystray.Icon("proposal-analysis-ai", draw_icon(64), f"{APP_NAME} · 실행 중", menu)
    try:
        icon.run(setup=watch)
    finally:
        stop_all(running)
    return 0


def run_tray() -> int:
    """트레이 실행. pythonw에는 콘솔이 없으므로 예상 못 한 오류는 파일과 메시지 창으로 알린다."""
    try:
        return tray()
    except Exception:  # noqa: BLE001
        RUN_DIR.mkdir(parents=True, exist_ok=True)
        (RUN_DIR / "tray_error.log").write_text(traceback.format_exc(), encoding="utf-8")
        message_box(f"켜는 중에 문제가 생겼습니다.\n\n{RUN_DIR / 'tray_error.log'}", MB_ICONERROR)
        return 1


if __name__ == "__main__":
    if "--setup" in sys.argv:
        sys.exit(setup())
    if "--tray" in sys.argv:
        sys.exit(run_tray())
    sys.exit(console())
