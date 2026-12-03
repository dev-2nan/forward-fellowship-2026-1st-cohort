# 프론트 연결 안내 (back → front)

백엔드(`bidkit`)를 프론트 화면에 붙일 때 보는 문서입니다. 처음이면 **1~4절만** 읽고 시작하면 됩니다.
5절부터는 화면을 만들면서 찾아보는 참고입니다.

## 1. 한눈에

이 프로그램은 세 가지를 합니다.

1. **처음 실행 확인**: 화면이 켜지면 Claude Code 로그인, 자료 폴더, 팀 설정을 보고,
   회사 자료(실적·인증·인력 등)를 미리 정리해 둡니다 (= **기초 정리**, 코드에서는 "환경세팅").
2. **공고 분석**: 사용자가 공고 파일을 올리면 회사 자료와 비교해 **자동 판정**(권장 / 조건부 권장 / 비권장)과
   **이유**를 냅니다. 이유마다 공고 원문 위치와 회사 자료 위치(출처)가 붙습니다.
3. **활용 정보**: 그 공고에 들어갈 때 쓸 회사 정보를 **6개 분류(탭)** 로 정리합니다. 사용자가 원할 때 봅니다. PDF가 필요하면 보고서 화면을 인쇄합니다 (프론트. 백엔드는 파일로 내보내지 않음).

자동 판정은 참고 의견입니다. **참여 여부의 최종 결정은 사람**이 화면에서 고릅니다 (자동과 다르게 고르면 이유 필수).

### 말 정리
| 말 | 뜻 |
|---|---|
| 공고 묶음 | 공고 하나의 파일들 (공고문 + 제안요청서 등). 한 번에 올리는 단위 |
| 분석 기록 (record) | 공고 묶음 하나를 넣으면 생기는 기록. ID 예: `20261201-134049_e2b50e`. 다시 분석하면 새 기록 |
| 카드 | 회사 자료에서 뽑은 정보 한 건 (실적 하나, 인증 하나, 직원 수 …)과 그 원문 위치 |
| 기초 정리 (환경세팅) | 회사 자료 원문 폴더를 읽어 카드를 만들어 두는 일. 처음 한 번은 몇 분, 그 뒤로는 바뀐 파일만 (몇 초) |
| 자동 판정 / 최종 판정 | 백엔드가 낸 의견 / 사람이 정한 결론 |
| 작업 폴더 | 결과가 쌓이는 폴더. 팀이 공유 드라이브로 같이 씀. 프론트는 직접 읽지 않고 API로 받음 |

## 2. 화면 흐름과 API

```mermaid
flowchart TD
    open(["화면 켜짐"]) --> startup["POST /startup<br/>처음 실행 확인 (+ 필요하면 기초 정리 자동 시작)"]
    startup --> ready{"status.ready?"}
    ready -- "아니오: status.next_step을 보여 줌" --> what{"안 된 것"}
    what -- "AI 로그인" --> login["로그인 버튼 → POST /llm/login<br/>(계정 바꿀 때: 로그아웃 → POST /llm/logout)"]
    what -- "자료 폴더" --> local["설정 화면 → PUT /settings/local"]
    what -- "팀 설정" --> team["설정 화면 → PUT /settings"]
    what -- "회사 자료 기초 정리 (도는 중)" --> wait["GET /environment/progress 를 몇 초마다"]
    login --> recheck["GET /startup 다시 (몇 초마다)"]
    local --> recheck
    team --> recheck
    wait --> recheck
    recheck --> ready
    ready -- 예 --> upload["3단계 업로드: POST /records (이름 + 파일들)"]
    upload --> start["POST /records/start"]
    start --> progress["분석 중: GET /records/{id}/progress 를 몇 초마다<br/>마지막 줄 stage가 finished면 끝"]
    progress --> judge["4단계 적합 판정: GET /records/{id}/report"]
    judge --> final["최종 판정: POST /records/{id}/reviews"]
    judge --> tabs["5단계 보고서 탭: 같은 report의 useful (6개 분류)"]
    final --> export["PDF: 보고서 화면 인쇄 (프론트)"]
    tabs --> export
```

