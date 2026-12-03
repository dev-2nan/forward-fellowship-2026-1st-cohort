/* 팀 설정 화면의 값 다루기(시안).
   팀 설정(GET /settings)의 fields 를 입력칸 글자로 바꾸고, 입력한 글자를 다시 저장할 값으로 되돌린다.
   "바뀜"은 기본값(config.toml)과 다른지로 정한다. 묶음은 바꿨을 때 생기는 일(다음 분석부터 / 기초 정리 다시)로 나눈다. */
import type { SettingField, WorkspaceSettings } from '../../data/back/types'

/** 입력 종류마다의 입력칸 글자. 목록은 쉼표로 이은 글자, 역할 · 묶음별 값은 키마다 글자, 증빙 폴더는 줄 목록 */
export type ProofRow = { path: string; kind: string }
export type DraftValue = string | Record<string, string> | ProofRow[]
export type TeamDraft = Record<string, DraftValue>

export type Section = { id: string; title: string; effect: string; keys: string[] }

/** 바꿨을 때 생기는 일로 묶는다. 백엔드 fields 의 effect 와 같은 내용을 묶음 머리에 한 번만 적는다 */
export const SECTIONS: Section[] = [
  {
    id: 'judge',
    title: '판정 기준',
    effect: '저장하면 다음 분석부터 이 기준으로 판정합니다. 이미 끝난 분석은 그대로 유지됩니다.',
    keys: ['business_domains', 'judgment_memo', 'similar_performance_years'],
  },
  {
    id: 'read',
    title: '자료 읽기',
    effect: '변경하면 회사 자료 기초 정리를 다시 진행합니다. 진행하는 동안에는 새 분석을 시작할 수 없습니다.',
    keys: ['company_name', 'confidential_keywords', 'input_folders', 'proof_folders'],
  },
  {
    id: 'links',
    title: '평가 연결 키워드',
    effect: '평가 항목과 회사 자료를 연결하는 키워드입니다. 보통은 기본값을 그대로 사용하며, 저장하면 다음 분석부터 반영됩니다.',
    keys: ['evaluation_links'],
  },
]

/** 유사 실적 기간 설명. 입력한 햇수를 문장에 넣어 바로 읽히게 한다 (비어 있으면 N년) */
export function similarYearsCopy(years: string): string {
  return `공고 기준일로부터 ${years.trim() || 'N'}년 안에 끝난 실적만 유사 실적으로 인정합니다.`
}

/** 화면 문구. 백엔드 설명(config.py team_setting_fields)은 "~한다" 말투라 정중한 합니다체로 맞춘다. 없는 칸은 백엔드 문구 그대로 */
export const TEAM_COPY: Record<string, string> = {
  business_domains: '우리 회사가 수행하는 사업 영역을 단어로 입력합니다. 공고 주제에 이 키워드가 없으면 비권장, 애매하면 조건부 권장으로 분류됩니다.',
  judgment_memo: 'AI가 판단할 때 추가로 참고할 기준을 적습니다. 비워 두면 기본 기준으로 판단합니다.',
  similar_performance_years: similarYearsCopy(''),
  company_name: '실적증명서 · 인증서가 우리 회사 문서인지 확인할 때 사용합니다.',
  confidential_keywords: '파일 이름이나 문서 앞부분에 이 키워드가 있으면 해당 파일은 읽지도, AI에 보내지도 않습니다.',
  input_folders: '내 컴퓨터 설정의 "자료 폴더" 바로 아래에서 어떤 폴더가 어떤 자료인지 연결합니다. 실제 폴더 이름이 다르면 여기서 맞춰 주세요.',
  proof_folders: '위 역할 폴더의 "회사 자료" 하위 폴더를 지정합니다. 이 폴더에 넣은 파일은 별도 검증 없이 원본 증빙으로 바로 인정합니다.',
  evaluation_links: '공고의 평가 항목에 이 키워드가 있으면, 해당하는 회사 자료 묶음을 근거로 연결합니다.',
}

/** 역할 폴더 칸 아래에 한 줄로 붙는 설명: 이 폴더에 무엇을 두고 어디에 쓰이는지 */
export const ROLE_HINT: Record<string, string> = {
  sample_notices: '회사가 실제로 입찰했던 공고 묶음을 둡니다. AI가 판단할 때 참고 사례로 씁니다.',
  past_proposals: '작성을 마친 제안서 가운데 AI가 판단할 때 참고할 제안서를 둡니다.',
  company_records: '실적 · 증빙 · 인력 자료와 교육 과정 같은 사내 자료를 둡니다.',
  past_results: '지난 제안서로 받은 평가 결과와 피드백을 둡니다.',
  target_notices: '공고 검색에서 내려받은 공고가 저장되는 곳입니다. 하위 폴더 하나를 공고 하나로 보고 분석합니다.',
}

