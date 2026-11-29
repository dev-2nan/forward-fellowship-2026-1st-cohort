# frontend 작업 지침

이 폴더는 정부사업 공고 추적 업무 도구의 화면이다. 지금은 **디자인 시스템과 4단계(적합 판정) 화면**까지 있다.
백엔드와의 API 규약, 팀 규약은 아직 정하지 않았다. 여기 적힌 것은 화면 쪽 규칙뿐이다.

## 작업 전에 읽을 것

1. `../DESIGN.md`: 디자인 시스템의 정본. 색·글자·모양 규칙, 컴포넌트 명세, Do/Don't가 있다. **화면을 만들거나 고치기 전에 반드시 읽는다.**
2. `../PRODUCT.md`: 누가 왜 쓰는 도구인지, 제품 원칙(출처 추적, 없는 것은 비워 둠, 판정은 에이전트).
3. `src/screens/EligibilityCheck.tsx`: 기준 화면. 새 화면은 이 구성(앱 바 → 공고 머리 → 작업 영역 → 결정 바)을 따른다.

사람이 보는 문서는 `design-system/index.html`(dev 서버에서 `/design-system/index.html`)과 Storybook이다.

## 명령

```bash
npm run dev            # 앱 (http://localhost:5173), 문서 페이지는 /design-system/index.html
npm run storybook      # 컴포넌트 카탈로그 (http://localhost:6006)
npm run build          # 토큰 검사 + 디자인 규칙 검사 + 타입 검사 + 빌드
npm run lint           # oxlint
npm run lint:design    # 디자인 규칙 위반 검사만
npm run tokens         # src/index.css 의 토큰을 DESIGN.md 와 design-system/ds.css 에 반영
```

**작업을 끝내기 전에 `npm run build && npm run lint` 가 통과해야 한다.**

## 폴더

| 경로 | 내용 |
|---|---|
| `src/index.css` | 토큰 정본(`@theme`). 색·글자 크기는 여기서만 바꾼다 |
| `src/components/` | 컴포넌트와 스토리(`*.stories.tsx`) |
| `src/screens/` | 화면 |
| `src/data/notice.ts` | 시안 데이터이자 화면이 기대하는 데이터 형태(타입). 백엔드 규약이 정해지기 전까지의 임시 정본 |
| `design-system/` | 사람용 문서 페이지(`index.html`, `ds.css`)와 기준 화면 캡처 |
| `scripts/` | `tokens.mjs`(토큰 동기화), `design-lint.mjs`(규칙 위반 검사) |

## 컴포넌트: 새로 만들기 전에 여기서 찾는다

| 하려는 일 | 쓸 컴포넌트 |
|---|---|
| 버튼 | `Button` (`variant`: primary · secondary · ghost-dark). `<a>`에는 `buttonClass()` |
| 입력칸 | `TextField` (`mono`, `hint`, `error`) |
| 판정 상태 표시 | `StatusBadge` (ok · fail · check · missing) |
| 값의 출처 표시 | `SourceChip` (출처가 없으면 `source` 를 비워 "출처 없음"을 보이게 한다) |
| 파일 형식 표시 | `FormatTag` |
| 빈 상태 · 오류 · 안내 | `Callout` (empty · error · note) |
| 자료끼리 값이 다를 때 사람이 값 고르기 | `CandidatePicker` |
| 에이전트 처리 중 | `AgentProgress` |
| 파일 업로드 | `FileDrop` |
| 화면 머리 | `AppBar`, `WaybillHeader`, `TrackBar` |
| 요건 목록 · 근거 · 하단 바 | `RequirementLog`, `EvidencePanel`, `DecisionBar` |

shadcn/ui 같은 외부 컴포넌트 라이브러리는 들이지 않는다(근거: DESIGN.md Components 절).

## 반드시 지킬 규칙

`npm run lint:design` 이 앞의 다섯 가지를 기계로 검사한다. 나머지는 리뷰로 지킨다.

1. 색은 토큰 클래스(`bg-sheet`, `text-ink-2`)로만 쓴다. hex 값을 쓰지 않는다.
2. 글자 크기는 `text-headline` · `text-title` · `text-body` · `text-body-sm` · `text-caption` · `text-label` · `text-code` 만 쓴다. `text-[13px]`, `text-sm` 을 쓰지 않는다.
3. 그림자(`shadow-*`)를 쓰지 않는다. 깊이는 명도 단계와 1px 괘선으로 만든다.
4. 모서리는 0 · 2px(`rounded-xs`) · 4px(`rounded-sm`) 뿐이다. 원은 진행 노선 점과 선택 원만.
5. 조작 요소(보조 버튼, 입력칸)의 테두리는 `border-control` 이다. `border-rule-strong` 은 대비가 모자라 경계로 쓰지 않는다.
6. 주황(`track*`)은 진행 단계 · 현재 위치 · 선택 · 포커스 · 처리 진행에만 쓴다. 판정 상태나 강조에 쓰지 않는다.
7. **판정(적합·부적합 등)을 사람이 확정하는 버튼을 만들지 않는다.** 사람이 승인하는 것은 자료끼리 다른 *값* 뿐이고, 그것은 `CandidatePicker` 안에서만 한다.
8. 상태를 색만으로 구분하지 않는다. 아이콘과 글자를 함께 쓴다.
9. 점선은 "없음"(자료 없음, 출처 없음, 빈 상태)에만 쓴다.
10. 화면에 넣는 숫자·실적·이름은 과제 자료의 실제 값만 쓴다. 없는 데이터를 지어내지 않는다. 시안용 시각·크기는 화면이나 스토리에 "예시"라고 밝힌다.
11. 제품 이름을 임시로 만들어 쓰지 않는다.

## 컴포넌트를 추가하거나 바꿀 때

- 같은 폴더에 스토리를 추가한다. 상태(기본, 빈 상태, 오류, 비활성)를 각각 하나의 스토리로 둔다.
- `../DESIGN.md` 의 Components 절과 `design-system/index.html` 에 같은 내용을 반영한다.
- 토큰을 바꿨으면 `npm run tokens` 를 돌린다(DESIGN.md frontmatter와 ds.css 는 생성물이라 손으로 고치지 않는다).
- 화면이 바뀌었으면 `design-system/screen-eligibility.png` 를 1440×900 으로 다시 찍는다.

## 알려진 함정 (실측)

- **`scrollIntoView` 를 쓰지 않는다.** 화면이 `h-screen` 이라도 창까지 스크롤해 머리가 잘린다(1280×720에서 확인). 스크롤 상자의 `scrollTop` 을 직접 옮긴다. `RequirementLog.tsx` 참고.
- **스크롤 상자에는 `relative` 를 준다.** 안쪽의 `sr-only`(절대 위치) 요소가 상자 밖으로 빠져 문서 높이를 늘린다.
- 이 레포의 파일은 CRLF 다. 파일을 정규식으로 고치는 스크립트는 줄바꿈을 정규화한 뒤 처리한다.