- 기록 목록 화면은 `GET /records` (상태: 대기 / 실행 중 / 오류 / 취소됨 / 사람 판단 대기 / 검토 완료).
- 분석 취소(화면의 X, 일시정지가 아님)는 `POST /records/{id}/cancel` (202). 기다리던 AI 요청을 바로 끄고 1초 안팎에 멈춥니다.
  끝은 진행 알림으로 확인합니다: 마지막 줄이 `stage` finished, `state` "취소"이고 기록 상태는 "취소됨"(보고서 없음).
  같이 시작한 다른 기록은 계속 돕니다. 취소된 기록은 지우거나(`DELETE`) 다시 시작(`POST /records/start`)할 수 있습니다.
  이 컴퓨터의 서버가 돌리는 분석만 취소할 수 있습니다 (아니면 409).
- 판정을 내지 않고 오류로 끝나는 경우 (마지막 진행 알림 `stage` finished, `state` "오류", `message`에 이유와 할 일, 보고서 없음):
  - 올린 공고 파일에서 공고문 · 제안요청서를 하나도 읽지 못함 (깨진 파일, 제출서식만 있음). 그 기록만 오류이고 같이 시작한 다른 기록은 계속 돕니다.
  - 회사 자료 기초 정리를 한 번도 안 했는데 자료 폴더도 없음, 또는 카드를 갱신해야 하는데 다른 곳에서 기초 정리가 도는 중.
    같이 시작한 기록이 모두 오류로 끝납니다. 앞의 경우(카드 없음 · 자료 폴더 없음)는 `POST /records/start`가 처음부터 400으로 거절합니다.
  - 카드가 있고 자료 폴더만 없으면 예전처럼 저장된 카드로 분석하고 `environment_notes`에 남깁니다.
- 기록 지우기는 `DELETE /records/{id}`. 기록 폴더를 통째로 지워 보고서와 사람의 검토까지 사라지고 되돌릴 수 없으므로,
  화면은 부르기 전에 사람에게 확인받습니다 (기록 이름, 검토가 있으면 그 사실). 실행 중이면 409이고, 멈춘 기록만 `?force=true`로 지웁니다.
- 다시 분석(`POST /records/{id}/again` 다음 `POST /records/start`)은 `refresh`를 주지 않아도 요구 분류와 LLM 판정을
  저장본 없이 다시 부릅니다 (같은 공고·같은 설정이면 저장본이 그대로 맞아 이전 판정을 되풀이하기 때문). 프론트는 바꿀 것이 없습니다.
- 화면에 보여 줄 글자(단계 이름, 진행 문구, 확인 항목 이름, 이유, 문제)는 "LLM" 대신 "AI"로 씁니다 (예: AI 판정, AI 로그인, AI 미실행, AI 추천).
  `decided_by`·`extracted_by`의 "LLM:<모델>"은 표시값이 아니라 구분값이라 그대로입니다. 예전 기록에는 "LLM …" 글자가 남아 있을 수 있습니다.
- 처음 실행 때 로그인이 안 됐으면 기초 정리를 시작하지 않습니다 (LLM 부분이 비기 때문). 로그인 뒤 `POST /startup`을 한 번 더 부르면 시작합니다.

## 3. 시작하기

1. 백엔드 띄우기 (back 폴더, Python 가상환경에서)
   ```powershell
   python -m bidkit serve
   ```
   주소 `http://127.0.0.1:8765`. **요청을 직접 눌러 보는 화면은 `http://127.0.0.1:8765/docs`** 입니다.
2. 프론트에 API 주소 환경 변수를 둡니다. 예: `VITE_API_URL=http://127.0.0.1:8765`
   (이 컴퓨터에서 연 화면, 즉 `http://localhost:포트`·`http://127.0.0.1:포트`에서만 부를 수 있습니다).
3. 타입: `schemas/`에서 만들거나(`npx json-schema-to-typescript schemas/report.schema.json`), `/docs`의 모양을 봅니다.
4. 화면을 먼저 만들 때는 `examples/`의 실제 결과(공고 3건)를 목업 대신 넣어 봅니다.
5. 지금 `src/data/mock/*`를 읽는 곳을 아래 6절의 요청으로 바꿉니다 (`types.ts` 주석대로 mock만 바뀜).

## 4. 꼭 알아 둘 것

- **화면에 보일 값은 한글**로 옵니다 (`"비권장"`, `"충족·증명"`, `"검증된 문서"`). 그대로 보여 주고, 영문 코드로 바꾸지 않습니다. 영문은 칸 이름과 진행 단계 키 같은 코드용 키뿐입니다. 모든 값과 뜻은 [values.md](values.md).
- **오래 걸리는 일**(기초 정리, 분석)은 요청이 바로 `202`로 돌아오고 서버 안에서 따로 돕니다. 화면은 진행 알림을 몇 초마다 다시 읽습니다.
  분석 하나는 보통 몇십 초~4분이고, 대부분 LLM 판정 시간입니다 (06 공고 3건: 40초, 1분 33초, 3분 34초).
