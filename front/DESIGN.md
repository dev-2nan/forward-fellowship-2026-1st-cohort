---
name: 공고 추적 업무 도구 (제품 이름 미정)
description: 공고 한 건을 등기 우편처럼 추적하고, 에이전트 판정마다 근거와 출처를 찍어 보여 주는 운송장 서식
colors:
  ground: "#f2f4f7"
  sheet: "#ffffff"
  field: "#f7f9fc"
  rule: "#d6dde7"
  rule-strong: "#9ca7b7"
  control: "#7d8899"
  ink: "#162033"
  ink-2: "#425069"
  ink-3: "#5d6a80"
  track: "#2160c4"
  track-ink: "#184a9b"
  track-soft: "#eaf1fc"
  ok: "#1f7a4d"
  fail: "#c42b2b"
  fail-soft: "#fdecec"
  check: "#3d6b70"
  cond: "#9a5b00"
  missing: "#66707f"
  missing-soft: "#eff1f4"
  diff: "#6d4aa8"
  diff-soft: "#f4f0fa"
  band: "#12284a"
  band-2: "#1e3a66"
  band-ink: "#ffffff"
  band-ink-2: "#aab9d3"
  head: "#eaf0f7"
typography:
  headline:
    fontFamily: "Pretendard Variable, Pretendard, Apple SD Gothic Neo, Malgun Gothic, sans-serif"
    fontSize: "17px"
    fontWeight: 700
    lineHeight: 1.375
  title:
    fontFamily: "Pretendard Variable, Pretendard, Apple SD Gothic Neo, Malgun Gothic, sans-serif"
    fontSize: "15px"
    fontWeight: 600
  body:
    fontFamily: "Pretendard Variable, Pretendard, Apple SD Gothic Neo, Malgun Gothic, sans-serif"
    fontSize: "14px"
    fontWeight: 500
    lineHeight: 1.375
    fontFeature: "'tnum' 1"
  body-sm:
    fontFamily: "Pretendard Variable, Pretendard, Apple SD Gothic Neo, Malgun Gothic, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.625
  caption:
    fontFamily: "Pretendard Variable, Pretendard, Apple SD Gothic Neo, Malgun Gothic, sans-serif"
    fontSize: "12px"
    fontWeight: 400
  label:
    fontFamily: "Pretendard Variable, Pretendard, Apple SD Gothic Neo, Malgun Gothic, sans-serif"
    fontSize: "11px"
    fontWeight: 500
  mono-code:
    fontFamily: "JetBrains Mono, Pretendard Variable, ui-monospace, monospace"
    fontSize: "19px"
    fontWeight: 600
    letterSpacing: "-0.025em"
  mono:
    fontFamily: "JetBrains Mono, Pretendard Variable, ui-monospace, monospace"
    fontSize: "13px"
    fontWeight: 600
  mono-tag:
    fontFamily: "JetBrains Mono, Pretendard Variable, ui-monospace, monospace"
    fontSize: "11px"
    fontWeight: 600
    letterSpacing: "0.025em"
rounded:
  none: "0px"
  xs: "2px"
  sm: "4px"
spacing:
  row: "10px"
  panel-gap: "12px"
  list: "16px"
  gutter: "20px"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.sheet}"
    typography: "{typography.title}"
    rounded: "{rounded.sm}"
    padding: "0 16px"
    height: "40px"
  button-secondary:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.ink}"
    borderColor: "{colors.control}"
    typography: "{typography.body}"
    rounded: "{rounded.sm}"
    padding: "0 12px"
    height: "36px"
  text-field:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.ink}"
    borderColor: "{colors.control}"
    typography: "{typography.body}"
    rounded: "{rounded.xs}"
    padding: "0 10px"
    height: "36px"
  candidate-row-selected:
    backgroundColor: "{colors.track-soft}"
    textColor: "{colors.ink}"
    padding: "8px 12px"
  callout-error:
    backgroundColor: "{colors.fail-soft}"
    textColor: "{colors.fail}"
    rounded: "{rounded.none}"
    padding: "12px 16px"
  callout-empty:
    backgroundColor: "{colors.missing-soft}"
    textColor: "{colors.missing}"
    rounded: "{rounded.none}"
    padding: "12px 16px"
  button-secondary-hover:
    backgroundColor: "{colors.field}"
  status-badge-ok:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.ok}"
    rounded: "{rounded.none}"
    padding: "0 6px"
    height: "24px"
  status-badge-fail:
    backgroundColor: "{colors.fail-soft}"
    textColor: "{colors.fail}"
    rounded: "{rounded.none}"
    padding: "0 6px"
    height: "24px"
  status-badge-check:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.check}"
    rounded: "{rounded.none}"
    padding: "0 6px"
    height: "24px"
  status-badge-cond:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.cond}"
    rounded: "{rounded.none}"
    padding: "0 6px"
    height: "24px"
  status-badge-missing:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.missing}"
    rounded: "{rounded.none}"
    padding: "0 6px"
    height: "24px"
  status-badge-plain:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.missing}"
    rounded: "{rounded.none}"
    padding: "0 6px"
    height: "24px"
  source-chip:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.ink-2}"
    typography: "{typography.caption}"
    rounded: "{rounded.xs}"
    height: "24px"
  source-chip-empty:
    backgroundColor: "{colors.missing-soft}"
    textColor: "{colors.missing}"
    rounded: "{rounded.xs}"
    padding: "0 8px"
    height: "24px"
  app-bar:
    backgroundColor: "{colors.band}"
    textColor: "{colors.band-ink}"
    height: "40px"
    padding: "0 20px"
  app-bar-link:
    textColor: "{colors.band-ink-2}"
    rounded: "{rounded.sm}"
    padding: "4px 10px"
  app-bar-link-hover:
    backgroundColor: "{colors.band-2}"
    textColor: "{colors.band-ink}"
  waybill-field:
    backgroundColor: "{colors.head}"
    textColor: "{colors.ink}"
    padding: "10px 20px"
  log-row-selected:
    backgroundColor: "{colors.track-soft}"
    textColor: "{colors.ink}"
    padding: "10px 16px"
  filter-tab-active:
    textColor: "{colors.ink}"
    typography: "{typography.body}"
---

# Design System: 공고 추적 업무 도구 (제품 이름 미정)

## Overview

**Creative North Star: "등기 추적표"**

공고 한 건을 등기 우편처럼 추적한다. 화면은 흰 운송장 서식이다. 1px 괘선이 칸을 나누고, 칸마다 작은 라벨이 붙으며, 공고번호·R번호·금액·시각 같은 값은 고정폭 숫자로 찍힌다. 에이전트가 내린 판정 하나하나는 시각·출처 위치·처리 내용이 남는 처리 기록이 된다. 카드 타일 대시보드와 위계 없는 스프레드시트, 둘 다 이 세계가 아니다.

밀도는 업무 도구답게 높다. 13~15인치 노트북 한 화면(1366~1440px)에 머리, 처리 기록 목록, 근거 칸, 하단 결정 바가 함께 들어간다. 위계는 색 면이 아니라 칸과 괘선, 글자 굵기로 세운다. 화면 위에서 아래로 명도가 단계적으로 내려간다: 어두운 앱 바 한 줄, 중간 톤 공고 머리(운송장 칸 + 진행 노선), 회색 바탕 위 흰 작업 칸.

색은 두 체계가 섞이지 않는다. 추적 파랑은 "어디까지 왔고 지금 어디인가"(추적)에만, 상태색은 "에이전트 판정 결과"에만 쓴다. 에이전트(분석 백엔드)가 내린 판정은 **자동 판정, 참고 의견**이다. 화면은 그 근거와 출처를 드러내고, **최종 판정은 사람이** 4단계 맨 아래 최종 판정 바에서 직접 고른다(처음에는 비어 있고, 자동 판정과 다르면 이유를 꼭 적는다). (2026-12-01 분석 백엔드의 결정에 맞춤: 값 승인 화면은 없애고 사람의 최종 판정을 둔다) 그림자는 없고 모서리는 작다.

