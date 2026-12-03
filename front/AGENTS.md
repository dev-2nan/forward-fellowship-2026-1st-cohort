# front 작업 지침

이 폴더는 정부사업 공고 추적 업무 도구의 화면이다. **디자인 시스템과 1~5단계 화면**이 있다.
1·2단계(공고 탐색·선택)는 **수집기**(`../collector/`, Flask, 127.0.0.1:8766)를 백엔드로 부른다(`src/data/api.ts`, 개발 서버 프록시 `/collector`).
3~5단계(업로드, 처리 중 · 판정 근거 · 최종 판정, 보고서)는 **분석 백엔드**(`../back/` bidkit, FastAPI, 127.0.0.1:8765)를 부른다(`src/data/back/`, 개발 서버 프록시 `/back`).
5단계 보고서도 같은 보고서와 사람의 최종 판정을 쓴다. 분석한 기록이 없으면(스토리, 바로 연 화면) `src/data/mock/judgment.ts`의 예시 보고서를 "예시"라고 밝히고 쓴다. 백엔드의 요청 · 응답과 화면에 붙이는 방법은 `../back/handover/README.md`가 정본이다.

## 화면과 경로

경로는 라이브러리 없이 주소의 `#` 뒤를 쓴다(`src/app/route.ts`). 그래서 **화면 안에서 `<a href="#…">` 앵커를 쓰면 안 된다**(경로로 읽혀 화면이 바뀐다).

| 경로 | 화면 | 진행 노선 |
|---|---|---|
| `#/start` (기본) | `StartScreen`: 공고 분석 시작 선택. 좌측 1단계(나라장터 공고 탐색 `#/search`), 우측 3단계(파일 바로 업로드 `#/upload`, 1·2단계 건너뜀). 앱 바 "공고 분석" | 단계 밖 |
| `#/setup` | `SetupScreen`: 처음 실행 확인(준비 순서: LLM 로그인 → 자료 폴더 → 팀 설정 → 기초 정리, `StartupChecks`) + 내 컴퓨터 설정(`LocalSettingsForm`, 폴더 고르기 · 입력 중 확인). 화면이 켜질 때 `POST /startup`에서 사람이 할 일이 남았으면 App 이 여기로 보낸다(`setup/setup.ts` needsPerson). 앱 바 "설정", 설정 화면의 첫 번째 탭(`SettingsTabs`) | 단계 밖 |
| `#/team` | `TeamSettingsScreen`: 팀 설정(GET · PUT /settings, 입력 중 POST /settings/check). 작업 폴더의 settings.json 에 저장돼 팀이 같이 쓰는 판정 기준. 묶음 셋(판정 기준 · 자료 읽기 · 평가 연결 키워드, 바꿨을 때 생기는 일로 나눔, `team/team.ts` SECTIONS), 칸은 백엔드 `fields`의 input 종류마다 TextField · ChoiceGroup(`team/TeamFields.tsx`). 기본값과 다른 항목만 저장한다. 설정 화면의 두 번째 탭(`SettingsTabs`), 준비 순서 3번 "팀 설정 열기" | 단계 밖 |
| `#/collect` | `CollectSettingsScreen`: 공고 수집 설정(수집기 GET /api/state · POST /api/settings · /api/pick-folder). 나라장터 API 키(돌려받지 않고 있는지만 앎, 새 키를 넣을 때만 저장) · 만료일 · 받는 곳(기본: 자료 폴더/팀 설정의 검토할 공고 폴더로 자동, 또는 직접 지정. 자료 폴더가 없으면 나라장터_공고에 받는다는 안내) · 하루 호출 한도. 수집기 자체 화면은 쓰지 않으므로 키 받는 방법도 여기서 안내한다. 1단계 검색 칸의 "설정에서 키 넣기" · 만료 임박 알림이 이리로 보낸다. 설정 화면의 세 번째 탭 | 단계 밖 |
| `#/history` | `HistoryScreen`: 분석 기록(GET /records, `RecordLog`). 누르면 그 기록이 와 있는 단계로(`history/records.ts` openTarget), 머리는 기록 이름 · 저장해 둔 단계 시각(`useFlow` openRecord, `app/recordStamps.ts`). 앱 바 "분석 기록" | 단계 밖 |
| `#/search` | `SearchScreen`: 검색 조건(SearchForm) + 찾은 공고 목록(NoticeLog, 체크). 수집기가 꺼져 있으면 Callout error + 예시 결과 | 1 공고 탐색 |
| `#/select` | `SelectScreen`: 체크한 공고 중 한 건(NoticeLog, 고름) + 공고 정보 · 원문 · 첨부(NoticeDetail), 첨부파일 받기 | 2 공고 선택 |
| `#/upload` | `UploadScreen`: 파일 목록(2단계에서 받은 파일로 시작, 직접 추가 · 빼기) + 분석할 공고. "적합 판정 시작"은 먼저 준비 상태(GET /startup)를 확인해 기초 정리가 없거나 도는 중이면 막고 설정으로 안내한 뒤(`app/ready.ts`, 다시 분석도 같다) 목록에 남은 파일을 분석 백엔드에 올리고(수집기 파일은 수집기에서 내용을 받아 옴) 분석을 시작한다(`upload/start.ts`) | 3 파일 업로드 |
| `#/judging` | `JudgingScreen`: 분석 백엔드의 진행 알림을 2초마다 읽어 9단계와 끝난 단계마다 걸린 시간을 보여 준다(`app/progress.ts`). 끝나면 완료 안내(`MovingOn`: 제목 · 차오르는 막대 · "바로 보기")를 1.5초 보여 주고 `#/judge`로 자동 이동, 실패하면 이유와 "같은 파일로 다시 분석"(`app/again.ts`) | 4 적합 판정 · 처리 중 |
| `#/judge` | `EligibilityCheck`: 맨 위 한 줄 판정 띠(`VerdictBanner`: 자동 판정 도장 · 이유 · 최종 판정 · 분석 시간 · 다시 분석) 아래에 판정 보고서(GET /records/{id}/report)를 탭(결론 · 자격 요구 · 평가 항목 · 기타 요구)으로 나눠 근거와 출처, 정성 평가 내 평가, 최종 판정 저장 팝업(POST …/reviews, `FinalDecisionDialog`). LLM 미실행 · 거절(`report.llm`)이 있으면 맨 위 Callout error, 판정 띠의 "다시 분석"(POST …/again → start, `app/again.ts`)은 새 기록을 만들어 처리 중으로 간다 | 4 적합 판정 |
| `#/report` | `ReportScreen`: 판단 보고서. 1 판정 → 2 자격에서 걸린 것 → 3 평가 예상 → 4 제출 준비 → 5 활용 정보(백엔드 5분류) → 6 확인할 것. 자동 · 최종 판정을 나란히. PDF는 이 화면을 인쇄 | 5 판단 보고서 |

