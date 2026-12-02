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
    effect: '저장하면 다음 분석부터 이 기준으로 판정해요. 이미 끝난 분석은 그대로예요.',
    keys: ['business_domains', 'judgment_memo', 'similar_performance_years'],
  },
  {
    id: 'read',
    title: '자료 읽기',
    effect: '바꾸면 회사 자료 기초 정리를 다시 해요(파일을 다시 읽음). 그동안은 분석을 시작할 수 없어요.',
    keys: ['company_name', 'confidential_keywords', 'input_folders', 'proof_folders'],
  },
  {
    id: 'links',
    title: '평가 연결 키워드',
    effect: '평가 항목과 회사 자료를 잇는 말이에요. 대부분 그대로 둬요. 저장하면 다음 분석부터 반영돼요.',
    keys: ['evaluation_links'],
  },
]

/** 역할 폴더의 화면 표시 이름. 백엔드 기본 이름에 붙은 개발/테스트 표기를 화면에서는 정리한다 */
export const ROLE_LABEL: Record<string, string> = {
  target_notices: '검토할 공고',
}

/** 백엔드 확인 · 경고 문구 속 역할 이름("검토할 공고 (성능 테스트)")을 화면 표시 이름("검토할 공고")으로 맞춘다 */
export const cleanRoleText = (text: string) => text.replaceAll('검토할 공고 (성능 테스트)', '검토할 공고')

/** 화면 문구. 백엔드 설명(config.py team_setting_fields)은 "~한다" 말투라 부드럽게 바꾼다. 없는 칸은 백엔드 문구 그대로 */
export const TEAM_COPY: Record<string, string> = {
  business_domains: '우리 회사가 하는 사업을 단어로 적어요. 공고 주제에 이 말이 없으면 비권장, 애매하면 조건부 권장이 돼요.',
  judgment_memo: '팀의 판단 원칙을 글로 적어요. AI가 판정할 때 지침으로 받아 참고하고, 보고서에도 어떤 메모로 판정했는지 남아요. 비워 두면 쓰지 않아요.',
  similar_performance_years: '공고 기준일부터 이 햇수 안에 끝난 실적만 비슷한 실적으로 세요.',
  company_name: '실적증명서 · 인증서가 정말 우리 회사 것인지 확인할 때 써요.',
  confidential_keywords: '파일 이름이나 문서 앞부분에 이 말이 있으면 그 파일은 읽지도, AI에 보내지도 않아요.',
  input_folders: '내 컴퓨터 설정의 "자료 폴더" 바로 아래에서 어떤 폴더가 어떤 자료인지 연결해요. 실제 폴더 이름이 다르면 여기서 맞춰요.',
  proof_folders: '위 역할 폴더의 "회사 자료" 폴더 안에 있는 하위 폴더를 지정해요. 이 폴더에 넣은 파일은 따로 따지지 않고 원본 증빙으로 바로 인정해요.',
  evaluation_links: '공고의 평가 항목 글자에 이 말이 있으면, 회사 자료의 그 묶음을 그 항목의 근거로 이어 줘요.',
}

const asList = (v: unknown) => (Array.isArray(v) ? v.map(String) : [])
const asMap = (v: unknown) => (v && typeof v === 'object' && !Array.isArray(v) ? (v as Record<string, unknown>) : {})
const splitList = (text: string) =>
  text
    .split(',')
    .map((x) => x.trim())
    .filter(Boolean)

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
    case 'number':
      return Number(d)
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
export const isChanged = (f: SettingField, d: DraftValue) => JSON.stringify(fromDraft(f, d)) !== JSON.stringify(f.default)

/** 저장하지 않은 변경이 있는지(불러온 값 기준) */
export const isDirty = (f: SettingField, d: DraftValue) => JSON.stringify(fromDraft(f, d)) !== JSON.stringify(f.current)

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
