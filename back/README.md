# back

공고 진입 판단 도구의 백엔드(Python 패키지 `bidkit`).

- 사용자가 **분석할 공고를 올리면**, 회사 자료와 비교해 **진입 판정**(권장 / 조건부 권장 / 비권장)과 **이유·근거 출처**를 낸다.
- 판정과 별도로, 그 공고에 들어갈 때 쓸 **회사 정보를 6개 분류로 정리**해 둔다 (사용자가 원할 때 본다). 보고서는 화면에서 보고, PDF가 필요하면 프론트가 그 화면을 인쇄한다 (백엔드는 파일로 내보내지 않음).
- 판정은 참고 의견이고, **참여 여부의 최종 결정은 사람**이 한다 (자동과 다르게 정하면 이유 필수).

화면(프론트)은 로컬 API 서버(`python -m bidkit serve`)로 붙는다. 프론트 담당자용 안내는 [handover/README.md](handover/README.md).

## 흐름 한눈에

```mermaid
flowchart TD
    start(["프로그램 시작 (화면이 켜짐)"]) --> login{"① Claude Code 로그인?"}
    login -- 안 됨 --> loginfix["로그인 창 열기"] --> login
    login -- 됨 --> source{"② 자료 폴더(회사 자료 원문) 정해짐?"}
    source -- 안 됨 --> sourcefix["내 컴퓨터 설정에서 자료 폴더 지정"] --> source
    source -- 됨 --> team{"③ 팀 설정 문제 없음?"}
    team -- 문제 --> teamfix["팀 설정 고치기"] --> team
    team -- 됨 --> env{"④ 회사 자료 기초 정리가 최신?"}
    env -- "아직 안 함 / 자료·설정 바뀜 / AI 정리 남음" --> build["기초 정리 자동 시작 (환경세팅 4단계)<br/>파일 읽기 → 코드 정리 → AI 정리 → 카드 저장"]
    build --> ready
    env -- 최신 --> ready(["준비 완료"])

    ready --> upload["공고 파일 올리기 (공고 묶음 하나 = 분석 기록 하나)"]
    upload --> analyze["분석 9단계<br/>근거 준비 → 파일 읽기 → 요구 뽑기 → 요구 분류 → 코드 판정<br/>→ AI 판정 → 판정 규칙 → 활용 정보 → 완료"]
    analyze --> report["판정 보고서<br/>자동 판정 + 이유마다 공고·회사 자료 출처<br/>자격 요구, 평가 항목(정량 예상 점수·정성 강점/부족한 점)"]
    report --> useful["활용 정보 (원할 때 보기)<br/>검증된 문서 / 비검증 문서 / 지난 제안서 결과 피드백 / 기본 필수 문서 / 추천 인력 / 기타 정보"]
    report --> human["사람의 최종 판정 (자동과 다르면 이유 필수)"]
    human --> export["PDF: 보고서 화면 인쇄 (프론트)"]
```

- ①~④는 **처음 실행 확인**이다. 화면이 켜질 때(`POST /startup`) 또는 명령 `python -m bidkit check`로 한다.
  앞의 셋이 되면 ④ 기초 정리는 자동으로 시작한다. 두 번째부터는 바뀐 파일만 다시 읽고 저장된 LLM 결과를 다시 쓰므로 몇 초면 끝난다.
- 분석의 1단계 "근거 준비"도 ④를 한 번 더 본다 (그 사이 자료가 바뀌었으면 먼저 다시 정리).
- 기초 정리와 분석은 "카드"를 쓴다. 카드는 회사 자료에서 뽑은 정보 한 건(실적 하나, 인증 하나, 직원 수 등)과 그 원문 위치다.
  카드는 고치지 않는다. 틀린 곳은 원본 파일을 고친 뒤 다시 정리한다.

## 코드는 어떻게 도나 (단계마다 일하는 파일)

위 흐름의 단계마다 어느 파일의 어느 함수가 일하는지다. 경로는 `bidkit/` 기준.
입구(`api.py`의 요청, `__main__.py`의 명령 = `python -m bidkit …`)는 모두 `workflows.py`를 부르고, `workflows.py`가 순서대로 아래 폴더의 함수를 부른다.

