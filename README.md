<h1 align="center">
  <img src="docs/images/icon.png" width="72" alt=""><br>
  제안서 분석 AI
</h1>

<p align="center">
  나라장터 공고를 찾아 우리 회사 자료와 비교하고,<br>
  들어갈지(권장 · 조건부 권장 · 비권장)와 그 근거를 보여 주는 팀 도구입니다.<br>
  최종 결정은 사람이 합니다.
</p>

## 폴더 구성

| 이름 | 내용 |
|---|---|
| [`front/`](front/README.md) | **화면.** 브라우저에서 쓰는 팀 화면 (React) |
| [`collector/`](collector/README.md) | **공고 수집기.** 나라장터 공고를 찾고 첨부파일을 내려받음 (Python) |
| [`back/`](back/README.md) | **공고 분석기.** 공고를 회사 자료와 비교해 판정과 근거를 냄 (Python 3.13) |
| `run.bat` | 처음 한 번 실행하는 설치 파일 |
| `run_console.bat` | 로그를 창에 보면서 켜기 (문제를 확인할 때) |
| `run.py` | 위 두 파일과 바로가기가 실제로 실행하는 파일 |
| `requirements.txt` | 실행기에 필요한 파이썬 패키지 |
| `docs/` | 이 문서의 그림 |

실행하면 `.run/`(로그 · 아이콘)과 바로가기 `제안서 분석 AI`가 생깁니다. 둘 다 이 컴퓨터에서만 쓰는 것이라 git에 올리지 않습니다.

## 실행 방법 (윈도우)

### 준비물

<table>
  <tr><th align="left">필요한 것</th><th align="left">어디서</th></tr>
  <tr><td>Python 3.13 이상</td><td><a href="https://www.python.org/downloads/">python.org</a>. 설치할 때 <b>Add python.exe to PATH</b>를 체크</td></tr>
  <tr><td>Node.js LTS</td><td><a href="https://nodejs.org/">nodejs.org</a></td></tr>
  <tr><td>Claude 계정</td><td>분석에 AI를 씁니다. 처음 켜면 화면에서 로그인합니다</td></tr>
  <tr><td>공공데이터포털 API 키</td><td>공고를 검색할 때만 필요합니다. <a href="collector/README.md">collector/README.md</a>의 1. 준비 참고</td></tr>
</table>

---

### 1. 처음 한 번: `run.bat` 더블클릭

필요한 패키지를 설치하고, 같은 폴더에 바로가기 **제안서 분석 AI**를 만든 뒤 바로 실행합니다.<br>
처음에는 설치 때문에 몇 분 걸릴 수 있습니다. 끝나면 이 창은 저절로 닫힙니다.

<p><img src="docs/images/1_run_bat.png" width="680" alt="run.bat 실행 창: 1/4 패키지 설치부터 4/4 실행까지"></p>

> 업데이트를 받은 뒤에도 `run.bat`을 한 번 더 실행하세요. 새로 필요한 패키지를 설치합니다.

---

### 2. 다음부터: 바로가기 더블클릭

<table>
  <tr>
    <td width="96" align="center"><img src="docs/images/icon.png" width="56" alt=""><br><sub>제안서 분석 AI</sub></td>
    <td>
      <code>run.bat</code> 옆에 생긴 바로가기를 더블클릭합니다.<br>
      바탕화면에서 켜고 싶으면 이 바로가기를 바탕화면에 <b>복사</b>해 두면 됩니다.
    </td>
  </tr>
</table>

---

### 3. 시작 창이 뜨고, 준비되면 브라우저가 열립니다

<table>
  <tr>
    <td><img src="docs/images/2_start_window.png" width="340" alt="시작 창: 공고 수집기 · 공고 분석기 준비됨, 화면 켜는 중"></td>
    <td>
      화면 가운데에 시작 창이 떠서<br>
      세 프로그램이 켜지는 상황을 보여 줍니다.<br><br>
      셋 다 <b>✓ 준비됨</b>이 되면 창이 닫히고<br>
      브라우저에 화면(<code>localhost:5173</code>)이 열립니다.<br><br>
      검은 콘솔 창은 뜨지 않습니다.
    </td>
  </tr>
</table>

---

### 4. 처음 켰을 때: 화면에서 준비 마치기

처음에는 화면이 **설정 › 준비 확인 · 내 컴퓨터 설정**으로 열립니다. 화면의 안내를 따라 네 가지를 차례로 마칩니다.

