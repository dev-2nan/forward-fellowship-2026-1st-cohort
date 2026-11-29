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
  format: 'PDF' | 'HWP' | 'HWPX' | 'XLSX' | 'DOCX'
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
