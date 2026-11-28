---
name: 공고 추적 업무 도구 (제품 이름 미정)
description: 공고 한 건을 등기 우편처럼 추적하고, 에이전트 판정마다 근거와 출처를 찍어 보여 주는 운송장 서식
colors:
  track: "#e8590c"
  track-ink: "#b8460a"
  track-soft: "#fff1e7"
  ok: "#1f7a4d"
  fail: "#c42b2b"
  fail-soft: "#fde9e9"
  check: "#1d5fb4"
  missing: "#5f6672"
  missing-soft: "#f1f2f4"
  ink: "#1c2330"
  ink-2: "#4a5363"
  ink-3: "#646b78"
  ground: "#f3f4f6"
  sheet: "#ffffff"
  field: "#f8f9fa"
  rule: "#d9dde3"
  rule-strong: "#9aa1ab"
  head: "#f0eeea"
  band: "#1c2330"
  band-2: "#262e3d"
  band-ink: "#ffffff"
  band-ink-2: "#b3bccb"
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
    typography: "{typography.body}"
    rounded: "{rounded.sm}"
    padding: "0 12px"
    height: "36px"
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
  status-badge-missing:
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

색은 두 체계가 섞이지 않는다. 등기 주황은 "어디까지 왔고 지금 어디인가"(추적)에만, 상태색은 "에이전트 판정 결과"에만 쓴다. 판정은 에이전트가 내리므로 화면에는 사람이 확정하는 버튼이 없고, 근거와 출처만 드러난다. 그림자는 없고 모서리는 작다.

**Key Characteristics:**
- 흰 운송장 칸 + 1px 괘선 + 칸마다 붙은 라벨
- 고정폭 숫자(JetBrains Mono)로 찍히는 번호·금액·시각, 전역 `tnum`
- 주황은 추적 전용, 상태색은 판정 전용
- 어두운 면은 맨 위 앱 바 한 줄뿐
- 각진 도장 배지, 그림자 없음, 0~4px 모서리

## Colors

남흑 잉크와 회백색 서식 위에, 추적용 주황 하나와 판정용 상태색 네 개가 분리되어 놓인다.

### Primary
- **등기 주황 (track)**: 진행 노선의 지나온 선과 점, 현재 위치, 포커스 링. 글자가 아닌 선·점·윤곽에 쓴다.
- **짙은 주황 잉크 (track-ink)**: 주황을 글자로 써야 할 때(현재 단계 이름, 선택한 줄과 근거 칸 제목의 R번호).
- **주황 바림 (track-soft)**: 처리 기록에서 선택한 줄의 바탕, 텍스트 선택 영역. 선택된 줄은 1px 안쪽 주황 윤곽을 함께 쓴다.

### Secondary (판정 상태)
- **적합 초록 (ok)**: 적합 배지의 테두리·글자, 근거의 "증빙 있음".
- **부적합 빨강 (fail)**: 부적합 배지. 네 상태 중 유일하게 바탕(fail-soft)을 채운다.
- **확인 필요 파랑 (check)**: 확인 필요 배지, 근거의 "값 충돌". 보라에서 파랑으로 바꾼 값이다(AI 도구처럼 보이는 것을 피함).
- **자료 없음 회색 (missing)**: 점선 테두리 배지와 "출처 없음" 칩(missing-soft 바탕). 없는 자료를 숨기지 않고 비어 있음으로 보여 준다.

