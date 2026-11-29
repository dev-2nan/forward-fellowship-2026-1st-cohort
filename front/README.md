# front

정부사업 공고 추적 업무 도구의 화면입니다. 에이전트가 공고 요건마다 내린 판정의 근거와 출처를 보여 주고,
자료끼리 값이 다를 때만 사람이 값을 승인합니다. 참여 여부는 사람이 정합니다.

## 현재 상태

| 단계 | 화면 | 상태 |
|---|---|---|
| 1 공고 탐색 · 2 공고 선택 | | 다른 팀원 담당. 진행 표시에 완료된 단계로만 나온다 |
| 3 파일 업로드 | `#/upload` | 구현 |
| 4 적합 판정 | `#/judging`(처리 중) → `#/judge`(판정 근거 · 값 승인) | 구현 |
| 5 판단 보고서 | `#/report` (검증 · 비검증 · 지난 제안서 · 필수서류, PDF 내보내기) | 구현 |

화면은 실제로 동작하지만 **데이터는 더미**(`src/data/mock/`)이고 API는 아직 연결하지 않았습니다.
처리 중 진행과 파일 읽기도 타이머로 흉내 낸 더미 동작입니다. 백엔드는 `../back/`(Python `bidkit`)입니다.

## 실행

```bash
npm install
npm run dev         # 앱: http://localhost:5173
                    # 디자인 시스템 문서: http://localhost:5173/design-system/index.html
npm run storybook   # 컴포넌트 카탈로그: http://localhost:6006
```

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
├─ components/    여러 화면이 쓰는 덩어리: StepFrame, TrackBar, CandidatePicker …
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