```mermaid
flowchart TD
    subgraph entry["입구"]
        api["api.py<br/>화면의 요청 (POST /startup, /records/start …)"]
        cli["명령줄 (python -m bidkit)<br/>check, run start …"]
    end

    subgraph check["① 처음 실행 확인"]
        c0["workflows.startup_status<br/>네 가지를 순서대로"]
        c1["llm_client.login_status<br/>Claude Code 로그인"]
        c2["config.check_settings<br/>자료 폴더·팀 설정"]
        c3["workflows.environment_status<br/>기초 정리가 최신인지"]
        c0 --> c1 & c2 & c3
    end

    subgraph setup["② 기초 정리 (환경세팅)"]
        s0["workflows.build_environment<br/>순서·진행 알림·잠금"]
        s1["reading/read_files.read_source_folder<br/>파일마다 역할·대외비 확인"]
        s2["reading/extractors<br/>글자·표 블록 뽑기"]
        s3["reading/read_files<br/>문서 유형, 개인정보 표시, docs/ 저장"]
        s4["card_builder<br/>코드로 카드 만들기, LLM 요청 모으기<br/>(block_tools, document_outline을 도구로 씀)"]
        s5["llm_client.run_requests<br/>연혁·지난 제안서·샘플 공고를 LLM으로 정리"]
        s6["card_builder.save_all_cards<br/>*_cards.jsonl, environment.json"]
        s0 --> s1 --> s2 --> s3 --> s4 --> s5 --> s6
    end

    subgraph run["③ 분석 9단계"]
        r0["workflows.run_records → run_record<br/>기록마다, 동시에"]
        r1["1 근거 준비<br/>workflows.refresh_environment (②를 다시 할지)"]
        r2["2 파일 읽기<br/>reading/read_files.read_named_files"]
        r3["3 요구 뽑기<br/>card_builder/requirements.read_group_requirements<br/>(reading/document_outline으로 번호 항목 나무)"]
        r4["4 요구 분류<br/>card_builder/requirements + llm_client"]
        r5["5~8 판정 — judging/verdict.judge_group<br/>코드 판정 code_check → LLM 판정 judgment_request<br/>→ 판정 규칙 decide_verdict → 활용 정보 useful_info"]
        r6["9 완료<br/>report.json 저장 (judging/records의 기록 폴더)"]
        r0 --> r1 --> r2 --> r3 --> r4 --> r5 --> r6
    end

    subgraph after["④ 결과"]
        a1["judging/records<br/>기록 목록 list_records, 사람의 최종 판정 save_review"]
        a2["judging/report_text<br/>터미널 확인용 보고서 글자 report_document"]
    end

    entry --> check
    check -- "기초 정리가 필요" --> setup
    check -- 준비됨 --> run
    setup --> run
    run --> after
```