### Neutral
- **남흑 잉크 (ink)**: 본문 글자, 주요 버튼 바탕. 머리 영역 괘선은 이 잉크의 20% 불투명(`ink/20`)으로 긋는다.
- **잉크 2 (ink-2)**: 보조 글자, 운송장 칸 라벨, 회사 현황 값.
- **잉크 3 (ink-3)**: 표 머리, 시각, 출처 위치처럼 가장 낮은 정보.
- **바탕 (ground)**: 작업 영역 뒤 회색 바탕, 처리 기록의 묶음 줄.
- **서식 흰색 (sheet)**: 작업 칸, 배지와 칩의 바탕, 하단 결정 바.
- **필드 칸 (field)**: 표 머리 줄, 판정 이유 칸, 출처 칩의 형식 칸, 줄 hover.
- **괘선 (rule)**: 작업 영역의 모든 1px 칸 나눔.
- **굵은 괘선 (rule-strong)**: 보조 버튼 테두리, 구분 막대, 스크롤바.
- **공고 머리 (head)**: 운송장 칸과 5단계 진행 노선이 함께 놓이는 하나의 면. `#f0eeea`(베이지 회색 #d9d4cc 40%에 흰색 60%). 작업 영역 바탕(ground #f3f4f6)보다 따뜻한 쪽으로 기울어 구분된다. 이 위에서 주황 노선은 3.09:1(그래픽 기준 3:1), 현재 단계 이름(track-ink #b8460a)은 4.62:1(글자 기준 4.5:1)이다. 더 진하게 바꾸면 이 대비가 무너지니, 바꿀 때는 두 값을 다시 계산한다. (2026-11-28 Live 비교로 사용자가 선택)
- **앱 바 (band, band-2, band-ink, band-ink-2)**: 맨 위 앱 바 바탕, 링크 hover 면, 글자, 보조 글자.

### Named Rules
**The 추적색 전용 Rule.** 주황(track, track-ink, track-soft)은 진행 단계, 현재 위치, 선택에만 쓴다. 판정 상태, 경고, 강조 장식에는 절대 쓰지 않는다.

**The 두 체계 Rule.** 상태색은 판정에만 쓰고 추적색과 섞지 않는다. 상태는 색만으로 구분하지 않는다: 아이콘과 글자(적합·부적합·확인 필요·자료 없음)를 항상 함께 쓴다.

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

### Named Rules
**The 고정폭 숫자 Rule.** 공고번호, R번호, 금액, 날짜와 시각, 건수는 JetBrains Mono로 쓴다. 산문 속 숫자도 전역 `tnum`으로 자리를 맞춘다.

**The 라벨 붙은 칸 Rule.** 11px 라벨은 운송장 칸의 필드 이름으로만 쓴다. 값이 없는 장식용 머리말로 쓰지 않는다.

## Layout

최소 폭 1280px의 데스크톱 한 화면(`h-screen`)이고, 세로로 네 층이다: 40px 앱 바, head 면(운송장 칸 한 줄 + 5단계 진행 노선), 작업 영역, 하단 고정 결정 바. 스크롤은 작업 영역 안의 목록과 근거 칸에서만 일어난다.

- **운송장 칸**: `auto | 1fr | auto | auto | auto` 다섯 칸(공고번호, 공고명, 사업금액, 입찰 마감, 공동수급). 칸 안쪽 여백 10px 20px. 공고명만 늘어나고 넘치면 말줄임.
- **진행 노선**: 단계 수만큼 같은 폭 칸. 각 칸은 점과 선 한 줄, 번호와 단계 이름 한 줄, 시각과 메모 한 줄.
- **작업 영역**: 처리 기록 목록과 근거 칸이 `1.4fr : 1fr`(근거 칸 최소 460px), 칸 사이 12px, 바깥 여백 12px 20px.
- **처리 기록 열**: `52px | 1.35fr | 0.85fr | 118px | 1fr`(번호, 공고 요건, 회사 현황, 에이전트 판정, 근거 출처), 열 사이 16px, 줄 여백 10px 16px. 열은 고정하고 값만 바뀐다.
- **근거 칸**: 가운데 축으로 두 칸. 왼쪽은 공고 요구 → 판정 이유 → 처리 이력, 오른쪽은 회사 근거.
- **여백 리듬**: 20px(패널·머리 가로), 16px(목록 가로), 12px(패널 간격), 10px(줄 세로).

## Elevation & Depth

그림자를 쓰지 않는다. 깊이는 명도 단계와 괘선으로만 만든다: 어두운 앱 바 → 중간 톤 head → 회색 ground 위 흰 sheet 칸. 칸은 1px rule 테두리로 바탕에서 떨어지고, 안쪽은 1px 괘선과 field 면으로 나뉜다.

### Named Rules
**The 종이 한 장 Rule.** 모든 면은 평평한 서식이다. 떠 있는 카드, 그림자, 흐림 효과를 쓰지 않는다. 겹침이 필요하면 괘선과 면 색으로 푼다.

## Shapes

모서리는 거의 직각이다. 상태 배지는 0px(도장 칸), 출처 칩은 2px, 버튼과 앱 바 링크는 4px. 둥근 모양은 진행 노선의 점(원) 하나뿐이다. 테두리는 모두 1px이고, 굵은 선은 진행 노선(3px)과 활성 탭 밑줄(2px), 노선 점 테두리(2px)뿐이다. 자료 없음은 점선 테두리로 표시한다.

## Components

### Buttons
- **Shape:** 작게 둥근 모서리 (4px)
- **Primary:** 남흑 잉크 바탕에 흰 글자, 높이 40px, 좌우 16px, 15px 600, 오른쪽 화살표 아이콘. 화면마다 하나("참여 판단 보고서로")만 둔다.
- **Hover / Focus:** 주요 버튼은 바탕이 잉크 85%로 옅어진다. 보조 버튼은 field 면. 모든 포커스는 2px 주황 윤곽, 2px 띄움.
- **Secondary:** 흰 바탕, rule-strong 1px 테두리, 높이 36px, 좌우 12px, 14px 600, 앞에 아이콘("원문 열기").

### Chips (출처 칩)
- **Style:** 높이 24px, 2px 모서리, rule 테두리, 흰 바탕. 세 부분: field 면의 형식 태그(고정폭 11px) | 파일명(잘리지 않음) | 위치(ink-3, 좁으면 말줄임).
- **State:** hover 시 테두리와 글자가 ink로 짙어진다. 출처가 없으면 숨기지 않고 점선 "출처 없음" 칩(missing-soft 바탕, missing 글자)을 보여 준다.

### Status Badge (도장)
- 0px 모서리, 1px 상태색 테두리, 상태색 글자, 14px 원형 상태 아이콘 + 글자 12px 600, 높이 22~24px.
- 적합·확인 필요는 흰 바탕, 부적합만 fail-soft로 채움, 자료 없음은 점선 테두리.

### Cards / Containers (작업 칸)
- **Corner Style:** 직각 (0px)
- **Background:** sheet, ground 위
- **Shadow Strategy:** 없음 (Elevation & Depth 참조)
- **Border:** 1px rule
- **Internal Padding:** 근거 칸 20px, 목록 16px

### Navigation
- **App bar:** 높이 40px, band 바탕, 좌우 20px, 14px. 왼쪽에 회사·팀 이름(600, 건물 아이콘)과 링크(band-ink-2), 오른쪽에 사용자 이름. 링크 hover는 band-2 면과 band-ink 글자, 4px 모서리. 제품 이름은 정해지지 않았으므로 쓰지 않는다.
- **Filter tabs:** 14px 600 글자 + 고정폭 건수. 활성은 ink 글자와 2px ink 밑줄, 비활성은 ink-3. 탭 사이 20px.

### Waybill Header (signature)
라벨 붙은 운송장 칸 한 줄. 각 칸은 11px 라벨(ink-2) 위에 15px 600 값, 칸 사이는 `ink/20` 세로 괘선. 공고번호는 접두·접미(ink-2)와 19px 고정폭 코드로 등기번호처럼 세운다. head 면 위에 놓인다.

### Track Bar (signature)
5단계 진행 노선(탐색·선택·업로드·판정·보고서). 3px 선과 14px 점. 지나온 단계와 현재 단계는 주황으로 채운 점, 앞으로 갈 단계는 `ink/45` 윤곽 점과 `ink/20` 선. 현재 단계는 주황 노선이 거기서 멈추는 것과 단계 이름(track-ink)으로만 표시한다. 별도 면이나 상자를 씌우지 않는다. 각 단계 아래에 고정폭 처리 시각과 메모.

### Requirement Log (signature)
묶음(참가 자격, 제출 서류, 과업 요건, 평가 항목)별로 쌓이는 처리 기록. 묶음 줄은 ground 면에 12px 600 이름과 건수. 각 줄에 R번호(고정폭), 요건, 회사 현황, 판정 도장과 "근거 n건", 출처 칩. 선택한 줄은 track-soft 바탕 + 1px 안쪽 주황 윤곽 + R번호 track-ink. 키보드(Enter, Space)로 고를 수 있다.

### Decision Bar
화면 맨 아래 고정, sheet 바탕, 위 1px rule, 여백 12px 20px. 왼쪽에 에이전트 판정 시각과 건수 요약(고정폭 숫자), 오른쪽에 유일한 주요 버튼.

## Do's and Don'ts

### Do:
- **Do** 진행 단계, 현재 위치, 선택, 포커스에만 등기 주황(#e8590c)과 그 잉크·바림을 쓴다.
- **Do** 판정 상태는 도장 배지(0px 모서리, 상태색 테두리, 아이콘 + 글자)로 찍고, 부적합만 바탕을 채운다.
- **Do** 번호·금액·날짜·시각·건수는 JetBrains Mono 고정폭으로 쓴다.
- **Do** 모든 값 옆에 출처 칩(형식 · 파일명 · 위치)을 붙이고, 출처가 없으면 "출처 없음" 점선 칩으로 드러낸다.
- **Do** 칸 나눔은 1px 괘선(작업 영역 rule, 머리 영역 `ink/20`)으로 한다.

### Don't:
- **Don't** 주황을 판정 상태, 경고, 장식 강조에 쓰지 않는다.
- **Don't** 확인 필요에 보라를 쓰지 않는다. 확인 필요는 파랑(#1d5fb4)이다.
- **Don't** 앱 바 말고 다른 곳에 어두운 면을 만들지 않는다.
- **Don't** 판정을 사람이 확정하는 버튼(승인, 확정, 반려)을 두지 않는다. 판정은 에이전트가 하고, 화면은 근거와 출처를 보여 준다.
- **Don't** 그림자, 떠 있는 카드, 카드 타일 대시보드를 쓰지 않는다.
- **Don't** 제품 이름을 임시로 만들어 쓰지 않는다.
- **Don't** 상태를 색만으로 구분하지 않는다.