const asList = (v: unknown) => (Array.isArray(v) ? v.map(String) : [])
const asMap = (v: unknown) => (v && typeof v === 'object' && !Array.isArray(v) ? (v as Record<string, unknown>) : {})
const splitList = (text: string) =>
  text
    .split(',')
    .map((x) => x.trim())
    .filter(Boolean)

/** 객체 키 순서 차이에 영향받지 않도록 정규화해 비교한다 */
function stableStringify(value: unknown): string {
  if (Array.isArray(value)) return `[${value.map(stableStringify).join(',')}]`
  if (value && typeof value === 'object') {
    const entries = Object.entries(value as Record<string, unknown>).sort(([a], [b]) => a.localeCompare(b))
    return `{${entries.map(([k, v]) => `${JSON.stringify(k)}:${stableStringify(v)}`).join(',')}}`
  }
  return JSON.stringify(value)
}

/** 저장된 값 → 입력칸 글자 */
export function toDraft(f: SettingField, value: unknown): DraftValue {
  switch (f.input) {
    case 'text_list':
      return asList(value).join(', ')
    case 'role_folders':
      return Object.fromEntries(Object.entries(asMap(value)).map(([k, v]) => [k, String(v)]))
    case 'keyword_groups':
      return Object.fromEntries(Object.entries(asMap(value)).map(([k, v]) => [k, asList(v).join(', ')]))
    case 'proof_folders':
      return Object.entries(asMap(value)).map(([path, kind]) => ({ path, kind: String(kind) }))
    default:
      return value === null || value === undefined ? '' : String(value)
  }
}

/** 입력칸 글자 → 저장할 값(PUT /settings 의 칸) */
export function fromDraft(f: SettingField, d: DraftValue): unknown {
  switch (f.input) {
    case 'text_list':
      return splitList(d as string)
    case 'number': {
      const raw = String(d ?? '').trim()
      if (!raw) return null
      const n = Number(raw)
      return Number.isFinite(n) ? n : null
    }
    case 'role_folders':
      return Object.fromEntries(Object.entries(d as Record<string, string>).map(([k, v]) => [k, v.trim()]))
    case 'keyword_groups':
      return Object.fromEntries(Object.entries(d as Record<string, string>).map(([k, v]) => [k, splitList(v)]))
    case 'proof_folders':
      return Object.fromEntries((d as ProofRow[]).filter((r) => r.path.trim()).map((r) => [r.path.trim(), r.kind]))
    default:
      return (d as string).trim()
  }
}

export const draftFrom = (fields: SettingField[]): TeamDraft => Object.fromEntries(fields.map((f) => [f.key, toDraft(f, f.current)]))

/** 기본값에서 바뀌었는지(지금 입력 기준) */
export const isChanged = (f: SettingField, d: DraftValue) => stableStringify(fromDraft(f, d)) !== stableStringify(f.default)

/** 저장하지 않은 변경이 있는지(불러온 값 기준) */
export const isDirty = (f: SettingField, d: DraftValue) => stableStringify(fromDraft(f, d)) !== stableStringify(f.current)

/** 기준 경로 뒤에 하위 폴더 이름을 구분자(\ 또는 /)에 맞춰 이어 붙인다 */
export function joinSubPath(base: string, sub: string): string {
  const cleanBase = base.replace(/[\\/]+$/, '')
  const cleanSub = sub.replace(/^[\\/]+/, '')
  if (!cleanBase) return cleanSub
  if (!cleanSub) return cleanBase
  const sep = cleanBase.includes('\\') && !cleanBase.includes('/') ? '\\' : '/'
  return `${cleanBase}${sep}${cleanSub}`
}

/** 입력 → 저장할 팀 설정(PUT /settings). 백엔드는 "통째로 바꾸고, 바꾼 항목만 채우고 나머지는 비움 = 기본값"이라
 *  기본값과 다른 항목만 담는다(기본값으로 되돌린 항목은 빠져서 기본값을 따라간다) */
export function settingsFrom(fields: SettingField[], draft: TeamDraft): WorkspaceSettings {
  return Object.fromEntries(fields.filter((f) => isChanged(f, draft[f.key])).map((f) => [f.key, fromDraft(f, draft[f.key])])) as WorkspaceSettings
}