**Key Characteristics:**
- 흰 운송장 칸 + 1px 괘선 + 칸마다 붙은 라벨
- 고정폭 숫자(JetBrains Mono)로 찍히는 번호·금액·시각, 전역 `tnum`
- 파랑은 추적 전용, 상태색은 판정 전용
- 어두운 면은 맨 위 앱 바 한 줄뿐
- 각진 도장 배지, 그림자 없음, 0~4px 모서리

## Colors

짙은 남색 앱 바와 회청색 서식 위에, 추적용 파랑 하나, 판정용 상태색 네 개, 값 차이용 보라 하나가 분리되어 놓인다. (2026-12-03 파랑 노선에서 파랑 계열로 바꿈: 사용자가 초록 · 파랑 · 머스타드 비교에서 파랑을 고름)

### Primary
- **추적 파랑 (track)**: 진행 노선의 지나온 선과 점, 현재 위치, 포커스 링, 에이전트 처리 진행 막대와 처리 중 회전 아이콘, 파일을 끌어 오는 동안의 놓을 자리 윤곽. 글자가 아닌 선·점·윤곽에 쓴다.
- **짙은 파랑 잉크 (track-ink)**: 파랑을 글자로 써야 할 때(현재 단계 이름, 선택한 줄과 근거 칸 제목의 R번호).
- **파랑 바림 (track-soft)**: 판정 기록 · 공고 목록에서 선택한 줄의 바탕, 텍스트 선택 영역. 선택은 언제나 1px 안쪽 파랑 윤곽을 함께 쓴다(한쪽 막대 강조는 쓰지 않는다).

### Secondary (판정 상태)
- **적합 초록 (ok)**: 적합 배지의 테두리·글자, 근거의 "증빙 있음".
- **부적합 빨강 (fail)**: 부적합 배지. 네 상태 중 유일하게 바탕(fail-soft)을 채운다. 판정 밖에서는 시스템 오류(파일을 읽지 못함, 입력 누락)에만 쓰고, 이때는 도장 모양이 아니라 오류 줄(Callout error)과 경고 삼각 아이콘으로 쓴다.
- **확인 필요 회청록 (check)**: 요구 상태 · 사업 영역의 "확인 필요", 근거의 "값 충돌", "마감 임박". `#3d6b70`, 흰 바탕 5.94:1. 자주 나오는 상태라 눈에 튀지 않게 채도를 낮췄다. 아이콘은 ? 이다.
- **조건부 권장 호박 (cond)**: "조건이 붙은 충족"에만 쓴다. 판정 "조건부 권장", 사업 영역 "일부 적합", 요구 상태 "충족·미증명"(충족했지만 증명이 없음). 아이콘은 모두 ! . `#9a5b00`, 흰 바탕 5.43:1, 아이콘 ! . 판정 세 가지(권장 초록 · 조건부 권장 호박 · 비권장 빨강)가 색만 보고도 갈리게 확인 필요와 나눴다(2026-12-03).

### Tertiary (값 차이)
- **값 차이 보라 (diff, diff-soft)**: 회사 카드의 "다른 자료와 값 차이"에만 쓴다. 머리 줄 아이콘과 글자는 diff(`#6d4aa8`, 흰 바탕 6.57:1), 카드에 쓴 값은 diff-soft(`#f4f0fa`) 바탕 + 왼쪽 3px diff 선. 판정 상태도 추적도 아니므로 두 체계와 섞지 않는다.
- **자료 없음 회색 (missing)**: 점선 테두리 배지와 "출처 없음" 칩(missing-soft 바탕). 없는 자료를 숨기지 않고 비어 있음으로 보여 준다.
- **중립 (plain, 새 색 없음)**: missing 회색을 **실선** 테두리로 쓴 도장. 판정 결과도 "없음"도 아닌 상태(분석 백엔드 요구 상태의 "제출 준비", "해당 없음")에 쓴다. 점선이 아니므로 자료 없음과 구분된다. (2026-12-01 추가: 백엔드 요구 상태 6종 중 넷은 판정 상태색에 맞고 둘은 맞는 것이 없었음)