| 차례 | 할 일 |
|---|---|
| ① AI 로그인 | **Claude 로그인**을 눌러 로그인합니다 |
| ② 자료 폴더 | 회사 자료 원문이 있는 폴더를 고릅니다 (팀 공용 폴더) |
| ③ 팀 설정 | 문제가 있다고 나오면 **설정 › 팀 설정**에서 고칩니다 |
| ④ 회사 자료 기초 정리 | ①~③이 되면 저절로 시작합니다. 처음에는 시간이 걸리고, 다음부터는 바뀐 파일만 다시 읽습니다 |

공고 검색을 쓰려면 **설정 › 공고 수집**에서 나라장터 API 키를 넣습니다.

---

### 5. 끄기

<table>
  <tr>
    <th align="left" width="50%">그냥 브라우저를 닫으면 됩니다</th>
    <th align="left">바로 끄고 싶을 때</th>
  </tr>
  <tr valign="top">
    <td>
      브라우저 화면을 모두 닫고<br>
      <b>5분</b>이 지나면 저절로 꺼집니다.<br><br>
      분석 · 회사 자료 기초 정리 · 공고 검색이<br>
      도는 중이면 <b>끝난 뒤에</b> 끕니다.<br><br>
      새로고침하거나 잠깐 닫았다 여는 것은 괜찮습니다.
    </td>
    <td>
      화면 오른쪽 아래 트레이 아이콘을<br>
      오른쪽 클릭하고 <b>종료</b>를 누릅니다.<br><br>
      <img src="docs/images/3_tray_menu.png" width="200" alt="트레이 메뉴: 화면 열기, 로그 폴더 열기, 종료"><br><br>
      진행 중인 작업이 있을 때만 한 번 더 묻습니다.<br><br>
      <img src="docs/images/3_quit_confirm.png" width="300" alt="종료 확인 창: 진행 중인 작업이 있습니다, 확인 / 취소">
    </td>
  </tr>
</table>

> 트레이 아이콘이 안 보이면 작업 표시줄 오른쪽의 <kbd>^</kbd>(숨겨진 아이콘 표시)를 눌러 보세요.
> 아이콘을 왼쪽 클릭하면 화면이 다시 열립니다.

---

### 문제가 생기면

<table>
  <tr>
    <td><img src="docs/images/2_start_error.png" width="340" alt="시작 창 오류: 화면이 켜지지 못하고 꺼졌습니다"></td>
    <td>
      켜지 못하면 시작 창에 이유가 나옵니다.<br><br>
      <b>로그 폴더 열기</b>로 로그 파일을 확인합니다.<br>
      로그는 <code>.run/logs/</code>에 남습니다.<br><br>
      로그를 창에서 보면서 켜려면 <code>run_console.bat</code>을 씁니다.<br>
      그 창을 닫거나 <kbd>Ctrl</kbd>+<kbd>C</kbd>를 누르면 모두 꺼집니다.
    </td>
  </tr>
</table>

<details>
<summary><b>자주 나오는 경우</b></summary>
<br>

| 상황 | 해결 |
|---|---|
| `run.bat`이 "Python is not installed"라고 함 | Python 3.13 이상을 설치하고, 설치할 때 **Add python.exe to PATH**를 체크합니다 |
| "켤 수 없습니다 … Node.js 가 없습니다" 알림 | Node.js LTS를 설치하고 `run.bat`을 다시 실행합니다 |
| 바로가기를 눌러도 시작 창이 안 뜨고 브라우저만 열림 | 이미 켜져 있는 것입니다. 열린 화면을 그대로 쓰면 됩니다 |
| 포트를 다른 프로그램이 쓰고 있다고 함 | 예전 방식으로 켠 수집기 등이 남아 있는 경우입니다. 그 프로그램을 끄고 다시 켭니다 |

</details>

<details>
<summary><b>개발할 때: 세 프로그램을 따로 켜기</b></summary>
<br>

1. 공고 수집기: `collector/`에서 `python app.py` (http://127.0.0.1:8766). [collector/README.md](collector/README.md)
2. 공고 분석기: `back/`에서 `python -m bidkit serve` (http://127.0.0.1:8765). [back/README.md](back/README.md)
3. 화면: `front/`에서 `npm install` 뒤 `npm run dev` (http://localhost:5173). [front/README.md](front/README.md)

</details>