- **오류**는 `{"detail": "한글 설명"}`이라 그대로 보여 주면 됩니다. 400 = 틀린 요청·설정, 404 = 없음, 409 = 지금 할 수 없음(로그인 필요, 이미 분석함, 이미 도는 중).
- **위치 글자**: 모든 출처의 `location.text`(예: "3쪽 12줄", "시트 공공 F4", "구역 1 문단 21")를 그대로 보여 줍니다. 백엔드가 만듭니다.
- **빈 칸은 빠질 수 있습니다**: 활용 정보 카드 내용(`card`)은 값이 없는 칸이 없습니다 (예: 차이가 없으면 `differences` 키가 없음).
- 팀원마다 **자기 컴퓨터에서 서버를 띄웁니다** (LLM은 각자의 Claude 구독). 기록·판정은 공유 작업 폴더로 팀이 같이 봅니다.

## 5. 화면마다 쓸 데이터

### 처음 실행 (첫 화면, 설정 화면)
`POST /startup`(켜질 때 한 번), 그 뒤 `GET /startup`(몇 초마다).

| 칸 | 뜻 |
|---|---|
| `status.ready` | true면 공고를 올릴 수 있음 |
| `status.checks[]` | `{name, ok, message}` 네 줄, 이 순서: AI 로그인 / 자료 폴더 / 팀 설정 / 회사 자료 기초 정리. 체크리스트로 보여 주면 됨 |
| `status.next_step` | 지금 할 일 한 줄 |
| `job.state` | 기초 정리: idle / running / done / failed (`job.message`에 이유) |
| `started_build` | 이번 요청으로 기초 정리를 시작했는지 |

- 기초 정리가 도는 동안의 진행은 `GET /environment/progress` (4단계: 파일 읽기 → 코드 정리 → AI 정리 → 카드 저장).
- 안 된 항목이 자료 폴더나 팀 설정이면 아래 "설정 화면"으로 보냅니다.

### 설정 화면
설정은 두 가지이고, 화면도 두 탭으로 나누면 됩니다.

| 탭 | 누구의 설정 | 저장되는 곳 | 요청 |
|---|---|---|---|
| 팀 설정 | 팀 공통 (모두에게 적용) | 작업 폴더의 `settings.json` (바꾼 항목만) | `GET /settings`, `POST /settings/check`, `PUT /settings` |
| 내 컴퓨터 설정 | 이 컴퓨터만 | 사용자 폴더의 `.bidkit/local.json` | `GET /settings/local`, `POST /settings/local/check`, `PUT /settings/local` |

**입력칸은 `fields`를 돌면서 그립니다.** 항목 이름·설명·입력 종류·고를 값·기본값·지금 값을 백엔드가 주므로,
프론트는 문구나 선택지를 하드코딩하지 않습니다 (항목이 늘어도 프론트를 고칠 필요가 없음).

| `fields[]` 칸 | 뜻 | 화면에서 |
|---|---|---|
| `key` | 저장할 때의 칸 이름 | `PUT` 본문의 키 |
| `label`, `description` | 항목 이름과 설명 | 그대로 보여 줌 |
| `input` | 입력칸 종류 (아래 표) | 어떤 입력칸을 그릴지 |
| `choices[]` | 고를 수 있는 값 `{value, label}` (역할, 증빙 종류, 카드 묶음) | 선택 목록·고정 줄 |
| `list_mode` | `replace_all`: 준 목록이 **전체**가 됨 (기본값에 더해지지 않음) / `per_key`: 준 키만 바뀜 | 안내 문구 |
| `minimum`, `max_length` | 숫자 최솟값, 글자 수 상한 | 입력 제한 |
| `default`, `current` | 기본값, 지금 쓰는 값 | 입력칸에 `current`를 채우고, "기본값으로" 버튼에 `default` |
| `changed` | 기본값에서 바꿨는지 | "바뀜" 표시 |
| `effect` | 바꾸면 생기는 일 (예: "자료 파일을 다시 처리함") | 저장 전 안내 |