| 단계 | 하는 일 | 파일 · 함수 |
|---|---|---|
| ① 처음 실행 확인 | 로그인 → 자료 폴더 → 팀 설정 → 기초 정리 순서로 확인 | `workflows.startup_status` (`llm_client.login_status`, `config.check_settings`, `workflows.environment_status`) |
| ② 기초 정리 | 전체 순서와 진행 알림, 잠금 | `workflows.build_environment` |
| | 자료 폴더의 파일마다 역할·대외비·문서 유형·개인정보, 추출 결과 저장 (바뀌지 않은 파일은 다시 씀) | `reading/read_files.read_source_folder` → `process_file` → `reading/extractors` |
| | 회사 정보 카드 만들기 (실적, 인증·수상, 필수 정보, 인력, 커리큘럼, 결과 피드백, 진입 요구 조건) | `card_builder.build_all_cards` (표·값 해석은 `reading/block_tools`, 공고·제안서 구조는 `reading/document_outline`) |
| | 코드가 못 읽은 곳을 LLM으로 (연혁 → 인증·수상, 지난 제안서 정리, 샘플 공고 요구 분류) | `card_builder.llm_requests` → `llm_client.run_requests` (결과는 `llm/`에 저장해 다시 씀) |
| | 카드와 기초 정리 정보 저장 | `card_builder.save_all_cards`, `environment.json` |
| ③ 분석 | 기록들을 동시에, 기록마다 9단계 | `workflows.run_records` → `run_record` |
| 1 근거 준비 | 카드가 오래됐으면 ②를 먼저. 카드가 없는데 자료 폴더도 없거나 다른 곳에서 ②가 도는 중이면 판정 없이 오류로 끝냄 | `workflows.refresh_environment` |
| 2 파일 읽기 | 올린 공고 파일을 ②와 같은 방법으로. 공고문·제안요청서를 하나도 못 읽으면 판정 없이 오류로 끝냄 | `reading/read_files.read_named_files` (추출 결과는 `extracts/`에 저장해 다시 씀) |
| 3 요구 뽑기 | 공고 문서 → 번호 항목 나무 → 요구 카드. 표는 모양(제목·목록·항목·배치·서식)을 보고 읽고, 채워 낼 서식 표(빈 칸과 "□ 동의 / □ 거부" 같은 고르는 칸이 대부분)는 표 전체를 항목 하나로 | `card_builder/requirements.make_group`, `read_group_requirements` (`reading/document_outline`, 표 모양은 `reading/block_tools.table_shape`) |
| 4 요구 분류 | 코드가 종류를 못 정한 요구를 LLM으로. 요구가 아닌 줄(인사말, 서식 작성 안내, 공고 뒤에 붙은 제출 서식 안의 서약·동의 문구·빈칸 등)은 "제외" | `card_builder/requirements.requirement_label_parts`, `label_group_requirements`, `llm_client.run_requests` |
| 5 코드 판정 | 원본 증빙·신용등급 등 코드로 정할 수 있는 요구, 평가 항목 종류 | `judging/verdict.code_check`, `code_evaluation` |
| 6 LLM 판정 | 남은 요구, 평가 항목, 사업 영역, 유사 실적, 쓸 만한 카드 | `judging/verdict.judgment_request` → `llm_client.run_requests` → `apply_llm_judgment`, `decide_topic_fit` |
| 7 판정 규칙 | 권장 / 조건부 권장 / 비권장과 이유·출처 | `judging/verdict.decide_verdict` |
| 8 활용 정보 | 이 공고에 쓸 카드를 6개 분류로. 카드 제목줄(`label`)은 내용만 (분류·등급·출처는 다른 칸) | `judging/verdict.useful_info` (분류는 `CompanyCards.bucket`, 제목줄은 `card_builder/common.card_summary(short=True)`) |
| 9 완료 | 보고서 저장 | `workflows.run_record` → `history/<기록 ID>/report.json` |
| ④ 결과 | 기록 목록, 사람의 최종 판정 | `judging/records.list_records`, `save_review` |
| | 터미널 확인용 보고서 글자 (`run report`. 화면·PDF는 프론트) | `judging/report_text.report_document` |

모든 단계의 진행 알림은 `workflows.Progress`가 보낸다 (명령줄에는 줄로, 파일에는 `progress.jsonl`·`environment_progress.jsonl`로).
LLM은 `llm_client` 하나로만 부르고, 같은 내용의 요청은 저장된 결과를 다시 쓴다.

## 준비 (한 번)

1. Python 3.13 이상과 패키지 (conda 같은 가상환경이면 그 환경의 python으로)

   ```powershell
   pip install -r requirements.txt
   ```

2. LLM: 이 컴퓨터의 **Claude Code 구독**을 쓴다 (`claude -p`). Claude Code만 설치해 두면 된다.
   - 로그인은 처음 실행 확인이 본다 (`claude auth status`). 안 됐으면 화면의 로그인 버튼(`POST /llm/login`)이나
     명령줄의 `--llm` 작업이 `claude auth login`을 실행한다 (브라우저에서 로그인을 마치면 이어서 진행).
   - 작업 중에 로그인이 만료되면 그 요청은 `로그인 필요`로 거절하고 남은 LLM 요청은 보내지 않는다.
     다시 로그인하고 같은 작업을 다시 하면 저장된 결과는 다시 쓰고 남은 요청만 보낸다.
   - API로 쓰려면 `config.toml`의 `[llm] provider = "api"`, `pip install anthropic`, `ANTHROPIC_API_KEY`.

3. 내 컴퓨터 설정: 자료 폴더(회사 자료 원문), 작업 폴더(결과가 쌓이는 곳. 팀이 같이 쓰면 공유 드라이브 폴더), 이름,
   동시에 분석하는 묶음 수(`--parallel`, 내 구독 한도에 맞춤. 빼면 2). 서버 전체에서 지키는 한도라서, 공고를 하나씩 따로
   시작해도 그 수를 넘으면 뒤의 공고는 근거 준비까지만 하고 앞의 분석이 끝나기를 기다린다

   ```powershell
   python -m bidkit settings local --source "<자료 폴더>" --workspace "<작업 폴더>" --name "<이름>"
   ```

