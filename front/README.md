# front

정부사업 공고 추적 업무 도구의 화면입니다. 에이전트가 공고 요건마다 내린 판정의 근거와 출처를 보여 주고,
자료끼리 값이 다를 때만 사람이 값을 승인합니다. 참여 여부는 사람이 정합니다.

## 현재 상태

| 단계 | 화면 | 상태 |
|---|---|---|
| 1 공고 탐색 | `#/search` (처음 화면) | 구현 · 수집기(`../collector/`)로 나라장터 검색 |
| 2 공고 선택 | `#/select` (원문 · 첨부 확인, 첨부파일 받기) | 구현 · 수집기가 첨부파일을 받는다 |
| 3 파일 업로드 | `#/upload` | 구현 · 분석 백엔드(`../back/`)에 파일을 올리고 분석을 시작한다 |
| 4 적합 판정 | `#/judging`(처리 중) → `#/judge`(판정 근거 · 최종 판정) | 분석 백엔드의 진행과 판정 보고서, 사람의 최종 판정 저장 |
| 5 판단 보고서 | `#/report` (판정 · 자격 · 평가 · 제출 준비 · 활용 정보 · 확인할 것, PDF 내보내기) | 분석 백엔드의 보고서와 최종 판정 |

1·2단계는 **수집기**(`../collector/`, Flask)를 백엔드로 써서 실제 나라장터 공고를 찾고 첨부파일을 받습니다.
수집기가 꺼져 있으면 화면에 알리고, 2026-11-30에 찾아 둔 실제 공고 2건(예시)으로 흐름을 볼 수 있습니다.
3단계는 목록에 남은 파일을 **분석 백엔드**(`../back/`, Python `bidkit`)에 올리고 분석을 시작하며, 4단계 처리 중 화면은 그 진행을 보여 줍니다.
4단계는 분석 결과(판정 근거 · 출처)를 보여 주고 사람이 최종 판정을 저장하며, 5단계는 그 결과를 인쇄할 수 있는 보고서로 보여 줍니다.
분석한 기록 없이 열면 예시 보고서(실제 분석을 줄이고 회사 쪽 값을 예시로 바꾼 것)를 "예시"라고 밝히고 보여 줍니다.

## 실행

**한 번에 켜기(윈도우)**: 저장소 맨 위의 `run.bat` 을 처음 한 번 더블클릭하면 패키지를 설치하고 바로가기 "제안서 분석 AI"를 만듭니다.
그 바로가기는 시작 창에 진행 상황을 보이며 수집기 · 분석 백엔드 · 이 화면의 개발 서버를 함께 켜고, 셋 다 준비되면 http://localhost:5173 을 엽니다.
브라우저 화면을 모두 닫고 5분이 지나면 셋 다 같이 꺼집니다(진행 중인 분석이 있으면 끝난 뒤). 바로 끄려면 트레이 아이콘 › 종료.
로그를 창에서 보려면 `run_console.bat`.

따로 켜려면 프로그램 세 개를 켭니다. 수집기와 분석 백엔드를 먼저 켜고, 그다음 화면을 켭니다.

1. 수집기: `../collector/run_windows.bat` 더블클릭(맥은 `run_mac.command`). 수집기는 화면 없이 뒤에서 돕니다. 나라장터 API 키는 이 화면의 **설정 › 공고 수집** 탭에서 넣습니다(수집기 자체 화면은 쓰지 않음).
   키 없이 시연하려면 1단계 플랫폼에서 **데모(가상 공고)**를 고릅니다.
2. 분석 백엔드: `../back/`에서 `python -m bidkit serve`(http://127.0.0.1:8765). 준비(파이썬 3.13, 자료 폴더, Claude Code 로그인)는 `../back/README.md`.
   꺼져 있으면 3단계 "적합 판정 시작"에서 그렇게 알립니다.
3. 화면:

```bash
npm install
npm run dev         # 앱: http://localhost:5173 (1단계부터 시작)
                    # 디자인 시스템 문서: http://localhost:5173/design-system/index.html
npm run storybook   # 컴포넌트 카탈로그: http://localhost:6006
```

개발 서버는 `/collector/*` 요청을 수집기(`http://127.0.0.1:8766`)로 넘겨 줍니다(`vite.config.ts`). 수집기를 다른 포트에서 켰다면
`COLLECTOR_TARGET=http://127.0.0.1:8766 npm run dev` 처럼 실행합니다. 화면이 열려 있는 동안 30초마다 수집기에 신호를 보내므로,
수집기 자체 화면을 닫아도 수집기가 5분 뒤 꺼지지 않습니다.
`/back/*` 요청은 분석 백엔드(`http://127.0.0.1:8765`)로 넘겨 줍니다. 다른 포트면 `BACK_TARGET=http://127.0.0.1:8767 npm run dev`.

## 검사

```bash
npm run build   # 토큰 불일치 · 디자인 규칙 위반 · 타입 오류가 있으면 실패
npm run lint    # oxlint
```

작업을 마치기 전에 둘 다 통과해야 합니다. 토큰(색 · 글자 크기)은 `src/index.css`의 `@theme`에서만 바꾸고,
`npm run tokens`로 `DESIGN.md`와 문서 페이지에 반영합니다.

## 폴더

```
src/
├─ app/           해시 경로(route.ts), 5단계 정의(steps.ts)
├─ components/ui/ 기초 부품: Button, Tabs, FieldLabel, NumText, StatusBadge, SourceChip …
├─ components/    여러 화면이 쓰는 덩어리: StepFrame, TrackBar, VerdictSummary …
├─ screens/       upload/ judging/ judge/ report/
└─ data/          types.ts(데이터 형태) + mock/(더미 데이터)
design-system/    사람용 디자인 시스템 문서 페이지
scripts/          토큰 동기화, 디자인 규칙 검사
```

## 문서

| 보고 싶은 것 | 어디 |
|---|---|
| 제품의 목적, 사용자, 원칙 | `PRODUCT.md` |
| 디자인 규칙의 정본과 그렇게 정한 이유 | `DESIGN.md` |
| 디자인 시스템 한눈에 보기 | `design-system/index.html` (dev 서버에서 열기) |
| 컴포넌트를 상태별로 눌러 보기 | Storybook |
| 작업 지침(폴더 배치, 코드 규칙, 알려진 함정) | `AGENTS.md` (AI 에이전트와 사람이 함께 본다. `CLAUDE.md`가 가져온다) |

스택: React 19 · Vite · TypeScript · Tailwind CSS v4 · Storybook 10 · lucide-react · oxlint