| `input` | 입력칸 | 값 모양 (`PUT`에 보낼 때) |
|---|---|---|
| `text` | 한 줄 글자 | `"새회사"` |
| `long_text` | 여러 줄 글자 (`max_length`까지) | `"…"` |
| `number` | 숫자 (`minimum` 이상) | `3` |
| `text_list` | 글자 여러 개 (칩처럼 추가·삭제) | `["AI 교육", "AX"]` |
| `folder` | 이 컴퓨터의 폴더 경로 (폴더 고르기) | `"D:/공유/자료"` |
| `role_folders` | `choices`의 역할마다 한 줄씩(고정 5줄), 경로 입력 | `{"company_records": "03_회사자료"}` (바꾼 역할만) |
| `proof_folders` | 경로 → 종류(`choices`에서 고름) 짝, 줄 추가·삭제 | `{"실적증명": "실적증명서", "인증_수상": "인증·수상"}` (전체) |
| `keyword_groups` | `choices`의 카드 묶음마다 한 줄씩(고정 5줄), 키워드 여러 개 | `{"인적 정보": ["투입 인력", "강사"]}` (바꾼 묶음만) |

- 팀 설정 항목 (이 순서): 사업 영역, 판단 기준 메모, 유사 실적 기간, 회사 이름, 대외비 말, 역할 폴더, 원본 증빙 폴더, 평가 연결 키워드.
- 내 컴퓨터 설정 항목: 자료 폴더, 작업 폴더, 내 이름, 동시 분석 수.
  - 동시 분석 수는 서버 전체의 한도입니다. `POST /records/start`를 여러 번 불러도 합쳐서 그 수만 돌고, 나머지 기록은 근거 준비 단계만 끝낸 채
    기다립니다 (진행 알림에 다음 단계가 아직 없음). 기다리는 기록도 `POST /records/{id}/cancel`로 바로 취소됩니다.
- **저장 방법**: `PUT /settings`에는 **바꾼 항목만** 채우고 나머지는 비웁니다 (비운 항목 = 기본값). 그래서 "기본값으로 되돌리기"는 그 항목을 비우고 저장하면 됩니다.
  `PUT`은 저장된 설정을 통째로 바꾸므로, 화면의 `saved`를 바탕으로 고친 항목만 바꿔 보냅니다.
- **확인**: 입력하는 동안 `POST /settings/check`(저장 안 함)를 부르면 `[{field, message}]`가 옵니다. `field`가 같은 입력칸 옆에 `message`를 보여 줍니다.
  틀린 채로 `PUT`하면 400이고 저장하지 않습니다. `GET`의 `problems`는 지금 저장된 설정의 문제입니다 (예: 자료 폴더 안에 역할 폴더가 없음).
- 바꾼 뒤에는 `POST /startup`을 다시 부르면 됩니다 (`effect`가 "자료 파일을 다시 처리함"인 항목이면 기초 정리가 다시 돕니다).

### 3단계 파일 업로드 (`UploadScreen`)
- `POST /records` (form: `name`, `files` 여러 개) → 기록 하나 (상태 `대기`). 그다음 `POST /records/start` `{record_ids: [ID]}`.
- 폴더(수집기가 받는 검토할 공고 폴더 등)에서 여러 공고를 골라 넣을 때: 두 단계입니다. 폴더 전체를 한꺼번에 넣지는 않습니다.
  1. `GET /records/folder/groups?folder=` (비우면 검토할 공고 폴더): 공고(하위 폴더) 목록. 기록을 만들지 않습니다.
     공고마다 `name`, `files`, `unsupported`(읽지 못하는 형식), `modified_at`(받은 시각), `records`(이미 넣은 기록과 상태).
     체크박스로 보여 주고, `records`가 있는 공고는 기본으로 체크를 빼 두세요.
  2. `POST /records/folder` `{folder, names: [고른 name들]}` → 고른 공고만 기록으로 (201). 비었거나 폴더에 없는 이름이면 400.
     돌려받은 기록 ID로 `POST /records/start {record_ids}`를 부릅니다 (`waiting: true`는 대기 기록 전부를 돌리므로 화면에서 쓰지 않기).
  브라우저가 이 폴더 안을 직접 읽을 수 없어서 서버가 목록을 줍니다. 파일은 서버가 폴더에서 바로 복사합니다.
- 읽는 형식: hwp, hwpx, pdf, docx, xlsx, xlsm(매크로는 읽지 않고 셀 값만), txt. 화면의 받는 형식 목록에 XLSM(`.xlsm`)을 더해 주세요.

### 분석 중 (`JudgingScreen`, `AgentProgress`)
`GET /records/{id}/progress`는 진행 알림 목록입니다 (시간 순서, 같은 단계에 여러 줄). `AgentProgress`의 `ProgressStep`과 이렇게 맞춥니다.