4. 처음 실행 확인 (위 ①~④, 필요하면 기초 정리까지)

   ```powershell
   python -m bidkit check
   ```

   ```
   [됨] AI 로그인: Claude Code 로그인됨 (claude.ai, max)
   [됨] 자료 폴더: C:\…\자료
   [됨] 팀 설정: 문제 없음
   [안 됨] 회사 자료 기초 정리: 아직 안 함

   지금 할 일: 회사 자료 기초 정리: 아직 안 함
   회사 자료 기초 정리를 시작합니다
   1/4 파일 읽기 (12/42): 파일 읽는 중: 03_회사자료/… [진행]
   …
   4/4 카드 저장: 카드 저장: 실적 28, 인증·수상 5, 결과 피드백 4, 필수 정보 22, 커리큘럼 3, 인적 정보 13, 진입 요구 조건 226 [완료]
   ```

5. 팀 설정 (필요할 때만): 작업 폴더의 `settings.json`에 저장되고 팀이 같이 쓴다.
   아무것도 바꾸지 않으면 파일이 없고 모두 `config.toml`의 기본값을 쓴다. 바꾼 항목만 파일에 들어간다.

   | 항목 | 옵션 | 쓰임 |
   |---|---|---|
   | 역할 폴더 | `--folder 역할=경로` | 자료 폴더 안의 샘플 공고·지난 제안서·회사 자료·결과 자료·검토할 공고 폴더 |
   | 원본 증빙 폴더 | `--proof 경로=종류` | 회사 자료 안의 실적증명·인증_수상 폴더 |
   | 사업 영역 | `--domain 키워드` | 공고 주제가 맞는지 (부적합 → 비권장, 일부 적합 → 조건부 권장). 키워드마다 옵션을 하나씩 씀 (아래 예) |
   | 판단 기준 메모 | `--memo "…"` | AI가 판단할 때 추가로 참고할 기준 (LLM 판정 지시문 끝에 붙고 보고서에 남음). 비워 두면 기본 기준으로 판단 |
   | 회사 이름 | `--company 이름` | 원본 증빙의 보유자가 이 회사인지 확인 |
   | 대외비 말 | `--confidential 말` | 이 말이 든 파일은 읽지 않음. 말마다 옵션을 하나씩 씀 |
   | 유사 실적 기간 | `--similar-years 기간(연)` | 공고 기준일부터 정해진 기간 까지의 이전 실적만 유사 실적 |
   | 평가 연결 키워드 | `--link 카드 묶음=키워드,키워드` | 평가 항목 글자에 이 말이 있으면 그 카드 묶음과 잇는다 (준 묶음만 바뀜) |

   예: `python -m bidkit settings set --company "새회사" --link "인적 정보=투입 인력, 강사"`.
   사업 영역·대외비 말처럼 값이 여러 개인 항목은 옵션을 값마다 씁니다. 예: `--domain "AI 교육" --domain "AX" --domain "인공지능"`.
   이때 준 값들이 **목록 전체**가 됩니다 (기본값에 더해지는 것이 아니라 바뀜. 기본값도 남기려면 함께 적음).
   기본값으로 되돌리려면 `--reset 항목` (예: `--reset company_name`). 지금 값은 `settings show`.
   회사 이름·대외비 말을 바꾸면 다음 확인·분석 때 자료 파일을 다시 처리한다.

## 1. 화면과 함께 쓰기 (API 서버)

```powershell
python -m bidkit serve
```

이 컴퓨터 안(`http://127.0.0.1:8765`)에서만 열린다. 요청 설명은 `http://127.0.0.1:8765/docs`.
팀원마다 자기 컴퓨터에서 띄우고(LLM은 각자의 구독), 작업 폴더는 같이 쓴다. 화면이 켜지면 `POST /startup`으로 처음 실행 확인을 한다.
화면의 설정 탭은 `GET /settings`·`GET /settings/local`의 `fields`(항목 이름·설명·입력 종류·고를 값·기본값)로 그린다.
설정 항목을 더하거나 화면 문구를 고칠 때는 `config.py`의 `WorkspaceSettings`·`LocalSettings`(저장 모양),
`team_setting_fields`·`local_setting_fields`(화면 설명), `settings_problems`(확인)를 함께 고친다.
프론트 담당자에게 넘길 것은 `handover/` (데이터 모양은 `python -m bidkit schema`로 다시 만듦).

## 2. 명령줄로 공고 분석

공고 묶음 하나 = 분석 기록 하나. 여러 묶음은 동시에 돈다.

```powershell
python -m bidkit run add "<묶음 이름>" "<공고문.hwp>" "<제안요청서.pdf>"
```

