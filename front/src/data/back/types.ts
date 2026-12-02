/* 생성 파일: 손으로 고치지 않는다. `npm run types:back` 으로 다시 만든다(scripts/back-types.mjs).
   정본: back/handover/schemas/*.schema.json (분석 백엔드 bidkit 의 응답 · 요청 모양).
   칸의 뜻과 한글 값은 back/handover/README.md 5절, back/handover/values.md 를 본다.
   값이 없는 칸은 응답에서 빠질 수 있어 required 가 아닌 칸은 모두 선택(?)이다. */

/**
 * 저장한 카드를 무엇으로 언제 만들었는지.
 * 최상위 모양 (environment.schema.json)
 */
export type EnvironmentInfo = {
  built_at: string
  built_by?: string
  source_dir: string
  source_fingerprint: string
  rules_fingerprint: string
  card_counts: Record<string, number>
  llm?: LLMUsage
  timing?: Timing | null
}

/**
 * 폴더 안의 공고 하나: 하위 폴더 하나 (폴더 바로 아래 파일들은 폴더 이름의 공고 하나). 고르기 전이라 아직 기록이 아니다.
 * 최상위 모양 (folder-group.schema.json)
 */
export type FolderGroup = {
  name: string
  files: string[]
  unsupported?: string[]
  modified_at: string
  records?: FolderRecord[]
}

/**
 * 내 컴퓨터 설정 화면: 저장된 것, 항목 설명, 항목별 문제.
 * 최상위 모양 (local-settings-view.schema.json)
 */
export type LocalSettingsView = {
  saved: LocalSettings
  fields: SettingField[]
  problems: SettingProblem[]
}

/**
 * 내 컴퓨터 설정 (사용자 폴더의 .bidkit/local.json).
 * 최상위 모양 (local-settings.schema.json)
 */
export type LocalSettings = {
  /** 자료 폴더 (회사 자료 원문, 이 컴퓨터에서의 위치) */
  source_dir?: string
  /** 작업 폴더 (이 컴퓨터에서의 위치). 비면 현재 폴더의 store */
  workspace_dir?: string
  /** 기록·판정의 작성자 이름. 비면 컴퓨터 로그인 이름 */
  user_name?: string
  /** 동시에 분석하는 묶음 수 (내 구독 한도에 맞춤). 0이면 기본값 */
  max_parallel_groups?: number
}

/**
 * 진행 이벤트 하나.
 * 최상위 모양 (progress-event.schema.json)
 */
export type ProgressEvent = {
  flow: string
  group_id?: string
  group_name?: string
  stage: string
  stage_name: string
  stage_number: number
  stage_count: number
  current?: number
  total?: number
  target?: string
  message: string
  state?: State
  time: string
}

/**
 * 기록 목록의 한 줄.
 * 최상위 모양 (record-summary.schema.json)
 */
export type RecordSummary = {
  record: HistoryRecord
  status: string
  progress?: string
  automatic_verdict?: Verdict | null
  final_verdict?: Verdict | null
  reviewed_by?: string
  seconds?: number | null
}

/**
 * 분석 기록 하나 (넣은 공고 묶음).
 * 최상위 모양 (record.schema.json)
 */
export type HistoryRecord = {
  record_id: string
  name: string
  files: string[]
  added_by?: string
  added_at: string
  source_record?: string
}

/**
 * 공고 묶음 하나의 판정 보고서.
 * 최상위 모양 (report.schema.json)
 */
export type JudgmentReport = {
  group_id: string
  group_name: string
  notice_date?: string | null
  verdict: Verdict
  verdict_reasons: ReasonItem[]
  conditions?: ReasonItem[]
  topic?: TopicJudgment
  requirements: RequirementResult[]
  evaluations?: EvaluationItem[]
  quantitative_expected?: number | null
  quantitative_max?: number | null
  similar_performance?: UsefulCard[]
  useful?: Record<string, UsefulCard[]>
  feedback_all?: UsefulCard[]
  judgment_memo?: string
  llm?: LLMUsage
  problems?: string[]
  environment_built_at?: string
  environment_notes?: string[]
  timing?: Timing | null
  created_at: string
}

/**
 * 사람의 검토 한 번: 최종 판정(자동과 다르면 이유), 정성평가 판단, 메모.
 * 최상위 모양 (review.schema.json)
 */
export type Review = {
  reviewer: string
  saved_at: string
  automatic_verdict: Verdict
  final_verdict: Verdict
  reason?: string
  ratings?: Record<string, QualitativeRating>
  memo?: string
}

/**
 * 처음 실행 확인 결과. ready면 공고를 올려 분석할 수 있다.
 * 최상위 모양 (startup.schema.json)
 */