| ProgressStep | 진행 알림 |
|---|---|
| `label` | `stage_name` (예: "AI 판정"). 순서는 `stage_number` / `stage_count`(9) |
| `detail` | 그 단계 마지막 줄의 `message` (예: "공고 문서 2개에서 요구 152개") |
| `time` | `time` |
| `state` | 그 단계 마지막 줄의 `state`가 `진행`이면 current, `완료`·`저장된 결과 사용`·`AI 미실행`이면 done, 아직 줄이 없는 단계는 waiting |
| `progress` | `current` / `total` (0이면 막대 없음) |

- 끝: `stage`가 `finished`인 줄. 그 줄의 `state`가 `오류`면 실패(`message`에 이유).
- 9단계 이름과 하는 일은 [values.md](values.md)의 "진행 단계: 실행".

### 4단계 적합 판정 (`EligibilityCheck`, `RequirementLog`, `DecisionBar`)
`GET /records/{id}/report`(분석이 끝나기 전에는 404).

| 화면 | report |
|---|---|
| 자동 판정 | `verdict` |
| 판정 이유 | `verdict_reasons[]`: `rule`(걸린 규칙), `subject`, `explanation`, `notice_sources[]`(공고 원문: `original_name`, `location.text`, `quote`), `company_sources[]`(회사 자료), `decided_by`(코드 / LLM) |
| 조건부일 때 할 일 | `conditions[]` (판정 이유와 같은 모양) |
| 사업 영역 | `topic.fit`, `topic.domains`, `topic.reason` |
| 요건 목록 | `requirements[]`: `number`(R1…), `kind`(자격 / 평가 / 기타), `category`, `text`, `status`, `reason`, `card_ids`, `notice_sources[]` |
| 평가 항목 | `evaluations[]`: `type`(가격 / 정량 / 정성 / 기타 / 안내). 정량은 `max_points`·`expected_points`, 정성은 `strengths`·`gaps`·`questions`·`past_opinions` |
| 정량 점수 합 | `quantitative_expected` / `quantitative_max` |
| 유사 실적 | `similar_performance[]` |
| 확인할 것 | `problems[]`, `environment_notes[]` |
| 걸린 시간 | `timing.seconds` |
| 최종 판정 | `GET /records/{id}/reviews`의 마지막 것. 저장은 `POST /records/{id}/reviews` `{final_verdict, reason, ratings, memo}` (자동과 다르면 `reason` 필수, 없으면 400) |

요구·평가 항목 하나의 상세 (오른쪽 패널):

| 화면 이름 (권장) | 칸 | 뜻 |
|---|---|---|
| 공고 요구 / 평가 기준 (원문) | `text` | 공고 글자 그대로. 평가 기준은 표 한 칸에 세부 항목이 이어져 있는 일이 많아 `▪`, `○`, ` \| ` 앞에서 줄을 바꿔 보여 주면 읽기 쉽습니다 (글자는 바꾸지 않음) |
| 원문 위치 칩 | `notice_sources[]` | 공고 원문 블록들 (`original_name`, `location.text`, `quote`). 모든 요구·평가 항목에 있습니다 |
| 판단 이유 | `reason`, `decided_by` | 코드 또는 AI가 정한 이유 (`decided_by`는 "코드" 또는 "LLM:<모델>" 표시값이라 화면에는 "코드"·"AI"로 바꿔 보여 줌). 평가 항목은 종류를 정한 이유와 회사 쪽 판단이 한 문단에 함께 있습니다 |
| 강점 / 부족한 점 / 확인할 질문 / 지난 평가의견 | `strengths`, `gaps`, `questions`, `past_opinions` | 정성 항목만 |
| 관련 회사 카드 | `card_ids` → `useful`의 카드 | 판정할 때 본 카드입니다. **증명이라는 뜻은 아닙니다** (미충족 요구에도 "확인한 관련 실적"으로 붙음). 카드 한 장은 아래 활용 정보 카드처럼 그립니다 |
| 공고의 다른 곳에도 나옴 | `repeated_in[]` | 같은 평가 항목이 본문 표·별표·요약표에 또 나온 글자들 (하나로 묶어 둠). 있으면 "N곳" 정도로 표시 |

- **기타 요구 탭**(`kind`가 기타): 판정하지 않는 공고 글(사업 개요, 과업 내용, 계약 조건 …)이 `category`별로 한 줄씩 옵니다 (상태는 "해당 없음").
  공고를 문서 구조(번호 기호, "이름: 값" 줄, 표의 행) 단위로 나눈 결과라 줄이 많으니, 종류 그룹을 접어 두고 펼쳐 보게 하는 것을 권합니다.