```powershell
python -m bidkit run start --waiting --llm
```

공고마다 하위 폴더로 나눠 둔 폴더(수집기가 받는 검토할 공고 폴더 등)에서는 고른 공고만 넣는다.
`run folder [--folder 폴더]`로 목록(하위 폴더 하나가 공고 하나, 이미 넣은 기록 표시)을 보고,
`run add-folder "<이름>" … [--folder 폴더]`로 고른 것만 넣는다 (폴더를 빼면 설정의 검토할 공고 폴더).
폴더 전체를 한꺼번에 넣지는 않는다. 넣기만 하고 분석은 `run start`가 한다.

진행 문구 (9단계, 묶음마다):

```
[묶음] 1/9 근거 준비: 저장된 근거 사용 (환경세팅이 최신) [저장된 결과 사용]
[묶음] 2/9 파일 읽기: 파일 2개 가운데 2개 읽음 … [완료]
[묶음] 3/9 요구 뽑기: 공고 문서 2개에서 요구 810개 [완료]
[묶음] 4/9 요구 분류 (1/3): 받음: 묶음 (1/3) [완료]
[묶음] 5/9 코드 판정: 자격 요구 211개 가운데 코드가 0개 정함, 평가 항목 125개 가운데 종류를 65개 정함 [완료]
[묶음] 6/9 AI 판정 (1/1): AI 응답 기다리는 중: 묶음 (약 37,213자) [진행]
[묶음] 7/9 판정 규칙: 판정: 비권장 (사업 영역 부적합) [완료]
[묶음] 8/9 활용 정보: 검증된 문서 3, 비검증 문서 1, 지난 제안서 결과 피드백 2, 기본 필수 문서 9, 추천 인력 6, 기타 정보 6 [완료]
[묶음] 9/9 완료: 판정: 비권장 [완료]
```

- 같은 공고를 다시 분석하려면 `run again <기록 ID>` 다음 `run start` (이전 기록은 그대로). 다시 분석한 기록은
  `--refresh` 없이도 공고 LLM(요구 분류, LLM 판정)을 저장본 없이 다시 부른다. 파일 추출 저장본과 회사 카드는 그대로 쓴다.
  처음 넣은 기록은 같은 내용의 LLM 저장본이 있으면 쓰고, `--refresh labels|judgment|all`을 주면 그 단계만 다시 부른다.
- 분석을 멈추려면 명령줄에서는 Ctrl+C, 화면에서는 X (API `POST /records/{id}/cancel`: 기다리던 AI 요청을 끄고 그 기록을 취소됨으로 남김).
- 기록을 지우려면 `run delete <기록 ID>` (확인을 묻는다. `--yes`는 묻지 않음). 기록 폴더를 통째로 지워 넣은 공고 사본,
  보고서, 사람의 검토까지 사라진다 (되돌릴 수 없음). '실행 중'인 기록은 지우지 않고, 실행이 멈춰 남은 기록만 `--force`로 지운다.
- 판정 규칙: 비권장 = 자격 요구 미충족이 있거나 사업 영역 부적합. 조건부 권장 = 증빙이 없거나 확인이 필요한 요구,
  사업 영역 일부 적합, 증명된 유사 실적 없음 가운데 하나라도. 권장 = 그 밖. 값마다 뜻은 [handover/values.md](handover/values.md).

## 3. 결과 보기

```powershell
python -m bidkit run list
```

```powershell
python -m bidkit run report <기록 ID>
```

보고서에 나오는 것:
- 자동 판정과 판정 이유. 이유마다 `공고 근거`(공고 파일·위치·원문)와 `회사 근거`(카드의 출처 파일·위치)
- 사업 영역 적합성, 자격 요구별 상태(충족·증명 / 충족·미증명 / 미충족 / 확인 필요 / 제출 준비 / 해당 없음)
- 평가 항목: 가격 / 정량(예상 점수) / 정성(강점·부족한 점·확인할 질문·지난 평가의견) / 기타, 그리고 평가 안내
- 활용 정보 6개 분류 (판정과 상관없이 이 공고에 필요한 카드만): 검증된 문서 / 비검증 문서 / 지난 제안서 결과 피드백 /
  기본 필수 문서 / 추천 인력 / 기타 정보. 카드마다 원래 분류(① 원본 증빙 …)와 고른 이유
- 결과 피드백 전체(참고), 확인할 것, LLM 사용 내역, 걸린 시간

사람의 최종 판정 (자동과 다르면 이유 필수):