export type StartupStatus = {
  ready: boolean
  checks: StartupCheck[]
  next_step: string
  needs_build?: boolean
}

/**
 * 팀 설정 화면: 저장된 것(바꾼 항목만), 지금 쓰는 값, 기본값, 항목 설명, 항목별 문제.
 * 최상위 모양 (team-settings-view.schema.json)
 */
export type TeamSettingsView = {
  saved: WorkspaceSettings
  current: WorkspaceSettings
  defaults: WorkspaceSettings
  fields: SettingField[]
  problems: SettingProblem[]
}

/**
 * 팀 설정 (작업 폴더의 settings.json). 비어 있는 항목은 config.toml의 기본값을 쓴다 (바꾼 항목만 저장).
 * 최상위 모양 (workspace-settings.schema.json)
 */
export type WorkspaceSettings = {
  /** 역할 키 → 자료 폴더 기준 경로. 준 역할만 바뀜 */
  input_folders?: Record<string, string>
  /** 회사 자료 기준 경로 → 원본 증빙 종류. 주면 목록 전체가 바뀜 */
  proof_folders?: Record<string, string>
  /** 회사의 사업 영역 키워드. 주면 목록 전체가 바뀜 */
  business_domains?: string[]
  /** 팀 판단 기준 메모. LLM 판정에 참고로 붙음 (비면 쓰지 않음) */
  judgment_memo?: string
  /** 회사 이름 (원본 증빙의 보유자 확인). 비면 기본값 */
  company_name?: string
  /** 대외비 말. 주면 목록 전체가 바뀜 */
  confidential_keywords?: string[]
  /** 유사 실적으로 보는 햇수 (1 이상). 비면 기본값 */
  similar_performance_years?: number | null
  /** 카드 묶음 → 평가 항목 키워드. 준 묶음만 바뀜 */
  evaluation_links?: Record<string, string[]>
}

/** 카드에 합쳐진 후보 하나의 출처. */
export type CardSource = {
  file_id: string
  original_name: string
  document_type: string
  location?: Location | null
  as_of?: Period | null
  extracted_by?: string
}

/** 평가 항목 하나 (평가 기준 요구 하나): 종류와 이은 근거. */
export type EvaluationItem = {
  card_id: string
  number: string
  text: string
  type: EvaluationType
  original_type?: string
  type_decided_by?: string
  other_reason?: string
  links?: string[]
  card_ids?: string[]
  reason?: string
  max_points?: number | null
  expected_points?: number | null
  strengths?: string[]
  gaps?: string[]
  questions?: string[]
  past_opinions?: string[]
  feedback_ids?: string[]
  repeated_in?: string[]
  notice_sources?: Evidence[]
}

/** 평가 항목 종류. */
export type EvaluationType = "가격" | "정량" | "정성" | "기타" | "안내"

/** 값의 근거 하나: 파일 읽기 결과의 블록 하나. */
export type Evidence = {
  file_id: string
  original_name: string
  document_type?: string
  location: Location
  quote: string
  personal_info?: PersonalInfo[]
}

/** 폴더의 공고 하나로 이미 넣은 기록. */
export type FolderRecord = {
  record_id: string
  status: string
}

/** LLM을 어떻게 썼는지 (환경세팅, 분석 기록 하나). */
export type LLMUsage = {
  pending?: string[]
  refused?: string[]
  calls?: string[]
}

/** 블록이 원본 파일의 어디에 있었는지. 형식마다 해당하는 칸만 채운다. */
export type Location = {
  line?: number | null
  page?: number | null
  section?: number | null
  paragraph?: number | null
  table?: number | null
  row?: number | null
  column?: number | null
  sheet?: string | null
  cell?: string | null
  /**
   * 사람이 읽는 위치 (화면·보고서에 그대로 씀). 예: "3쪽 12줄", "시트 공공 F4", "구역 1 문단 21", "표 2 3행 1열".
   * 번호는 사람이 세는 대로 1부터 (줄·쪽은 원래 1부터, 구역·문단·표·행·열은 0부터 저장).
   */
  text: string
}

/** 기간. 원본이 월이나 연까지만 적었으면 그 단위의 첫날과 마지막 날로 채우고 정밀도를 남긴다. */
export type Period = {
  start: string
  end: string
  precision: "day" | "month" | "year"
}

/** 블록 글자 안의 개인정보 하나가 있는 자리. 가리지 않고 위치만 표시한다(가리기는 밖으로 나갈 때). */
export type PersonalInfo = {
  kind: string
  start: number
  end: number
}

/** 정성평가 항목 하나에 대한 사람의 판단. */
export type QualitativeRating = {
  rating?: "상" | "중" | "하" | null
  memo?: string
}