### 5단계 판단 보고서 (`ReportScreen`)
같은 report의 `useful`입니다. 키 6개가 탭이고 순서도 이대로입니다: **검증된 문서 / 비검증 문서 / 지난 제안서 결과 피드백 / 기본 필수 문서 / 추천 인력 / 기타 정보**.
기본 필수 문서는 회사 단위 서류(직원 수·신용등급 같은 수치, 커리큘럼)이고, 추천 인력은 사람별 이력(인적 정보 카드, 투입 인력 후보)입니다.

탭 안의 카드 하나:

| 칸 | 뜻 |
|---|---|
| `label` | 카드 제목줄. **카드 내용만** 들어 있습니다 (예: "발주처 가상 기관 \| 가상 교육 \| 기간 2024-07 \| 금액 12,000,000원"). 분류·등급·출처는 아래 칸에 따로 있으니 제목줄에 덧붙이지 않습니다. ` \| `로 나뉨 |
| `origin` | 원래 분류와 근거 등급 (예: "① 원본 증빙", "② 엑셀 정리", "⑦ 인적 정보"). 오른쪽 배지 |
| `reasons[]` | **이 카드를 고른 이유** (예: "R12 근거", "E4 정성 평가 근거", "공고와 비슷한 실적: …", "AI 추천: …"). "고른 이유" 같은 이름표를 붙여 출처와 헷갈리지 않게 합니다 |
| `collection` | 카드 종류 (실적, 인증·수상, 필수 정보, 인적 정보, 커리큘럼, 결과 피드백, 진입 요구 조건) |
| `card` | 카드 내용 전체: 값마다 `value`와 `evidence[]`(원문 위치·글자), 출처 `sources[]`, 다른 자료와의 차이 `differences[]`, 확인할 점 `problems[]`. 종류마다 칸이 다름 (`examples/` 참고) |

카드 한 장을 그리는 순서 (요구·평가 항목의 관련 회사 카드도 같음):
1. 제목줄: `label`, 오른쪽 배지: `origin`
2. 고른 이유: `reasons[]` (요구·평가 항목 상세 안에서는 생략 가능)
3. 출처 칩: `card.sources[]` (`original_name`, `location.text`). 위치가 없는 출처는 파일 전체에서 읽은 것입니다
4. `card.differences[]`가 있으면 "다른 자료와 값이 다름" 표시. 차이 하나를 한 줄로: `field_name`(화면 이름, 예: 소속·기간) · `kind`(불일치 / VAT 기준 차이 / 표기 차이) · 채택한 값(같은 카드의 `card[field].value`) ↔ 다른 값 `other_value` · 그 다른 값의 원문 칩 `evidence[]`. `field`는 항목 키(예: affiliation)라 화면에 쓰지 않습니다 (예전 기록에는 `field_name`이 없을 수 있음).
   예: 실적증명서의 기간과 엑셀 정리의 기간이 다르면 카드 값은 원본(증명서)을 따르고 엑셀 값은 여기에 있습니다
5. 펼치면 `card`의 값 칸들 (`value`와 `evidence[]`)

- 결과 피드백은 고른 것과 별도로 전체 목록(`feedback_all`)도 옵니다.
- **PDF 버튼**: 프론트가 보고서 화면을 인쇄해 만듭니다 (브라우저 인쇄 → PDF로 저장). 백엔드에는 내보내기 요청이 없습니다.
  글자가 많아 화면처럼 정돈된 모양이 중요하므로, 인쇄용 스타일로 판정·탭 다섯 개·최종 판정이 차례로 담기게 합니다.

## 6. API 요청 목록