### Neutral
- **남흑 잉크 (ink)**: 본문 글자, 주요 버튼 바탕. 머리 영역 괘선은 이 잉크의 20% 불투명(`ink/20`)으로 긋는다.
- **잉크 2 (ink-2)**: 보조 글자, 운송장 칸 라벨, 회사 현황 값.
- **잉크 3 (ink-3)**: 표 머리, 시각, 출처 위치처럼 가장 낮은 정보.
- **바탕 (ground)**: 작업 영역 뒤 회색 바탕, 처리 기록의 묶음 줄.
- **서식 흰색 (sheet)**: 작업 칸, 배지와 칩의 바탕, 하단 결정 바.
- **필드 칸 (field)**: 표 머리 줄, 판정 이유 칸, 출처 칩의 형식 칸, 줄 hover.
- **괘선 (rule)**: 작업 영역의 모든 1px 칸 나눔.
- **굵은 괘선 (rule-strong)**: 구분 막대, 스크롤바. 흰 바탕 대비 2.61:1이라 조작 요소의 경계로는 쓰지 않는다.
- **컨트롤 경계 (control)**: 보조 버튼, 입력칸, 파일 놓을 자리의 테두리. `#7d8899`, 흰 바탕 3.59:1 · ground 3.26:1(WCAG 1.4.11 비텍스트 3:1). 2026-11-29 rule-strong에서 분리했다.
- **공고 머리 (head)**: 운송장 칸과 5단계 진행 노선이 함께 놓이는 하나의 면. `#eaf0f7`(옅은 파랑 회색). 작업 영역 바탕(ground #f2f4f7)보다 파랑 쪽으로 기울어 구분된다. 이 위에서 파랑 노선(track #2160c4)은 5.18:1, 현재 단계 이름(track-ink #184a9b)은 4.5:1 이상이다. 더 진하게 바꾸면 이 대비가 무너지니, 바꿀 때는 두 값을 다시 계산한다. (2026-12-03 파랑 계열로 바꿈)
- **앱 바 (band, band-2, band-ink, band-ink-2)**: 짙은 남색(`#12284a`, 보조 글자 7.41:1). 맨 위 앱 바 바탕, 링크 hover 면, 글자, 보조 글자.

### Named Rules
**The 추적색 전용 Rule.** 파랑(track, track-ink, track-soft)은 진행 단계, 현재 위치, 선택, 포커스, 처리 진행에만 쓴다. 판정 상태, 경고, 강조 장식에는 절대 쓰지 않는다.

**The 두 체계 Rule.** 상태색은 판정에만 쓰고 추적색과 섞지 않는다. 예외는 하나다: fail 빨강은 시스템 오류 줄에도 쓴다(도장 모양은 판정 전용). 상태는 색만으로 구분하지 않는다: 아이콘과 글자(적합·부적합·확인 필요·자료 없음, 중립은 상태마다 다른 아이콘)를 항상 함께 쓴다. 같은 색조를 쓰는 상태끼리는 아이콘으로 구분한다.

**The 토큰 정본 Rule.** 색과 글자 토큰의 정본은 `src/index.css`의 `@theme`이다. 이 파일 frontmatter의 `colors`와 `design-system/ds.css`의 `:root`는 `npm run tokens`가 생성하고, `npm run build`가 `tokens:check`로 어긋남을 막는다. 손으로 고치지 않는다.

**The 한 줄의 어둠 Rule.** 어두운 면(band)은 맨 위 앱 바 한 줄뿐이다. 다른 영역에 어두운 띠나 어두운 카드를 만들지 않는다.

**The 하나의 머리 Rule.** 운송장 칸과 진행 노선은 같은 head 면 하나를 공유하고, 그 안의 칸 나눔은 `ink/20` 괘선으로만 한다. 머리 안에서 면을 또 나누지 않는다.

## Typography

**Body Font:** Pretendard Variable (Pretendard, Apple SD Gothic Neo, Malgun Gothic 대체), npm `pretendard`로 로컬 번들
**Label/Mono Font:** JetBrains Mono 400·500·600 (Pretendard Variable, ui-monospace 대체), `@fontsource`로 로컬 번들

**Character:** 한글 본문은 중립적이고 단단한 고딕 하나로, 번호와 숫자는 등기번호처럼 고정폭으로 찍는다. 별도 디스플레이 서체는 없다. 가장 큰 글자가 17px인 서식의 위계다.

### Hierarchy
- **Headline** (700, 17px, 1.375): 공고명, 근거 칸 제목(요건 이름).
- **Title** (600, 15px): 운송장 칸의 값, 주요 버튼, 근거의 금액 값(고정폭).
- **Body** (500, 14px, 1.375): 요건 이름, 진행 단계 이름, 거르기 탭, 공고 원문 인용(1.625).
- **Body-sm** (400, 13px, 1.625): 회사 현황, 판정 이유, 근거 설명.
- **Caption** (400, 12px): 배지, 시각, 처리 이력, 결정 바 보조 글자.
- **Label** (500, 11px): 운송장 칸 라벨(공고번호, 공고명, 사업금액…), 근거 칸 소제목(공고 요구, 판정 이유, 회사 근거).
- **Mono** (JetBrains Mono): 공고번호 코드(600, 19px, -0.025em), R번호(600, 13px), 금액·마감·시각·건수, 출처 칩의 형식 태그(600, 11px, 0.025em: HWP, HWPX, PDF, XLSX).

### 토큰 이름
글자 크기는 Tailwind 클래스로 쓰고, 임의 값(`text-[13px]`)은 쓰지 않는다.

| 클래스 | 크기 · 줄 높이 | 쓰는 곳 |
|---|---|---|
| `text-code` | 19px · 1.375 · -0.025em | 공고번호 코드 (`font-mono`와 함께) |
| `text-headline` | 17px · 1.375 | 공고명, 근거 칸 제목 |
| `text-title` | 15px · 1.375 | 운송장 칸 값, 주요 버튼, 금액 |
| `text-body` | 14px · 1.375 | 요건, 단계 이름, 탭, 보조 버튼, 입력값 |
| `text-body-sm` | 13px · 1.625 | 회사 현황, 판정 이유, 근거 설명 |
| `text-caption` | 12px · 1.5 | 배지, 시각, 처리 이력, 입력칸 안내 |
| `text-label` | 11px · 1.4 | 칸 라벨, 형식 태그 |

굵기는 자리마다 `font-*` 클래스로 정한다.

### Named Rules
**The 고정폭 숫자 Rule.** 공고번호, R번호, 금액, 날짜와 시각, 건수는 JetBrains Mono로 쓴다. 산문 속 숫자도 전역 `tnum`으로 자리를 맞춘다.

**The 라벨 붙은 칸 Rule.** 11px 라벨은 운송장 칸의 필드 이름으로만 쓴다. 값이 없는 장식용 머리말로 쓰지 않는다.

## Layout

최소 폭 1280px의 데스크톱 한 화면(`h-screen`)이고, 세로로 네 층이다: 36px 앱 바, head 면(한 줄 운송장 칸 + 얇은 5단계 진행 노선), 작업 영역, 하단 고정 결정 바(49px). 스크롤은 작업 영역 안의 목록과 근거 칸에서만 일어난다.

- **공고 머리(운송장 줄)**: 경로(탐색 · 직접 업로드 · 분석 기록)와 상관없이 항상 존재하는 **공고명** 한 칸만 인라인 라벨 + 값 한 줄(`py-1.5`)로 두어 일관성을 유지하고 넘치면 말줄임.
- **진행 노선**: 단계 수만큼 같은 폭 칸. 각 칸은 점과 선 한 줄(`size-3`), 그 아래 한 줄에 번호 · 단계 이름 · 고정폭 시각과 메모를 함께 두어 높이를 줄인다(시각이 잘리지 않도록 진행 노선에는 판정 도장을 넣지 않는다).
- **작업 영역**: 판정 기록 목록과 근거 칸이 `1.4fr : 1fr`(근거 칸 최소 460px), 칸 사이 12px, 바깥 여백 12px 20px. 4단계는 그 위에 **판정 띠**(Verdict Banner)가 두 칸에 걸쳐 놓인다(2026-12-01 동료 피드백: 판정을 맨 위에 크게, 아래에 항목별 이유 · 근거).
- **판정 기록 열**: `56px | 1fr | 128px`(번호, 요구 · 평가 항목(두 줄까지), 상태 도장이나 점수), 열 사이 16px, 줄 여백 10px 16px. 위에 탭 넷: 결론 · 자격 요구(꼭 볼 것 / 전체) · 평가 항목(꼭 볼 것 / 전체) · 기타 요구. 2026-12-01 분석 백엔드 보고서(요구 수백 개)에 맞춰 바뀜: "회사 현황" · "근거 출처" 열은 없다(백엔드에 없는 값).
- **근거 칸**: 고른 줄의 종류마다 다르다. 결론 탭은 번호 칸을 두지 않는다(이유 대부분이 요구 번호가 없다. 요구에서 나온 이유는 R 번호를 줄 글자 안에 둔다). 결론 탭 맨 위 "판정 요약 전체 보기" 줄(어느 묶음에도 넣지 않는다) = VerdictSummary. 요구 번호가 없는 이유 줄(사업 영역 · 유사 실적) = 그 이유 하나(ReasonPanel). 줄 키는 줄마다 달라야 한다(같으면 두 줄이 함께 선택돼 보인다). 요구 = 공고 요구 원문 → 판정 이유 → 회사 근거를 **한 줄로 쌓는다**(백엔드 파일 이름이 길어 두 칸으로 나누면 출처 칩이 넘친다). 평가 항목 = 평가 기준(`|` 구분 항목은 라벨 · 값 줄로 정리) → 에이전트 의견 → (정성) 강점 · 부족한 점 · 확인할 질문 · 지난 평가의견 1열 쌓기(내어쓰기 목록, 빈 항목은 한 줄) → 근거 카드 → (정성) 내 평가(MyRating).
- **하단 바**: 모든 단계가 같은 높이의 얇은 `StepBar`(49px, 여백 6px 20px, 주요 버튼 36px). 4단계는 "저장하고 보고서로"를 누르면 최종 판정 팝업(`FinalDecisionDialog`)이 열린다.
- **여백 리듬**: 20px(패널·머리 가로), 16px(목록 가로), 12px(패널 간격), 10px(줄 세로).

### 다른 단계 화면 (4단계 밖)
앱 바와 head 면(운송장 칸 + 진행 노선)은 모든 단계에서 같다. 작업 영역만 바뀐다.

- **1·2단계 공고 탐색·선택** (`SearchScreen`, `SelectScreen`, 백엔드는 수집기 `collector/`): 판정 기록(JudgeLog)과 같은 줄 문법의 `NoticeLog`. R번호 자리에 공고번호(고정폭), 판정 도장 자리에 마감까지 남은 날(`D-n`, 고정폭)과 마감 일시. 카드 타일로 늘어놓지 않는다.
  - **1단계**: 작업 영역 split. 왼쪽 NoticeLog(체크 칸, 탭 "찾은 공고 · 살펴볼 공고"), 오른쪽 검색 조건 칸(플랫폼 선택 원, 포함 · 제외 키워드, 검색 공고 수 · 조회 기간(고정폭), 업무구분 체크). 검색은 보조 버튼이고, 주요 버튼은 "고른 공고 살펴보기" 하나. 마감 3일 이내는 StateText check "마감 임박"(색만으로 알리지 않는다).
  - **2단계**: 왼쪽 NoticeLog(선택 원, 줄마다 "받음 · 파일 n개" / "아직 받지 않음"), 오른쪽 고른 공고 칸(라벨 · 값 줄, 공고 원문 열기 · 첨부파일 받기 보조 버튼, 첨부 목록은 FormatTag, 모르는 형식은 점선 "?"). 첨부를 받아야 주요 버튼 "이 공고로 파일 업로드"가 켜진다.
  - 목록 API에 없는 값(사업금액 · 공동수급)은 운송장 칸에 "공고문 확인 전"(ink-3)으로 비워 둔다. 아직 고른 공고가 없으면 운송장 칸 대신 한 줄 안내.
  - 수집기가 꺼져 있으면 Callout error(무엇을 실행하면 되는지)와 "예시 결과 보기"를 둔다. 예시 · 데모(가상) 결과는 Callout note로 밝힌다.
- **3단계 파일 업로드** (`UploadScreen`, 2026-12-03 개편): 작업 영역 `halves`(1 : 1)에 **두 칸**(`SourcePanel`). 두 방법은 같은 무게라 폭을 똑같이 나눈다. 위쪽에 이미 공고 탭이 있으므로 화면 안에 탭을 또 두지 않고, 칸 머리의 라디오로 "하단 주요 버튼이 시작할 쪽"을 고른다. 골라진 칸만 ink 테두리 + 왼쪽 track 3px 선, 머리 오른쪽 상태(track-ink). 안 골라진 칸은 흐리게 하지 않는다. 파일을 올리면 왼쪽, 폴더 공고를 체크하면 오른쪽이 저절로 골라진다(안 골라진 쪽의 파일 · 체크는 지우지 않음).
  - 왼쪽 **파일로 공고 1건**: FileDrop(`embedded`: 파일이 있으면 놓을 자리를 한 줄로, 파일 목록만 안에서 스크롤) + 아래 "분석할 공고"(`ChosenNotice`, 칸 안의 부분이라 위쪽 구분선 + 작은 라벨. 2단계 공고면 공고명 · 번호 · 기관 · 공고일시 · 마감 고정, 직접 올렸거나 2단계 파일을 모두 뺐으면 분석 공고명 입력칸). 읽지 못한 파일은 파일 줄에 이유, 하단 바에 "올리지 않는 파일 N개(그 파일의 요건은 빠짐)".
  - 오른쪽 **폴더의 공고 여러 건**(`FolderPanel` + `useFolderBatch`): 머리 설명 문장에 읽는 폴더를 팀 설정 값 그대로(`06_성능테스트`, 고정폭 칸, 마우스를 올리면 전체 경로) + "팀 설정에서 바꾸기"(설정 팝업 팀 설정 탭). 하위 폴더 하나가 공고 하나(`GET /records/folder/groups`), 줄 이름에서 폴더 접두어를 뗀다. "다시 읽기" 버튼 없이 화면에 들어올 때 · 앱 창으로 돌아올 때 · 설정 팝업을 닫을 때 다시 읽고 체크는 이름으로 유지. 새 공고 중 기록이 없고 읽을 파일이 있는 것만 미리 체크(2단계에서 공고를 골라 왔으면 미리 체크하지 않음). 폴더가 없거나 자료 폴더를 정하지 않았으면 목록 자리에 Callout empty(폴더 이름 칸만 fail 테두리), 칸 높이는 그대로.
  - **시작 버튼은 하단 바 하나**: "적합 판정 시작"(파일) / "N건 적합 판정 시작"(폴더, `POST /records/folder` + `POST /records/start`로 공고마다 위쪽 탭을 연다). 나라장터에서 2건 이상 고른 경우는 2단계에서 바로 4단계로 가서 이 화면이 없다.
  - **준비 안내는 하단 바 한 줄**: 화면에 들어올 때 · 창으로 돌아올 때 · 설정 팝업을 닫을 때 `GET /startup`으로 미리 확인해(`useReadiness`) 할 일이 남았으면 하단 바 왼쪽에 fail 글자 한 줄 + "설정에서 확인", 기초 정리 중이면 회전 아이콘 + "설정에서 보기", 주요 버튼은 끈다. 누를 때의 확인(`ensureReady`)과 시작 오류도 같은 줄(길면 자르고 마우스를 올리면 전체). 작업 영역에 오류 상자를 끼우지 않아 칸 높이가 바뀌지 않는다.
  - 파일은 "올릴 준비"이고 받지 않는 형식의 파일에는 형식 태그를 지어 붙이지 않고 점선 "?"를 둔다.
- **4단계 처리 중** (`JudgingScreen`): AgentProgress 하나를 작업 영역 폭 전체로 위에서부터 둔다. 첫 진행 알림이 오기 전에도 9줄을 "대기"로 그려 두어 칸 높이가 늘어나지 않게 한다. 진행 중에는 하단 바 오른쪽에 보조 버튼 **`분석 취소`**(`POST /records/{id}/cancel`, 취소 시 Callout note + "같은 파일로 다시 분석")와 **`다른 공고 병렬 분석`**(새 크롬 탭 열기)을 둔다. 끝나면 완료 안내 칸(`MovingOn`)을 1.5초 보여 준 뒤 근거 화면으로 넘어간다. 실패하면 Callout error에 분석기가 준 이유를 적는다. 끝난 단계마다 오른쪽에 걸린 시간(고정폭), 다 끝나면 머리에 전체 시간(Agent Progress 참조).
- **5단계 판단 보고서** (`ReportScreen`, 데이터는 분석 백엔드의 판정 보고서와 최종 판정. 기록이 없으면 `mock/judgment.ts` 예시): 본문 최대 960px. 2026-12-01 분석 백엔드 구조로 바뀜(이전: 검증 · 비검증 · 지난 제안서 · 필수서류 탭과 값 승인). **화면 = 인쇄 순서**:
  - 머리: 공고명, 자동 판정 도장과 **최종 판정 도장**(저장 전이면 점선 "최종 판정 전"), 분석 · 검토 시각, 최종 판정 이유.
  - 1 판정(VerdictSummary, 출처 칩 하나씩) → 2 자격에서 걸린 것(미충족 · 확인 필요 · 충족·미증명 표: 번호 | 요구 | 상태 | 이유) → 3 평가 예상(정량 표: 예상 / 배점, 정성: 강점 · 부족한 점 · 질문 · 내 평가와 메모) → 4 제출 준비(분류별 체크리스트, 화면은 8줄 + "모두 보기", 인쇄는 전부) → 5 활용 정보(백엔드 5분류 탭, 인쇄는 다섯 분류를 차례로) → 6 확인할 것(분석기가 남긴 문제, 분석 시각 · 걸린 시간 · AI 호출 수).
  - 절 하나 = 1px rule 칸, 머리에 고정폭 절 번호 · 17px 제목 · 덧붙임(ink-3). 표는 field 머리 줄 + rule 괘선. 인쇄할 때 큰 절을 통째로 다음 쪽으로 넘기지 않고 자연스럽게 이어지며, 절 머리 · 소제목(`break-after-avoid`)과 개별 항목 · 표 행(`break-inside-avoid`)만 끊기지 않게 한다.
  - 스크롤 상자는 `scrollbar-gutter: stable` 로 탭을 바꿔도 본문이 흔들리지 않게 한다.
  - 내보내기는 **PDF만**(인쇄). 인쇄하면 앱 바 · 공고 머리 · 탭 목록 · 하단 바가 빠지고 **네 탭이 차례로**(탭마다 제목, 새 쪽에서 시작) 담긴다.

### 단계 밖 화면 (공고 분석 시작, 처음 실행 · 설정, 분석 기록)
공고 한 건의 단계가 아닌 화면은 `PageFrame`을 쓴다: 앱 바 → head 면(운송장 칸 · 진행 노선 대신 17px 제목 · 13px 설명, 오른쪽에 라벨 붙은 값 칸 하나) → 작업 영역 → 하단 바. 앱 바의 "공고 분석" · "분석 기록" · "설정" 메뉴로 연다.

- **공고 분석 시작** (`#/start`, `screens/start/`): 기본 진입 화면. 작업 영역 page(전체 폭, `scrollbar-gutter: stable`) 상단에 Callout note 하나와 좌·우 2단 시작 카드(`1단계부터 시작 · 공고 탐색` | `3단계부터 시작 · 파일 바로 업로드`)를 둔다. 카드 안 미니 5단계 노선은 `bg-field` 면에 `TrackBar` 문법을 따르고, 두 카드의 시작 버튼은 대등한 Secondary 버튼으로 맞춘다.
- **처음 실행 확인 · 설정** (`#/setup`, `screens/setup/`): 화면이 켜질 때 `POST /startup`으로 확인해 로그인 · 자료 폴더 · 팀 설정 중 사람이 할 일이 남았으면 여기로 온다. 작업 영역 split. 왼쪽 **준비 순서**: 진행 노선 문법을 세로로 쓴 네 줄(AI 로그인 → 자료 폴더 → 팀 설정 → 회사 자료 기초 정리). 지나온 줄과 현재 줄만 파랑 점 · 선, 현재 줄 이름은 track-ink, 차례가 아닌 줄은 `ink/45` 윤곽 점. 줄마다 상태 글자는 **판정이 아니므로 상태색 · 도장을 쓰지 않는다**(✓ 됨 ink-2 · ⓘ 할 일 ink · 대기 ink-3, 기초 정리가 도는 동안만 파랑 회전 "정리 중"). 그 자리에서 할 일을 보조 버튼으로(Claude 로그인, 기초 정리 시작). 기초 정리 진행은 아래 AgentProgress. **확인은 저절로 한다**("다시 확인" 버튼 없음, 2026-12-03): 로그인이 안 된 동안은 4초마다(로그인 버튼을 눌렀는지와 상관없이, 로그인 줄에 회전 아이콘과 "로그인을 마치면 자동으로 다음 단계로 넘어갑니다"), 준비가 덜 됐으면 앱 창으로 돌아올 때, 기초 정리가 도는 동안은 2초마다, 분석기에 닿지 못하면 5초마다 다시 연결(오류 줄에 "지금 다시 연결" 하나만). 오른쪽 **내 컴퓨터 설정**: 백엔드 `fields`로 그린 TextField, 폴더 칸은 오른쪽에 "폴더 고르기"(백엔드가 이 컴퓨터의 폴더 창을 연다. 브라우저는 실제 경로를 주지 않음), 입력하는 동안 확인해 라벨 오른쪽에 "✓ 폴더 있음"(ink-2)을 함께 두고 오류는 fail 문구. 칸 설명은 부드러운 말투(~예요)로 화면에서 바꿔 보여 준다(`setup.ts` FIELD_COPY). 저장은 field 면 아래 줄의 보조 버튼. 주요 버튼은 하단 바의 "공고 분석 시작"(네 가지가 다 되면 켜짐). 준비 순서 1번 AI 로그인 줄은 로그인돼 있으면 보조 버튼 "로그아웃"(계정을 바꿀 때): 누르면 `LogoutDialog`(Dialog compact, "AI 로그아웃", 이 컴퓨터의 Claude Code 전체가 풀린다는 안내, 취소 · 주요 버튼 "로그아웃")로 확인받고, 끝나면 1번 줄이 "할 일"로 바뀌어 자동 확인이 다시 돈다. 기초 정리가 도는 동안은 버튼을 끄고 "기초 정리가 도는 동안은 로그아웃할 수 없습니다"를 적는다(분석이 도는 중이면 백엔드가 409로 막고 오류 줄에 이유, 2026-12-03). 준비 순서 3번 팀 설정 줄은 검사 결과만 두고, 오른쪽 보조 버튼 "팀 설정 열기"(문제가 있으면 "팀 설정 고치기")로 팀 설정 탭에 보낸다.
- **설정 탭 · 팝업** (`SettingsTabs`, `SettingsDialog`): 헤더 "설정"을 누르면 현재 작업 화면을 벗어나지 않고 대형 평면 팝업(`ui/Dialog`, 우상단 × · Esc 닫기)으로 연다. head 면 아래 sheet 면에 밑줄 탭(ui/Tabs) 셋: "준비 확인 · 내 컴퓨터 설정" | "팀 설정" | "공고 수집". 직접 URL(`#/setup`, `#/team`, `#/collect`)로 들어오면 `PageFrame` 전체 화면으로 연다. head 제목은 모두 "설정".
- **팀 설정** (`#/team`, `screens/team/`): 작업 영역 page(전체 폭, `scrollbar-gutter: stable`)에 묶음 칸 셋을 쌓는다. 묶음은 바꿨을 때 생기는 일로 나눈다: 판정 기준(다음 분석부터) · 자료 읽기(기초 정리를 다시 함) · 평가 연결 키워드(모두 펼쳐 둠). 묶음 머리에 "바꾼 항목 n / m"(고정폭), head 값 칸에 "기본값에서 바꾼 항목". 칸은 백엔드 `fields`의 input 종류대로: 한 줄 · 숫자 = TextField, 긴 글(판단 기준 메모) = TextField `rows`, 단어 목록 = 쉼표로 나눠 쓰는 TextField(태그 입력 부품은 아직 없음), 역할 · 묶음별 값 = 칸 이름 아래 2열 TextField, 원본 증빙 = 줄마다 TextField + ChoiceGroup + "빼기". 기본값과 다르면 칸 오른쪽에 "기본값으로" 보조 버튼과 안내 끝에 "기본값에서 바뀜". 자료 읽기 항목을 바꾸면 맨 위 Callout note로 기초 정리를 다시 한다고 알린다. 역할 폴더가 자료 폴더에 없다는 확인 문구는 오류가 아니라 그 역할 칸 아래 안내로 둔다. 주요 버튼은 하단 바의 "팀 설정 저장".
- **분석 기록** (`#/history`, `screens/history/`): `GET /records`를 최근 것부터. Record Log 하나(최대 1200px). 기록을 누르면 그 기록이 와 있는 단계로 연다(실행 중 · 오류 → 4단계 처리 중, 사람 판단 대기 → 4단계 판정, 검토 완료 → 5단계 보고서). 이때 운송장 칸은 기록 이름으로 공고명만 채우고 나머지는 "공고문 확인 전", 진행 노선 시각은 분석을 시작할 때 브라우저에 저장해 둔 실제 시각(`app/recordStamps.ts`). 없으면 비워 두고 예시 시각을 쓰지 않는다.

### 시연 (데모데이 2026-12-05)
설계 기준은 노트북 한 화면이지만, 시연은 프로젝터로 한다. 1920px 화면에서 브라우저를 **125%**로 확대해 보여 준다(CSS 폭 1536px). 150%(CSS 1280×720)도 레이아웃은 유지되지만 작업 영역이 좁다. 두 배율 모두 2026-11-29 실측했다.

## Elevation & Depth

그림자를 쓰지 않는다. 깊이는 명도 단계와 괘선으로만 만든다: 어두운 앱 바 → 중간 톤 head → 회색 ground 위 흰 sheet 칸. 칸은 1px rule 테두리로 바탕에서 떨어지고, 안쪽은 1px 괘선과 field 면으로 나뉜다.

### Named Rules
**The 종이 한 장 Rule.** 모든 면은 평평한 서식이다. 떠 있는 카드, 그림자, 흐림 효과를 쓰지 않는다. 겹침이 필요하면 괘선과 면 색으로 푼다.

## Shapes

모서리는 거의 직각이다. 상태 배지와 안내 줄은 0px(도장 칸), 출처 칩·형식 태그·입력칸은 2px, 버튼과 앱 바 링크는 4px. 둥근 모양은 진행 노선의 점과 선택 원(radio) 둘뿐이다. 테두리는 모두 1px이고, 굵은 선은 진행 노선(3px)과 처리 진행 막대(3px), 활성 탭 밑줄(2px), 노선 점 테두리(2px)뿐이다. **점선은 "없음"에만 쓴다**: 자료 없음 도장, 출처 없음 칩, 빈 상태 안내 줄. 파일 놓을 자리처럼 관례상 점선을 쓰는 자리도 실선(control)으로 그린다.

## Components

기초 컴포넌트는 shadcn/ui를 쓰지 않고 자체로 둔다(`Button`, `TextField`, `FormatTag`, `Callout`). shadcn 기본값(둥근 모서리, 그림자, 링 포커스)을 이 서식 언어로 덮어쓰는 비용이 직접 만드는 비용보다 크다고 판단했다(2026-11-29).

### Buttons (`Button.tsx`, `<a>`에는 `buttonClass()`)
- **Shape:** 작게 둥근 모서리 (4px)
- **Primary:** 남흑 잉크 바탕에 흰 글자, 높이 40px, 좌우 16px, 15px 600, 오른쪽 화살표 아이콘. 화면마다 하나("참여 판단 보고서로")만 둔다.
- **Hover / Focus:** 주요 버튼은 바탕이 잉크 85%로 옅어진다. 보조 버튼은 field 면. 모든 포커스는 2px 파랑 윤곽, 2px 띄움. 예외: 처리 기록 줄은 선택(파랑 윤곽)과 구분되도록 2px 잉크 윤곽을 안쪽에 그린다.
- **Secondary:** 흰 바탕, control 1px 테두리, 높이 36px, 좌우 12px, 14px 600, 앞에 아이콘("원문 열기", "판정 근거로").
- **Disabled:** 45% 불투명, not-allowed 커서.

### Text Field (`TextField.tsx`)
11px 라벨(ink-2)이 입력칸 위에 붙는다(운송장 칸과 같은 문법). 높이 36px, 2px 모서리, control 테두리. 번호·날짜·금액은 `mono`로 고정폭. 앞쪽 기준 경로 접두사(`prefix`, field 면 고정폭)와 오른쪽 보조 버튼 하나(`trailing`, 예: "폴더 고르기")를 붙일 수 있다. 오류는 fail 테두리와 그 아래 12px 600 fail 문구, 안내는 12px ink-3. 오류가 없을 때 확인 문구(`confirm`, 12px ink-2, 예: "✓ 폴더 있음")는 라벨 오른쪽에 함께 두어 안내(`hint`)를 가리지 않는다. 오류 문구는 무엇을 하면 되는지 적는다("사유를 입력하세요. 출처 대신 기록됩니다."). 고정폭(`mono`) 칸이라도 placeholder 는 본문 글꼴이다.

### Callout (`Callout.tsx`)
0px 모서리 안내 줄. 아이콘 + 14px 600 제목 + 13px 설명 + 오른쪽에 보조 버튼 하나.
- **empty:** missing-soft 바탕, missing 점선. "없음"을 숨기지 않는다.
- **error:** fail-soft 바탕, fail 실선, `role="alert"`. 무엇이 잘못됐고 무엇을 하면 되는지 적는다.
- **note:** field 바탕, rule 실선. 판정과 무관한 안내.

### Dialog (`Dialog.tsx`)
작업 중인 화면을 벗어나지 않고 여는 평면 서식 팝업. 그림자와 흐림(blur) 효과를 쓰지 않고 단색 반투명 가림막(`ink/45`)과 1px `ink` 테두리(`rounded-xs`)로 구분한다. 구조는 `PageFrame`과 같은 `head` 면(제목 · 설명 · 선택적 값 칸 + 우상단 36×36 `×` 닫기 버튼) → 선택적 `subHeader`(탭 줄) → `ground` 본문 → 하단 `StepBar`. `wide`(최대 1160px, 설정 창)와 `compact`(최대 640px) 두 크기. `Esc` 키와 바깥 클릭으로 닫히며 닫힐 때 원래 포커스로 돌아간다.

### Agent Progress (`AgentProgress.tsx`)
에이전트가 처리하는 동안의 화면. 처리 이력(HistoryRow)과 같은 줄 문법으로 한 줄씩 쌓인다: 고정폭 시각 | 상태 아이콘(완료 체크 ink-2, 진행 중 파랑 회전) | 처리 이름 + 대상. 머리 아래 3px 진행 막대(track, 남은 길 ink/20)와 "요건 5 / 9"처럼 셀 수 있는 수만 보여 준다. 셀 수 없으면 막대를 그리지 않는다. 회전 아이콘은 `prefers-reduced-motion`에서 멈춘다(진행은 글자로 전달된다). 끝난 단계는 줄 오른쪽 끝에 걸린 시간(`took`, 고정폭 12px ink-2), 다 끝나면 머리 오른쪽에 "전체 1분 33초"(`total`). 걸린 시간은 백엔드 진행 알림의 시각으로 잰 값이고 지어내지 않는다.

### File Drop (`FileDrop.tsx`)
3단계 업로드. 놓을 자리는 control 실선 + field 면, 끌어 오는 동안만 track 윤곽 + track-soft. 받는 형식을 FormatTag로 나열하고 보조 버튼 "파일 고르기"를 둔다. 파일 줄: 형식 태그 | 파일명 | 크기(고정폭) | 상태 | (빼기). 상태는 올릴 준비(파일 올림 아이콘, 어디서 온 파일인지) · 읽는 중 · 추출 완료 · 읽지 못함. 읽지 못한 파일은 fail 글자와 경고 아이콘으로 원인과 할 일을 적는다. `onRemove`를 주면 줄 끝에 "빼기"(줄 높이에 맞춘 밑줄 글자 버튼)가 생기고, 올리는 동안(`disabled`)은 더하기 · 빼기를 막는다. `embedded`(3단계 칸 안): 바깥 테두리 · 여백 없이, 파일이 있으면 놓을 자리를 한 줄("파일을 더 끌어 놓거나" + 작은 "파일 고르기")로 줄이고 파일 목록만 안에서 스크롤한다.

### Format Tag (`FormatTag.tsx`)
원본 파일 형식(HWP · HWPX · PDF · DOCX · XLSX · XLSM · TXT, 그리고 2단계 공고 첨부의 ZIP), Mono 11px 600, field 바탕. 출처 칩의 맨 앞 칸이거나, 단독(`standalone`)이면 1px rule 테두리와 2px 모서리. **형식을 모르면**(`format` 없음: pptx 등) 형식을 지어 붙이지 않고 점선 missing 테두리의 "?"(없음)를 그린다. 2단계 첨부 목록과 3단계 파일 줄이 이 한 부품을 쓴다.

### Field Row (`FieldRow.tsx`)
라벨 · 값 한 줄(`<dl>` 안). 왼쪽 88px 칸에 11px 라벨(FieldLabel), 오른쪽에 14px 값과 덧붙임(출처 칩 등)을 위에서 아래로. 줄 여백 10px 20px, 줄 사이 1px rule. 값이 없으면 "공고일 없음"처럼 ink-3 글자로 비어 있다고 적는다("—"로 메우지 않는다). 3단계 "읽어 낸 공고 정보"와 2단계 "고른 공고" 칸이 함께 쓴다.

### Chips (출처 칩)
- **Style:** 높이 24px, 2px 모서리, rule 테두리, 흰 바탕. 세 부분: field 면의 형식 태그(고정폭 11px) | 파일명(잘리지 않음) | 위치(ink-3, 좁으면 말줄임).
- **State:** hover 시 테두리와 글자가 ink로 짙어진다. 출처가 없으면 숨기지 않고 점선 "출처 없음" 칩(missing-soft 바탕, missing 글자)을 보여 준다.

### Status Badge (도장)
- 0px 모서리, 1px 상태색 테두리, 상태색 글자, 14px 원형 상태 아이콘 + 글자 12px 600, 높이 22~24px. 크기 `lg`(높이 40px, 17px 700, 아이콘 20px)는 4단계 판정 띠의 자동 판정 하나에만 쓴다(화면에서 가장 먼저 읽혀야 하는 도장).
- 적합·확인 필요는 흰 바탕, 부적합만 fail-soft로 채움, 자료 없음은 점선 테두리, 중립(plain)은 missing 회색 실선 테두리.
- 색조는 이 다섯뿐이다. front 판정 코드(`verdict`)를 주면 아이콘과 글자가 정해져 있고, 백엔드가 주는 한글 상태를 찍을 때는 `tone` · `label`(값 그대로) · `icon`을 넘긴다.
- 백엔드 값 → 색조 · 아이콘은 `src/app/judgment.ts` 한곳에서 정한다. 요구 상태: 충족·증명 ok ✓ · 충족·미증명 cond ! · 미충족 fail ✕ · 확인 필요 check ? · 제출 준비 plain 📋 · 해당 없음 plain ⊘. 판정: 권장 ok ✓ · 조건부 권장 cond ! · 비권장 fail ✕. 사업 영역: 적합 ok · 일부 적합 cond · 부적합 fail · 확인 필요 check.

### Choice Group (`ChoiceGroup.tsx`)
가로로 놓인 선택 원 묶음(브라우저 라디오, `accent-ink`, 방향키 · Space). 위에 11px 칸 라벨(legend), 고른 글자만 ink 600, 나머지 ink-2. **처음에는 아무것도 고르지 않는다**(미리 골라 두지 않는다). 오류는 아래 fail 12px 600 한 줄. 판정 상태색을 쓰지 않는다(고르는 행위는 상태가 아니다). 4단계 최종 판정과 정성 평가 상 · 중 · 하가 쓴다.

### Verdict Summary (`VerdictSummary.tsx`)
판정 요약: 자동 판정을 만든 이유 목록과 조건부일 때 할 일. 이유 한 줄 = 번호(고정폭 ink-3) · 규칙(14px 600) · 도장(sm, 요구 상태나 사업 영역 판단) · 오른쪽 끝 "AI 판정"/"코드 판정"(11px ink-3), 그 아래 대상(12px ink-2, 두 줄까지) · 설명(13px), 그리고 "공고" · "회사" 출처 칩 줄. 출처가 없으면 점선 칩에 이유를 적는다("원문 위치 없음", "회사 근거 없음"). 4단계 결론 칸과 5단계 보고서 1절이 같이 쓴다. 백엔드는 조건부 권장일 때 두 목록에 같은 항목을 주므로, 같으면 "판정 이유 · 확인할 것" 한 묶음으로 합쳐 두 번 보이지 않게 한다(`app/judgment.ts` reasonGroups, 2026-12-01).

### Card Differences (`CardDifferences.tsx`)
회사 카드의 "다른 자료와 값 차이". 머리 줄은 diff ! 아이콘 · "다른 자료와 값 차이"(StateText diff) · 오른쪽 끝 범례("카드에 쓴 값", diff-soft + 왼쪽 diff 선 견본). 그 아래 항목마다 한 줄: 왼쪽 열 항목 이름(12px 600 ink-2, 4.5rem) | 오른쪽 값들. 항목 사이는 rule 괘선. **카드에 쓴 값은 diff-soft 바탕 + 왼쪽 3px diff 선 + 12px 600 ink**, 다른 자료의 값은 12px ink-2. 값마다 바로 아래 줄에 출처(11px ink-3, 파일 이름 · 짧은 위치 "표 37" · "1쪽 표 1", 넘치면 말줄임, 마우스를 올리면 전체 경로 · 위치). 차이 종류("표기 차이" 등)는 머리 줄과 겹쳐 쓰지 않는다. 판정 상태색이 아닌 값 차이 전용 보라(diff)를 쓴다. 4단계 판정 근거(ItemPanel)와 5단계 활용 정보가 같이 쓴다(`app/judgment.ts` differenceRows, 2026-12-03). 카드 아래 출처 칩은 카드의 출처를 모두 보인다. 다른 값은 같은 폭의 투명 선으로 줄을 맞춘다. **인쇄(PDF 내보내기)**: 브라우저가 "배경 그래픽"을 끄면 바탕이 지워져도 왼쪽 선이 남아 구분된다. 배경 그래픽이 켜져 있으면 바탕도 그대로 인쇄된다(`print-color-adjust: exact`).

### Final Decision Dialog (`screens/judge/FinalDecisionDialog.tsx`)
4단계 하단 `StepBar`의 "저장하고 보고서로"를 누를 때 열리는 `Dialog(compact)` 팝업. 공통 하단 바를 얇게 유지하면서 사람이 최종 판정을 고르는 유일한 자리다. 상단 `field` 띠에 "자동 판정 · 참고 의견"(도장), 아래 `sheet` 칸에 "최종 판정"(ChoiceGroup, 처음 비어 있음)과 "이유"(TextField 전체 폭, 자동 판정과 다르게 고르면 라벨이 "이유 · 자동 판정과 달라 꼭 적습니다"로 바뀌고 비우면 오류), 하단 `StepBar`에 취소 · 주요 버튼 "저장하고 보고서로". 고르지 않거나 이유가 빠지면 저장하지 않고 그 칸에 오류를 적는다.

### My Rating (`screens/judge/MyRating.tsx`)
정성 평가 항목 하나에 대한 사람의 판단: ChoiceGroup "내 평가"(상 · 중 · 하) + TextField "메모". 4단계 평가 항목 근거 칸 맨 아래 field 면에 둔다(파랑을 쓰지 않는다). 비워 둬도 되고, 최종 판정을 저장할 때 함께 저장된다.

### Cards / Containers (작업 칸)
- **Corner Style:** 직각 (0px)
- **Background:** sheet, ground 위
- **Shadow Strategy:** 없음 (Elevation & Depth 참조)
- **Border:** 1px rule
- **Internal Padding:** 근거 칸 20px, 목록 16px

### Navigation
- **App bar:** 높이 36px, band 바탕, 좌우 20px, 13px. 왼쪽에 회사 이름(600, 건물 아이콘)과 소형 링크(band-ink-2). 링크 hover는 band-2 면과 band-ink 글자, 4px 모서리. 제품 이름은 정해지지 않았으므로 쓰지 않는다. 링크는 실제 이동할 수 있는 "공고 분석"(#/start) · "분석 기록"(#/history) · "설정"(#/setup)만 두고 아이콘을 앞에 둔다.
- **Filter tabs:** 14px 600 글자 + 고정폭 건수. 건수가 둘이면 "꼭 볼 것 / 전체"(예: 자격 요구 `16 / 245`)를 둘 다 같은 고정폭으로 찍는다(`part`). 활성은 ink 글자와 2px ink 밑줄, 비활성은 ink-3. 탭 사이 20px.

### Waybill Header · Notice Tab Bar (`NoticeTabBar.tsx`, signature)
크롬 탭형 멀티 공고 바. 기존 공고명 한 줄(`WaybillHeader`) 자리를 그대로 대체해 세로 높이를 늘리지 않으면서 여러 공고를 병렬로 분석 · 전환할 수 있다. 활성 탭은 `border-t-2 border-t-track` + `bg-head`로 아래 진행 노선과 자연스럽게 이어지고, 비활성 탭은 `bg-ground`로 구분한다. 탭마다 실행 중(파랑 회전 + `6/9` 단계) · 완료(판정 도장) · 실패 아이콘을 실시간으로 표시하며, 오른쪽 `+ 새 공고` 버튼으로 새 탭을 열어 병렬 분석을 시작한다. (`<button>` 중첩을 피하기 위해 탭 선택 버튼과 `×` 닫기 버튼은 형제 요소로 둔다.) 스토리북처럼 워크스페이스 상태가 없을 때는 기존 `WaybillHeader`로 폴백한다.

### Track Bar (signature)
5단계 진행 노선(탐색·선택·업로드·판정·보고서). 3px 선과 12px 점. 지나온 단계와 현재 단계는 파랑으로 채운 점, 앞으로 갈 단계는 `ink/45` 윤곽 점과 `ink/20` 선, 3단계부터 바로 시작해 건너뛴 단계(1·2단계)는 `missing` 점선 원과 점선 연결선("건너뜀"). 현재 단계는 파랑 노선이 거기서 멈추는 것과 단계 이름(track-ink)으로만 표시한다. 별도 면이나 상자를 씌우지 않는다. 노선 아래 한 줄에 번호 · 단계 이름 · 고정폭 처리 시각과 메모를 함께 둔다(시각이 잘리지 않도록 4·5단계 진행 노선에는 판정 도장을 넣지 않고, 판정은 본문 판정 띠·보고서 머리에서 보여 준다). 노선의 파랑과 판정 상태색은 섞지 않는다.

### Verdict Banner (`screens/judge/VerdictBanner.tsx`)
4단계 작업 영역 맨 위, 두 칸에 걸친 판정 띠. 아래 판정 기록 · 근거 칸이 세로로 넉넉히 보이도록 운송장 칸 문법(인라인 라벨 + 값 + rule 세로 괘선)의 **얇은 한 줄**로 네 칸을 둔다: "자동 판정 · 참고 의견"(StatusBadge **md**) | "판정 이유 n"(규칙 이름을 번호와 함께 한 줄로, 설명 · 출처는 아래 결론 탭) | "최종 판정 · 사람"(sm 도장 + 검토자 · 시각, 저장 전이면 점선 "최종 판정 전") | "분석 시간"(고정폭 14px, 백엔드 `report.timing` + 소형 보조 버튼 "다시 분석"). "단계별"(`aria-expanded`)을 펼치면 아래 field 면 한 줄에 단계마다 걸린 시간, 다시 쓴 단계는 "저장된 결과". 사람이 판정을 정하는 곳은 여전히 4단계 Final Decision Dialog 하나다. 실제 기록이면 분석 시간 옆에 `Button size="sm"` "다시 분석"(같은 공고 파일로 새 기록을 만들어 처리 중으로, 이전 기록은 그대로). 판정 근거가 빈약할 수 있다는 백엔드 경고는 5단계까지 미루지 않고 왼쪽 칸 맨 위에 둔다(`app/judgment.ts` reportChecks): 회사 자료 기초 정리 없이 분석됐으면(environment_built_at 비어 있음) Callout error "회사 자료 없이 나온 판정입니다" + 다시 분석, problems · 기초 정리 실패 메모는 Callout error "판정 전에 확인할 것 n건", 분석 직전 자동 갱신은 Callout note. 보고서의 AI 미실행 · 거절이 있으면 Callout error "판정이 불완전합니다"와 같은 버튼을 둔다(그 부분은 AI 없이 정해졌으므로 숨기지 않는다). 팀 판단 기준 메모가 있으면 판정 요약 칸 아래 field 면 칸과 5단계 1절 아래에 "AI가 참고한 판단 기준 메모"로 남긴다.

### Judge Log (`screens/judge/JudgeLog.tsx`, signature)
탭 안을 백엔드 분류(참가 자격, 제출 서류 …)로 묶어 쌓는 판정 기록. 묶음 줄은 ground 면에 12px 600 이름과 건수. **덜 중요한 묶음(제출 준비 · 해당 없음 · 가격 · 기타 · 안내)은 접어 두고** 머리(펼치기 / 접기, `aria-expanded`)를 누르면 펼친다. 각 줄에 번호(고정폭), 요구 문장(두 줄까지), 상태 도장(요구) 또는 점수 · "내 평가 하"(평가 항목). 선택한 줄은 track-soft 바탕 + 1px 안쪽 파랑 윤곽 + R번호 track-ink. 키보드(Enter, Space)로 고를 수 있고, 키보드 포커스는 2px 잉크 윤곽이라 선택과 겹쳐도 구분된다. 선택한 줄은 처음 그릴 때부터 목록 안에 보이도록 목록만 스크롤한다(`scrollIntoView`는 창까지 움직여 머리를 가리므로 쓰지 않는다).

### Notice Log (`NoticeLog.tsx`)
1·2단계 공고 목록. 열은 `20px | 176px | 1fr | 112px`(체크 · 공고번호 · 공고명과 기관 · 입찰 마감). 줄 전체가 버튼이고 `aria-pressed`로 체크 · 고름을 알린다. 체크 칸(2px 모서리)과 선택 원은 고르면 파랑으로 채운다(선택에만 파랑). 선택한 줄은 RequirementLog와 같은 track-soft 바탕 + 1px 안쪽 파랑 윤곽. 공고명 아래 12px ink-3 줄에 기관 · 업무구분 · 찾은 키워드 · 상태 글자.

### Record Log (`screens/history/RecordLog.tsx`)
분석 기록 목록. 판정 기록 · 공고 목록과 같은 줄 문법(field 머리 줄 + rule 괘선 줄). 열은 `[선택 체크박스] | 104px | 1fr | 128px | 128px | 128px | 88px | 20px | [삭제 버튼]`(체크 · 넣은 시각 · 공고 이름과 파일 수 · 작성자 · 기록 번호 · 상태 · 자동 판정 · 최종 판정과 검토자 · 걸린 시간 · 화살표 · 단건 삭제), 줄 높이 64px로 맞춘다. 선택 시 NoticeLog와 같은 파랑 체크 · `track-soft` 바탕과 하단 `선택 삭제` 버튼, 삭제 전 `Dialog(compact)` 확인 팝업(`DeleteConfirmDialog`). 실행 중인 기록은 선택 · 삭제 모두 비활성이다. 상태는 백엔드 글자 그대로: 실행 중만 파랑 회전(처리 진행), 오류만 fail 글자와 경고 삼각, 나머지는 ink-2. 판정은 sm 도장, 없으면 ink-3 "없음" / "저장 전". 줄 전체가 버튼이고 열 수 없는 기록(분석 시작 전 등)은 비활성에 이유를 적는다.

### Decision Bar (`StepBar`)
화면 맨 아래 고정, sheet 바탕, 위 1px rule, 최소 높이 48px, 여백 6px 20px(주요 버튼 36px로 총 49px). 왼쪽에 한 줄 요약(고정폭 숫자), 오른쪽에 유일한 주요 버튼. 4단계에서는 "저장하고 보고서로"를 누르면 `FinalDecisionDialog`가 열린다.

## Do's and Don'ts

### Do:
- **Do** 진행 단계, 현재 위치, 선택, 포커스에만 추적 파랑(#2160c4)과 그 잉크·바림을 쓴다.
- **Do** 판정 상태는 도장 배지(0px 모서리, 상태색 테두리, 아이콘 + 글자)로 찍고, 부적합만 바탕을 채운다.
- **Do** 번호·금액·날짜·시각·건수는 JetBrains Mono 고정폭으로 쓴다.
- **Do** 모든 값 옆에 출처 칩(형식 · 파일명 · 위치)을 붙이고, 출처가 없으면 "출처 없음" 점선 칩으로 드러낸다.
- **Do** 칸 나눔은 1px 괘선(작업 영역 rule, 머리 영역 `ink/20`)으로 한다.
- **Do** 사람이 정한 것(최종 판정 · 이유 · 정성 평가)은 검토자 · 시각과 함께 기록으로 남기고, 보고서에 자동 판정과 나란히 보여 준다. 자료끼리 값이 다르면 고치는 곳은 원본 파일이다(화면에서 값을 고르지 않는다, 분석 백엔드 결정).
- **Do** 조작 요소(보조 버튼, 입력칸)의 경계는 control로 그린다.
- **Do** 글자 크기는 `text-headline`·`text-body-sm` 같은 토큰 이름으로 쓴다.

### Don't:
- **Don't** 파랑을 판정 상태, 경고, 장식 강조에 쓰지 않는다.
- **Don't** 확인 필요에 파랑, 보라, 호박을 쓰지 않는다. 확인 필요는 회청록(#3d6b70)이고, 파랑은 추적, 보라는 값 차이, 호박은 조건이 붙은 충족(조건부 권장 · 일부 적합 · 충족·미증명) 전용이다.
- **Don't** 앱 바 말고 다른 곳에 어두운 면을 만들지 않는다.
- **Don't** 최종 판정을 미리 골라 두거나, 자동 판정과 다르게 고르면서 이유 없이 저장되게 하지 않는다. 사람이 판정하는 자리는 4단계 Final Decision Bar 하나뿐이다(요구별 판정을 사람이 바꾸는 버튼은 두지 않는다: 요구 판정은 에이전트의 근거 기록이다). (2026-12-01 바뀜: 이전 규칙 "판정을 사람이 확정하는 버튼을 두지 않는다"는 분석 백엔드의 결정 "최종 판정은 사람"으로 대체)
- **Don't** 권장할 규칙이 없는데 권장 후보를 만들거나 값을 미리 골라 두지 않는다.
- **Don't** 처리 화면에 지어낸 퍼센트나 남은 시간을 보여 주지 않는다.
- **Don't** 점선을 "없음" 밖의 자리(파일 놓을 자리 등)에 쓰지 않는다.
- **Don't** 처리 기록 줄이나 후보 줄에 한쪽 막대 강조를 쓰지 않는다. 선택은 1px 안쪽 윤곽이다.
- **Don't** 그림자, 떠 있는 카드, 카드 타일 대시보드를 쓰지 않는다.
- **Don't** 제품 이름을 임시로 만들어 쓰지 않는다.
- **Don't** 상태를 색만으로 구분하지 않는다.