단계 화면은 `StepFrame`(앱 바 + 공고 머리 + 하단 `StepBar`) 안에 `WorkArea`(split · center · page)를 채운다. 진행 노선의 4단계 이름 옆 판정 도장은 `StepFrame badges`로 넘긴다. 단계 밖 화면(setup · history)은 `PageFrame`(앱 바 + 제목 head + 하단 바)을 쓴다. 4단계에서 방금 저장한 최종 판정은 `App.tsx`가 들고 5단계에 넘긴다(예시 보고서는 백엔드에 저장되지 않으므로). 4 · 5단계의 보고서는 `src/app/useJudgment.ts`가 불러온다.
1→4단계로 넘기는 상태(검색 결과, 체크한 공고, 받은 파일, 고른 공고, 분석을 시작한 기록 번호, 단계 도달 시각)는 `src/app/useFlow.ts`가 들고(sessionStorage에 같이 저장해 새로고침해도 남는다, `src/app/stored.ts`),
지금 다루는 공고와 시각은 `CurrentContext`(`src/app/current.ts`)로 화면 머리(`WaybillHeader`)와 진행 노선(`StepFrame`)에 내려 준다.
컨텍스트가 없으면(스토리, 3~5단계를 바로 연 경우) 예시 공고와 예시 시각을 쓴다. 단계 이름과 순서는 `src/app/steps.ts`.

## 작업 전에 읽을 것

1. `DESIGN.md`: 디자인 시스템의 정본. 색·글자·모양 규칙, 컴포넌트 명세, Do/Don't가 있다. **화면을 만들거나 고치기 전에 반드시 읽는다.**
2. `PRODUCT.md`: 누가 왜 쓰는 도구인지, 제품 원칙(출처 추적, 없는 것은 비워 둠, 판정은 에이전트).
3. `src/screens/judge/EligibilityCheck.tsx`: 기준 화면. 새 화면은 이 구성(앱 바 → 공고 머리 → 작업 영역 → 하단 바)을 따른다.
4. 아래 "코드 규칙". 디자인 규칙과 별개로, 파일을 어디에 두고 언제 나누는지 정한다.

사람이 보는 문서는 `design-system/index.html`(dev 서버에서 `/design-system/index.html`)과 Storybook이다.

## 명령