| 요청 | 하는 일 | 보내는 것 | 돌려주는 것 |
|---|---|---|---|
| `POST /startup` | 처음 실행 확인 + 필요하면 기초 정리 자동 시작 | | `{status, job, started_build}` |
| `GET /startup` | 처음 실행 확인 (바꾸지 않음) | | 위와 같음 |
| `GET /llm/status` | LLM을 부를 준비가 됐는지 (토큰을 쓰지 않음) | | `{ready, message, provider}` |
| `POST /llm/login` | 구독 로그인 창 열기 | | `{message}` |
| `POST /llm/logout` | 구독 로그아웃 (계정 바꿀 때, 이 컴퓨터의 Claude Code 전체). 분석·기초 정리가 도는 중이면 409 | | `{message}` |
| `GET /settings` | 팀 설정 화면 | | `{saved, current, defaults, fields, problems}` (team-settings-view) |
| `POST /settings/check` | 팀 설정 확인만 (저장 안 함) | workspace-settings | `[{field, message}]` |
| `PUT /settings` | 팀 설정 바꾸기 (바꾼 항목만, 틀리면 400) | workspace-settings | 위 `GET`과 같음 |
| `GET /settings/local` | 내 컴퓨터 설정 화면 | | `{saved, fields, problems}` (local-settings-view) |
| `POST /settings/local/check` | 내 컴퓨터 설정 확인만 | local-settings | `[{field, message}]` |
| `PUT /settings/local` | 내 컴퓨터 설정 바꾸기 (틀리면 400) | local-settings | 위 `GET`과 같음 |
| `POST /system/folder-dialog` | 이 컴퓨터에 폴더 고르기 창을 띄움 (설정의 "폴더 고르기". 창을 닫을 때까지 기다림) | `{title, initial}` | `{path}` (닫으면 빈 글자) |
| `GET /environment` | 기초 정리 정보, 다시 해야 하는 이유, 도는지 | | `{info, stale_reasons, job}` |
| `POST /environment/build` | 기초 정리를 직접 다시 (202) | `{llm: true, refresh: false}` | `{message}` |
| `GET /environment/progress` | 기초 정리 진행 알림 | | progress-event 목록 |
| `GET /records` | 기록 목록 | | record-summary 목록 |
| `POST /records` | 공고 파일 올리기 (201) | form: `name`, `files` | record |
| `GET /records/folder/groups` | 폴더 안의 공고 목록 (기록을 만들지 않음) | `?folder=` (비우면 검토할 공고 폴더) | folder-group 목록 |
| `POST /records/folder` | 고른 공고만 넣기 (201). 비었거나 폴더에 없는 이름이면 400 | `{folder: "", names: []}` | record 목록 |
| `POST /records/start` | 분석 시작 (202, 여러 개 동시에. 기초 정리 카드도 자료 폴더도 없으면 400) | `{record_ids: [], waiting: false, llm: true, refresh: []}` | `{message}` |
| `GET /records/{id}` | 넣은 공고 묶음 | | record |
| `POST /records/{id}/cancel` | 분석 취소 (202, 화면의 X). 끝나면 진행 알림 마지막 줄 state "취소", 기록 상태 "취소됨". 이 서버가 돌리는 분석이 아니면 409 | | `{message}` |
| `DELETE /records/{id}` | 기록 지우기 (폴더째, 되돌릴 수 없음. 실행 중이면 409) | `?force=true` (멈춘 기록) | 지운 record |
| `POST /records/{id}/again` | 같은 파일로 새 기록 (다시 분석, 201). 이 기록은 시작할 때 LLM 저장본 없이 다시 부름 | | record |
| `GET /records/{id}/progress` | 분석 진행 알림 (시작 전이면 빈 목록) | | progress-event 목록 |
| `GET /records/{id}/report` | 판정 보고서 (분석 전·중이면 404) | | report |
| `GET /records/{id}/reviews` | 사람의 검토들 (마지막 것이 유효) | | review 목록 |
| `POST /records/{id}/reviews` | 최종 판정 저장 (201) | `{final_verdict, reason, ratings, memo}` | review |

모양 이름(record, report …)은 `schemas/`의 파일 이름과 같습니다.

## 7. 프론트 `types.ts`와의 대응

| 프론트 | 백엔드 | 메모 |
|---|---|---|
| `Verdict` ('ok' / 'fail' / 'check' / 'missing') | 요구 하나의 `status` (6가지, 한글) | 프론트의 영문 코드 대신 한글 값을 그대로 씀 (8절 7): 충족·증명 / 충족·미증명 / 미충족 / 확인 필요 / 제출 준비 / 해당 없음. missing은 없음 (8절 6) |
| `SourceRef` (format, file, at) | 출처 (`original_name`, `document_type`, `location`) | format은 `original_name`의 확장자, file은 `original_name`, at은 `location.text` |
| `Requirement` | `requirements[]` + 판정 이유 | `group`은 `category`. 평가 항목은 `evaluations`로 따로 옴 |
| `Evidence` (state) | 카드의 값과 `differences[]` | 다른 자료의 값은 `differences`(불일치 / VAT 기준 차이 / 표기 차이)로 보여 주기만 함 |
| `ValueConflict`, `Candidate`, `Approval` | 없음 | 만들지 않음 (8절 1) |
| `HistoryEvent` | 진행 알림, 검토 | |
| `ValueItem` (검증·비검증 탭) | `useful["검증된 문서"]`, `useful["비검증 문서"]` | 비검증인 이유는 카드의 `grade`·`differences`·`problems` |
| `PastItem` (지난 제안서 탭) | `useful["지난 제안서 결과 피드백"]`, `useful["기타 정보"]`(대응 사례) | |
| `DocItem` (필수서류 탭) | `useful["기본 필수 문서"]`, 상태가 `제출 준비`인 요구 | 인력은 `useful["추천 인력"]` (따로 탭) |