/** 판정 이유 하나: 걸린 규칙, 무엇에 대한 것인지, 공고 쪽과 회사 쪽 근거 출처, 설명. */
export type ReasonItem = {
  rule: string
  subject?: string
  notice_sources?: Evidence[]
  company_cards?: string[]
  company_sources?: CardSource[]
  explanation?: string
  decided_by?: string
}

/** 요구 하나의 판정. */
export type RequirementResult = {
  card_id: string
  number: string
  kind: string
  category: string
  text: string
  status: RequirementStatus
  decided_by?: string
  card_ids?: string[]
  reason?: string
  notice_sources?: Evidence[]
}

/** 요구 하나의 상태. */
export type RequirementStatus = "충족·증명" | "충족·미증명" | "미충족" | "확인 필요" | "제출 준비" | "해당 없음"

/** 고를 수 있는 값 하나. */
export type SettingChoice = {
  value: string
  label: string
}

/** 설정 항목 하나: 화면에 입력칸 하나. */
export type SettingField = {
  /** 저장할 때의 칸 이름 (WorkspaceSettings·LocalSettings의 칸) */
  key: string
  /** 화면에 보일 항목 이름 */
  label: string
  /** 화면에 보일 설명 */
  description: string
  /** 입력칸 종류. text: 한 줄 글자 / long_text: 여러 줄 글자(max_length) / number: 숫자(minimum) / text_list: 글자 여러 개(추가·삭제) / folder: 이 컴퓨터의 폴더 경로 / role_folders: 역할(choices, 고정)마다 경로 하나 / proof_folders: 경로 → 종류(choices에서 고름) 짝 여러 개 / keyword_groups: 카드 묶음(choices, 고정)마다 키워드 여러 개 */
  input: "text" | "long_text" | "number" | "text_list" | "folder" | "role_folders" | "proof_folders" | "keyword_groups"
  /** 고를 수 있는 값 (역할, 증빙 종류, 카드 묶음). 없으면 빈 목록 */
  choices?: SettingChoice[]
  /** 여러 값 항목의 저장 방식. replace_all: 준 목록이 전체가 됨 (기본값에 더해지지 않음) / per_key: 준 키만 바뀌고 나머지는 기본값 */
  list_mode?: "" | "replace_all" | "per_key"
  minimum?: number | null
  max_length?: number | null
  /** 기본값 (config.toml, 내 컴퓨터 설정은 정하지 않았을 때 쓰는 값) */
  default: Record<string, unknown>
  /** 지금 쓰는 값 (기본값 위에 바꾼 값을 덮은 것). 입력칸에 채울 값 */
  current: Record<string, unknown>
  /** 기본값에서 바꿨는지 (저장된 설정에 이 항목이 있음) */
  changed: boolean
  /** 바꾸면 생기는 일 (화면에 안내로 보여 줌) */
  effect?: string
}

/** 설정 문제 하나 (어느 항목인지와 설명). 입력칸 옆에 보여 준다. */
export type SettingProblem = {
  field: string
  message: string
}

/** 흐름의 단계 하나에 걸린 시간 (진행 알림의 시각으로 잰다). */
export type StageTiming = {
  stage: string
  stage_name: string
  started_at: string
  finished_at: string
  seconds: number
  reused?: boolean
}

/** 처음 실행 때 확인하는 것 하나. */
export type StartupCheck = {
  name: string
  ok: boolean
  message: string
}

/** 단계나 대상 하나의 상태. */
export type State = "진행" | "완료" | "저장된 결과 사용" | "AI 미실행" | "거절" | "오류" | "취소"

/** 흐름 하나(환경세팅, 분석 기록 하나)에 걸린 시간. */
export type Timing = {
  started_at: string
  finished_at: string
  seconds: number
  stages?: StageTiming[]
}

/** 공고 주제가 회사의 사업 영역(config judgment.business_domains)에 맞는지. */
export type TopicFit = "적합" | "일부 적합" | "부적합" | "확인 필요"

/** 공고 주제가 회사 사업 영역(config judgment.business_domains)에 맞는지. */
export type TopicJudgment = {
  fit?: TopicFit
  domains?: string[]
  reason?: string
  decided_by?: string
}

/**
 * 이 공고에 쓰이거나 쓸 만한 회사 카드 하나 (활용 정보). 카드 내용 전체를 함께 담아, 환경세팅이 바뀌어도
 * 기록만으로 다시 볼 수 있게 한다.
 */
export type UsefulCard = {
  card_id: string
  collection: string
  category: string
  origin: string
  label: string
  reasons?: string[]
  card?: Record<string, unknown>
}

/** 진입 판정. */
export type Verdict = "권장" | "조건부 권장" | "비권장"