```bash
npm run dev            # 앱 (http://localhost:5173), 문서 페이지는 /design-system/index.html
npm run storybook      # 컴포넌트 카탈로그 (http://localhost:6006)
npm run build          # 토큰 검사 + 디자인 규칙 검사 + 타입 검사 + 빌드
npm run lint           # oxlint
npm run lint:design    # 디자인 규칙 위반 검사만
npm run tokens         # src/index.css 의 토큰을 DESIGN.md 와 design-system/ds.css 에 반영
npm run types:back     # 백엔드 스키마(../back/handover/schemas)로 src/data/back/types.ts 를 다시 만든다(:check 는 비교만)
```

**작업을 끝내기 전에 `npm run build && npm run lint` 가 통과해야 한다.**

## 폴더

```
DESIGN.md               디자인 규칙의 정본(frontmatter 의 colors 는 npm run tokens 생성물)
PRODUCT.md              제품의 목적 · 사용자 · 원칙
src/
├─ index.css            토큰 정본(@theme). 색·글자 크기는 여기서만 바꾼다
├─ App.tsx              경로 → 화면 분기, 화면 사이에 공유하는 상태(방금 저장한 최종 판정)
├─ app/                 앱 전체 설정: route.ts(해시 경로), steps.ts(5단계 정의·stepsAt), useFlow.ts(1→3단계 상태 · 기록 열기),
│                       current.ts(지금 다루는 공고 컨텍스트), format.ts(파일 형식 · 크기 · 날짜 · 남은 날 · 걸린 시간),
│                       progress.ts(진행 알림 → 처리 단계 · 걸린 시간), recordStamps.ts(기록별 단계 시각을 브라우저에 저장)
├─ components/
│  ├─ ui/               기초 부품. 도메인 데이터(공고·요건)를 모른다: Button, TextField, Tabs, FieldLabel,
│  │                    StateText, NumText, StatusBadge, SourceChip, FormatTag, Callout, FieldRow
│  └─ *.tsx             여러 화면이 함께 쓰는 덩어리: StepFrame(+WorkArea, StepBar), PageFrame, AppBar, WaybillHeader,
│                       TrackBar, VerdictSummary, AgentProgress, FileDrop, NoticeLog
├─ screens/<단계>/      그 화면과, 그 화면에서만 쓰는 부품
│  ├─ search/(SearchForm, query)  select/(NoticeDetail)
│  ├─ upload/(start, ChosenNotice, SourcePanel, FolderPanel, useFolderBatch)  judging/  judge/(items, JudgeLog, ItemPanel, FinalDecisionDialog, MyRating, VerdictBanner)  report/(ReportSections)
│  ├─ setup/(SetupScreen, StartupChecks, LocalSettingsForm, useSetup, setup)  team/(TeamSettingsScreen, TeamSettings, TeamFields, team)
│  ├─ history/(HistoryScreen, RecordLog, records)
├─ data/
│  ├─ types.ts          화면이 주고받는 데이터 형태. API 규약이 정해지기 전까지의 임시 정본
│  ├─ api.ts            수집기 API(검색 · 첨부 받기 · 받은 파일 · 살아 있음 신호). 주소는 VITE_COLLECTOR_URL(기본 /collector)
│  ├─ back/             분석 백엔드 API. 주소는 VITE_BACK_URL(기본 /back)
│  │  ├─ types.ts       응답 모양. 생성물이라 손으로 고치지 않는다(`npm run types:back`, 정본 ../back/handover/schemas/)
│  │  ├─ models.ts      스키마 파일에 없는 요청 · 응답 모양(정본 ../back/bidkit/api.py). 손으로 맞춘다
│  │  └─ api.ts         호출 함수. 칸 이름(snake_case)과 한글 값은 백엔드 그대로 쓴다
│  └─ mock/             더미 데이터(notice · report · user · search · progress). API가 붙으면 이 폴더만 API 호출로 바뀐다
└─ foundations/         토큰 확인용 스토리
design-system/          사람용 문서 페이지(index.html, ds.css)와 기준 화면 캡처
scripts/                tokens.mjs(토큰 동기화), design-lint.mjs(디자인 규칙 위반 검사), back-types.mjs(백엔드 응답 타입 생성)
```

## 컴포넌트: 새로 만들기 전에 여기서 찾는다