```powershell
python -m bidkit run review <기록 ID> --final "조건부 권장" --reason "<이유>" --rate E3=중:메모
```

`run report`는 터미널에서 확인하는 용도다. 보기 좋게 정돈된 보고서는 화면(프론트)이고, PDF도 프론트가 그 화면을 인쇄해 만든다.
백엔드는 파일로 내보내지 않는다.

## 확인·개발용 명령

- 기초 정리: `env build [--llm] [--refresh]`(직접 다시 정리), `env status`(그대로 써도 되는지), `env files`(파일마다 처리 결과),
  `env plan`(보낼 LLM 요청과 글자 수)
- 카드: `cards list`, `cards show <카드 ID>`, `cards todo`(사람이 원본 파일에서 확인할 것), `cards coverage`
- 공고 구조: `notice outline <파일> [--removed]`, `notice conditions`, `notice pairs`, `notice groups`
- 프론트 전달물: `schema [폴더]`

## 작업 폴더에 남는 것

```
<작업 폴더>/
  settings.json              팀 설정 (바꾼 항목만)
  environment.json           기초 정리(환경세팅) 정보: 언제·무엇으로 만들었는지
  environment_progress.jsonl 기초 정리 진행 알림
  *_cards.jsonl              회사 정보 카드 (묶음마다)
  manifest.jsonl, docs/      자료 파일마다 처리 결과와 추출 결과 (원본 사본은 만들지 않음)
  llm/                       LLM 결과 (보낸 내용으로 이름을 붙여 다시 씀)
  extracts/                  분석 기록의 공고 파일 추출 결과 (파일 해시로 다시 씀)
  history/<기록 ID>/          분석 기록 하나
    record.json, upload/           넣은 공고 (원본 그대로, run again이 다시 씀. run delete는 기록 폴더째 지움)
    store/                         공고 파일의 처리 결과 (manifest.jsonl, docs/)
    progress.jsonl                 진행 알림 (9단계)
    report.json                    판정 보고서 (활용 정보 카드 내용 포함)
    reviews/                       사람의 검토 (저장할 때마다 새 파일)
```

## 폴더 구성 (`bidkit/`)

폴더는 프로그램 흐름 순서다: `reading/`(1. 파일 읽기) → `card_builder/`(2. 회사 정보 카드) → `judging/`(3. 공고 판정과 결과).
흐름의 순서를 정하는 것은 `workflows.py`, 입구는 `__main__.py`(명령줄)와 `api.py`(화면용 서버)다.

```
bidkit/
  __main__.py              입구: 명령줄
  api.py                   입구: 화면(프론트)이 부르는 로컬 API 서버 (serve)
  workflows.py             흐름의 순서: 처음 실행 확인, 기초 정리(환경세팅) 4단계, 분석 9단계, 진행 알림
  config.py                설정: config.toml 기본 규칙, 팀 설정, 내 컴퓨터 설정, 설정 화면용 항목 설명, 폴더 경로 해석
  schemas.py               데이터 모양: 파일 읽기 결과, 카드, LLM 답, 보고서, 기록, 진행 알림, 처음 실행 확인
  llm_client.py            LLM 부르기: Claude Code 구독·API, 로그인 확인, 요청 실행·저장 (카드 만들기와 판정이 같이 씀)

  reading/                 1. 파일 읽기
    extractors/            hwp·hwpx·docx·xlsx(xlsm)·pdf·txt에서 글자·표 블록 뽑기
    read_files.py          파일마다: 역할·대외비·문서 유형·개인정보 표시, 추출(extractors), 저장, 바뀌지 않은 파일은 다시 씀
    block_tools.py         블록 다루는 도구: 비교용 글자, 표 다시 묶기·머리글·이름표 붙은 값, 기간·금액·날짜 해석
    document_outline.py    공고·제안서의 번호 항목 나무 (번호 단계, 잡음 줄, 숫자 조건)

  card_builder/            2. 회사 정보 카드: 실적, 인증·수상, 기본 필수(필수 정보·커리큘럼·인력), 결과 피드백,
                              진입 요구 조건, 지난 제안서 정리

  judging/                 3. 공고 판정과 결과
    verdict.py             판정: 코드 판정, LLM 판정, 판정 규칙, 평가 항목, 활용 정보
    records.py             분석 기록과 사람의 검토 (작업 폴더의 history/)
    report_text.py         터미널 확인용 보고서 글자 (run report). 화면·PDF는 프론트
```