## 8. 정한 것

1. **값 승인 화면(ValueConflict, Candidate, Approval)은 만들지 않습니다.** 카드는 고치지 않고, 틀린 곳은 원본 파일을 고친 뒤 기초 정리를 다시 합니다.
2. **활용 정보 탭은 백엔드의 6개 분류**대로 프론트가 맞춥니다 (`useful`의 키와 순서).
3. **자동 판정을 보여 주고 사람이 최종 결정합니다.** 지금 프론트 보고서의 "참여 여부는 권하지 않는다"는
   "자동 판정은 참고 의견으로 보여 주고, 결정은 사람이 한다"로 바뀌어야 합니다.
4. **위치 글자는 백엔드가 만듭니다** (`location.text`, 번호는 1부터, 명령줄 보고서와 같은 표기).
5. **처음 실행 확인은 백엔드가 순서대로 합니다** (`POST /startup`). 프론트는 체크리스트와 다음 할 일만 보여 줍니다.
6. **요구 상태에 `missing`(자료 없음)은 두지 않습니다.** 회사 자료에서 찾지 못한 것은 `확인 필요`이고, 무엇을 못 찾았는지는 `reason`에 있습니다
   (못 찾았다고 그 자격이 없는 것은 아님. 자료 폴더에 안 넣었을 수 있음). 프론트의 `missing`은 쓰지 않습니다.
7. **화면에 보이는 값은 백엔드가 주는 한글 그대로 씁니다** (판정, 요구 상태, 사업 영역, 평가 종류, 활용 정보 분류, 진행 단계 이름, 오류 문구).
   프론트가 따로 영문 코드로 바꾸거나 한글 문구 표를 두지 않습니다. 코드 안에서 값을 비교할 때도 같은 한글 값([values.md](values.md))을 씁니다.
   영문은 코드끼리만 주고받는 키입니다: 칸 이름(`verdict`, `status` …), 진행 단계 키(`stage`: `read_files` …), 기초 정리 상태(`job.state`: `running` …).
8. **내보내기는 프론트의 PDF 하나입니다.** 보고서는 글자가 많아 화면처럼 정돈된 모양이 중요하므로 보고서 화면을 인쇄해 PDF로 만듭니다
   (지금 `ReportScreen`의 인쇄용 스타일을 그대로 살림). 백엔드는 파일로 내보내지 않습니다 (HWP·PDF 없음).
   사람이 덧붙일 것(최종 판정, 이유, 정성평가 판단, 메모)은 화면에서 저장해 팀 기록(`reviews/`)에 남깁니다.

## 부록: 이 폴더와 다시 만들기

| 파일 | 내용 | 만드는 법 |
|---|---|---|
| `README.md` | 이 문서 | 손으로 씀 |
| `values.md` | 고정 값(판정, 요구 상태, 진행 단계 …)과 뜻 | `python -m bidkit schema handover` (자동) |
| `schemas/*.schema.json` | 응답 모양 (JSON Schema). 칸 이름·종류·고를 수 있는 값 | 위와 같음 (자동) |
| `examples/` | 실제 결과 (공고 3건의 report·progress·record, 기초 정리 정보와 진행) | 실제 분석 결과 |

- 백엔드 모양이 바뀌면 `schema` 명령으로 `schemas/`와 `values.md`를 다시 만들어 넘깁니다.
- 스키마 칸에는 설명이 없습니다. 칸의 뜻은 5절과 `values.md`를 봅니다.
- **`examples/`에는 회사 자료가 그대로 들어 있습니다.** 과정 밖으로 보내거나 GitHub에 올리지 않습니다 (`.gitignore`에 있음).
- 백엔드 쪽 설명과 전체 흐름 순서도: [../README.md](../README.md).