| 하려는 일 | 쓸 컴포넌트 |
|---|---|
| 버튼 | `ui/Button` (`variant`: primary · secondary · ghost-dark). 버튼 모양이 필요한 다른 요소에는 `buttonClass()` |
| 입력칸 | `ui/TextField` (`mono`, `hint`, `error`, 옆 버튼 `trailing`, 확인 문구 `confirm`) |
| 탭 | `ui/Tabs` (방향키 · Home · End 이동 포함). `role="tablist"`를 직접 만들지 않는다 |
| 11px 칸 라벨 | `ui/FieldLabel` (`tone="dim"`, `inline`, `htmlFor`). `text-label font-medium` 을 직접 쓰지 않는다 |
| 항목 상태 글자("증빙 있음", "발급 필요") | `ui/StateText` (ok · check · missing · plain · dim) |
| 판정 상태 도장 | `ui/StatusBadge` (ok · fail · check · missing, 크기 sm · md · lg. lg 는 4단계 판정 띠 하나뿐) |
| 글 속 숫자(금액 · 날짜 · 기간) | `ui/NumText` (숫자만 고정폭 · 줄바꿈 방지. 문장 속이면 `mono={false}`) |
| 값의 출처 표시 | `ui/SourceChip` (출처가 없으면 비워 "출처 없음". 버튼 안에서는 `inert`) |
| 파일 형식 표시 | `ui/FormatTag` (형식을 모르면 `format` 없이 → 점선 "?") |
| 라벨 · 값 줄(공고 정보 칸) | `ui/FieldRow` (`<dl>` 안에 쌓는다) |
| 빈 상태 · 오류 · 안내 | `ui/Callout` (empty · error · note) |
| 팝업 · 모달 창 | `ui/Dialog` (`wide` · `compact`, 그림자·blur 없이 `ink/45` 가림막 + 1px `ink` 경계 + 우상단 × · Esc 닫기). 설정은 `SettingsDialog` / `useSettingsModal()` |
| 화면 틀 · 작업 영역 · 하단 바 | 단계 화면 `StepFrame`(진행 노선 메모 `note` · `notes`, 판정 도장 `badges`), 단계 밖 화면 `PageFrame`, `WorkArea`, `StepBar`, `BarSep`, `BarNum` |
| 화면 머리 | `AppBar`, `WaybillHeader`, `TrackBar` |
| 선택 원 묶음(최종 판정, 상 · 중 · 하) | `ui/ChoiceGroup` (처음 비어 있음) |
| 판정 요약(이유 · 출처) | `VerdictSummary` |
| 백엔드 상태 → 도장 색조 · 아이콘, 출처 → 출처 칩 | `src/app/judgment.ts` (`STATUS_MARK`, `VERDICT_MARK`, `TOPIC_MARK`, `sourceRef`) |
| 에이전트 처리 중 · 파일 업로드 | `AgentProgress`(단계별 걸린 시간 `took` · 전체 `total`), `FileDrop` |
| 걸린 시간 글자('1분 33초') | `app/format.ts` `took` |
| 공고 목록(체크 · 한 건 고르기) | `NoticeLog` (`mode`: check · pick, `status`) |

shadcn/ui 같은 외부 컴포넌트 라이브러리는 들이지 않는다(근거: DESIGN.md Components 절).

## 반드시 지킬 규칙

`npm run lint:design` 이 앞의 다섯 가지를 기계로 검사한다. 나머지는 리뷰로 지킨다.

1. 색은 토큰 클래스(`bg-sheet`, `text-ink-2`)로만 쓴다. hex 값을 쓰지 않는다.
2. 글자 크기는 `text-headline` · `text-title` · `text-body` · `text-body-sm` · `text-caption` · `text-label` · `text-code` 만 쓴다. `text-[13px]`, `text-sm` 을 쓰지 않는다.
3. 그림자(`shadow-*`)를 쓰지 않는다. 깊이는 명도 단계와 1px 괘선으로 만든다.
4. 모서리는 0 · 2px(`rounded-xs`) · 4px(`rounded-sm`) 뿐이다. 원은 진행 노선 점과 선택 원만.
5. 조작 요소(보조 버튼, 입력칸)의 테두리는 `border-control` 이다. `border-rule-strong` 은 대비가 모자라 경계로 쓰지 않는다.
6. 파랑(`track*`)은 진행 단계 · 현재 위치 · 선택 · 포커스 · 처리 진행에만 쓴다. 판정 상태나 강조에 쓰지 않는다. 보라(`diff*`)는 "다른 자료와 값 차이"에만 쓴다.
7. **에이전트의 판정은 자동 판정(참고 의견)이고, 최종 판정은 사람이 4단계 `FinalDecisionDialog`에서만 정한다.** 처음에는 비워 두고(미리 골라 두지 않는다), 자동 판정과 다르게 고르면 이유를 꼭 받는다. 요구별 판정을 사람이 바꾸는 버튼은 만들지 않는다(2026-12-01, 분석 백엔드 결정에 맞춤: back/handover/README.md 8절).
8. 상태를 색만으로 구분하지 않는다. 아이콘과 글자를 함께 쓴다.
9. 점선은 "없음"(자료 없음, 출처 없음, 빈 상태)에만 쓴다.
10. 화면에 넣는 숫자·실적·이름은 과제 자료의 실제 값만 쓴다. 없는 데이터를 지어내지 않는다. 시안용 시각·크기는 화면이나 스토리에 "예시"라고 밝힌다.
11. 제품 이름을 임시로 만들어 쓰지 않는다.

