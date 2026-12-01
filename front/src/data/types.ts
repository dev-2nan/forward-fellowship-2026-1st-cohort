/* 화면이 주고받는 데이터의 형태. 백엔드 API 규약이 정해지기 전까지의 임시 정본이다.
   더미 데이터는 mock/ 에 있고, API가 붙으면 mock 만 바뀌고 이 파일은 그대로 둔다. */

export type Verdict = 'ok' | 'fail' | 'check' | 'missing'

export const VERDICT_LABEL: Record<Verdict, string> = {
  ok: '적합',
  fail: '부적합',
  check: '확인 필요',
  missing: '자료 없음',
}

export type SourceRef = {
  /** 받지 않는 형식(txt 등)이면 비운다(형식 태그가 점선 "?"로 그린다) */
  format?: 'PDF' | 'HWP' | 'HWPX' | 'XLSX' | 'DOCX'
  file: string
  at: string
}

/** 자료끼리 값이 다를 때 사람이 고를 후보 하나. */
export type Candidate = {
  id: string
  value: string
  note: string
  source: SourceRef
}

/** 사람이 값을 승인한 기록. 판정을 확정하는 것이 아니라, 에이전트가 다시 판정할 때 쓸 값을 정한다. */
export type Approval = {
  value: string
  by: string
  at: string
  /** 후보에서 골랐으면 그 후보. 직접 입력이면 비어 있고 사유가 남는다 */
  candidateId?: string
  reason?: string
}

/** 값 충돌. 권장 후보는 정해진 규칙이 있을 때만 둔다. 규칙이 없으면 없다고 밝힌다. */
export type ValueConflict = {
  field: string
  candidates: Candidate[]
  recommendedId?: string
  /** 권장 근거가 된 규칙, 또는 권장 후보를 두지 않은 이유 */
  rule: string
  approval?: Approval
}

export type Evidence = {
  title: string
  detail: string
  value?: string
  state: 'accepted' | 'reference' | 'conflict' | 'none'
  source?: SourceRef
  conflict?: ValueConflict
}

export type HistoryEvent = {
  time: string
  action: string
  where: string
  pending?: boolean
}

export type Requirement = {
  id: string
  group: '참가 자격' | '제출 서류' | '과업 요건' | '평가 항목'
  title: string
  companyValue: string
  verdict: Verdict
  source: SourceRef
  quote: string
  evidence: Evidence[]
  reason: string
  history: HistoryEvent[]
}

/** 값 충돌 하나를 가리키는 키. 승인 기록을 화면 사이에서 주고받을 때 쓴다. */
export const conflictKey = (req: Requirement, ev: Evidence) => `${req.id}-${ev.conflict?.field ?? ev.title}`.replace(/\s+/g, '-')

/** 요건 묶음의 표시 순서 */
export const REQUIREMENT_GROUPS = ['참가 자격', '제출 서류', '과업 요건', '평가 항목'] as const

/* ── 5단계 판단 보고서 ─────────────────────────────────────── */

export type Todo = { task: string; owner?: string }

/** 비검증인 이유 */
export type Unverified = 'missing' | 'conflict' | 'no-proof' | 'mismatch'

export const UNVERIFIED_LABEL: Record<Unverified, string> = {
  missing: '자료 없음',
  conflict: '값 충돌',
  'no-proof': '증빙 없음',
  mismatch: '표기 불일치',
}

export type ValueItem = {
  id: string
  title: string
  value?: string
  note: string
  sources: SourceRef[]
  reqIds: string[]
  /** 비어 있으면 검증된 값 */
  unverified?: Unverified
  todo?: Todo
  /** 4단계 값 충돌과 연결. 승인하면 검증 탭으로 옮겨 간다 */
  conflict?: { reqId: string; field: string }
}

export type PastItem = {
  id: string
  use: 'reuse' | 'caution'
  quote: string
  note: string
  sources: SourceRef[]
  reqIds: string[]
}

export type DocState = 'form' | 'issue' | 'missing' | 'write'

export const DOC_STATE_LABEL: Record<DocState, string> = {
  form: '서식 있음',
  issue: '발급 필요',
  missing: '자료 없음',
  write: '작성할 것',
}

export type DocItem = {
  no: string
  title: string
  state: DocState
  note: string
  sources: SourceRef[]
  reqIds: string[]
  todo?: Todo
}

/* ── 1·2단계 공고 탐색 · 선택 (수집기 collector/ 가 주는 값) ───────────── */

/** 공고를 가져오는 곳. g2b: 나라장터 입찰공고정보서비스(API 키 필요). demo: 수집기의 가상 공고(키 없이 시연) */
export type NoticeSourceId = 'g2b' | 'demo'

/** 나라장터 업무구분. 기타는 산학협력단·병원·재단처럼 국가계약법 밖 기관의 공고 */
export const NOTICE_KINDS = ['용역', '물품', '공사', '외자', '기타'] as const
export type NoticeKind = (typeof NOTICE_KINDS)[number]

export type SearchQuery = {
  source: NoticeSourceId
  /** 하나라도 공고명에 있으면 찾는다 */
  include: string[]
  /** 하나라도 공고명에 있으면 뺀다 */
  exclude: string[]
  maxCount: number
  lookbackDays: number
  kinds: NoticeKind[]
}

export type NoticeAttachment = {
  name: string
  url: string
  /** 'e발주' = 공고 화면의 제안요청정보에서 온 첨부 */
  origin?: string
  /** 파일명을 모를 때 쓰는 문서 구분(예: 제안요청서) */
  doc?: string
}

/** 검색으로 찾은 공고 한 건. 사업금액 · 계약방법 · 공동수급은 목록 API에 없어 비어 있다(공고문에서 읽는다). */
export type FoundNotice = {
  source: string
  /** 공고번호-차수 (예: R26BK01865066-000) */
  noticeId: string
  title: string
  org: string
  postedAt?: string
  closeAt?: string
  /** 나라장터 공고 원문 주소 */
  url: string
  kind: string
  attachments: NoticeAttachment[]
  /** 이 공고를 찾게 한 포함 키워드 */
  matched: string[]
  /** 예시 공고(수집기에 연결하지 못해 저장해 둔 결과에서 온 것). 첨부를 실제로 받지 않는다 */
  sample?: boolean
}

export type SearchResult = {
  query: SearchQuery
  notices: FoundNotice[]
  /** 제외 키워드로 뺀 공고 수 */
  excluded: number
  warnings: string[]
  /** 수집기에 연결하지 못해 예시 결과를 보여 주는 중 */
  sample?: boolean
}

/** 수집기가 받아 둔 공고 파일 하나 */
export type ReceivedFile = { name: string; size: number }

export type DownloadResult = {
  folder: string
  saved: string[]
  skipped: string[]
  failed: { name: string; error: string }[]
  warning?: string
  files: ReceivedFile[]
}

/** 화면 머리(운송장 칸)에 찍는 공고. 비어 있는 값은 "공고문 확인 전"으로 드러낸다(지어 넣지 않는다) */
export type HeaderNotice = {
  numberPrefix?: string
  numberCode: string
  numberSuffix?: string
  title: string
  amount?: string
  amountNote?: string
  deadline?: string
  consortium?: string
}