## 코드 규칙

디자인 규칙(위)이 "어떻게 보이는가"라면, 이 절은 "코드를 어디에 두고 언제 나누는가"다.

**배치**
1. 새 부품은 쓰는 곳에 둔다. 한 화면에서만 쓰면 `screens/<단계>/`, 두 화면 이상이 쓰게 되면 `components/`로 올린다. 도메인 데이터(공고·요건·판정)를 몰라도 되는 부품이면 `components/ui/`.
2. `components/ui/`는 `data/mock/`을 import하지 않는다. 필요한 값은 props로 받는다.
3. 타입은 `data/types.ts`, 더미 값은 `data/mock/`. 화면은 타입을 `types`에서, 값을 `mock`에서 가져온다. 둘을 한 파일에 섞지 않는다(API가 붙을 때 mock만 바꾸기 위해).
4. 사용자 이름, 처리 시각처럼 바뀌는 값을 컴포넌트 안에 상수로 고정하지 않는다. `mock/user.ts`처럼 데이터로 둔다.

**크기와 중복**
5. 화면 파일이 250줄을 넘으면 같은 폴더의 부품 파일로 나눈다(예: `report/ReportSections.tsx`).
6. 같은 마크업·클래스 묶음이 두 곳 이상에 나오면 부품으로 만든다. 위 컴포넌트 표에 있는 일은 표의 부품을 쓴다.
7. 컴포넌트 파일은 컴포넌트만 내보낸다. 함수·상수는 별도 `.ts` 파일로(예: `judge/items.ts`, `ui/buttonClass.ts`). 어기면 oxlint가 경고한다.
8. 같은 속성의 Tailwind 클래스를 두 개 겹쳐 덮어쓰지 않는다(`overflow-y-auto` + `overflow-y-hidden` 등, 어느 쪽이 이길지 CSS 순서에 달린다). 부품에 속성(prop)을 만든다(예: `WorkArea`의 `scroll`, `layout`).

**접근성**
9. 누르는 것은 `<button>`이다. `div role="button"`을 쓰지 않는다. 버튼 안에 또 버튼을 넣지 않는다(`SourceChip inert`).
10. 탭과 목록은 키보드로 조작할 수 있어야 한다. 탭은 `ui/Tabs`를 쓴다.

**더미와 실제의 구분**
11. 더미 동작(타이머 진행, 읽지 않는 업로드)은 화면에 "더미"라고 밝히고, 코드에는 바뀔 자리임을 주석으로 남긴다(예: `FAKE_READ_MS`).

## 컴포넌트를 추가하거나 바꿀 때

- 같은 폴더에 스토리를 추가한다. 상태(기본, 빈 상태, 오류, 비활성)를 각각 하나의 스토리로 둔다.
- `DESIGN.md` 의 Components 절과 `design-system/index.html` 에 같은 내용을 반영한다.
- 토큰을 바꿨으면 `npm run tokens` 를 돌린다(DESIGN.md frontmatter와 ds.css 는 생성물이라 손으로 고치지 않는다).
- 화면이 바뀌었으면 `design-system/screen-eligibility.png` 를 1440×900 으로 다시 찍는다.

## 알려진 함정 (실측)

- **`scrollIntoView` 를 쓰지 않는다.** 화면이 `h-screen` 이라도 창까지 스크롤해 머리가 잘린다(1280×720에서 확인). 스크롤 상자의 `scrollTop` 을 직접 옮긴다. (예전 RequirementLog 에서 실측).
- **`href="#"`·`href="#…"` 를 쓰지 않는다.** 해시 경로가 바뀌어 다른 화면(기본 3단계)으로 튕긴다. 아직 이동할 곳이 없는 메뉴는 버튼으로 둔다(`AppBar`).
- **스크롤 상자에는 `relative` 를 준다.** 안쪽의 `sr-only`(절대 위치) 요소가 상자 밖으로 빠져 문서 높이를 늘린다.
- 이 레포의 파일은 CRLF 다. 파일을 정규식으로 고치는 스크립트는 줄바꿈을 정규화한 뒤 처리한다.
