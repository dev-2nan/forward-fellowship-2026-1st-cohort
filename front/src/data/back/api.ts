/* 분석 백엔드(back/ bidkit, FastAPI) API. 3~5단계와 처음 실행 · 설정 화면이 쓴다.
   주소는 VITE_BACK_URL 로 바꿀 수 있고, 기본은 '/back' 이다(개발 서버가 127.0.0.1:8765 로 넘겨 준다. vite.config.ts).
   요청 목록과 칸의 뜻: back/handover/README.md 6절. 응답 모양: ./types.ts(스키마 생성물), ./models.ts.
   백엔드의 칸 이름(snake_case)과 한글 값은 바꾸지 않고 그대로 쓴다(handover README 8절 7). */
import { aiText } from '../../app/format'
import type { BuildRequest, EnvironmentView, FolderDialogResult, LoginStatus, Message, ReviewRequest, StartRequest, StartupView } from './models'
import type {
  FolderGroup,
  HistoryRecord,
  JudgmentReport,
  LocalSettings,
  LocalSettingsView,
  ProgressEvent,
  RecordSummary,
  Review,
  SettingProblem,
  TeamSettingsView,
  WorkspaceSettings,
} from './types'

const BASE = (import.meta.env.VITE_BACK_URL as string | undefined)?.replace(/\/$/, '') || '/back'

/** 분석 백엔드에 닿지 못했을 때(꺼져 있음 등) */
export class BackOffline extends Error {}

/** 백엔드가 요청을 거절했을 때. message 는 백엔드가 준 한글 설명(detail)이라 그대로 보여 주면 된다.
 *  status: 400 틀린 요청 · 설정, 404 없음(분석 전 보고서 포함), 409 지금 할 수 없음(로그인 필요, 이미 분석함, 이미 도는 중) */
export class BackError extends Error {
  readonly status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

type Body = { json: unknown } | { form: FormData }

async function call<T>(method: 'GET' | 'POST' | 'PUT' | 'DELETE', path: string, body?: Body): Promise<T> {
  let res: Response
  try {
    res = await fetch(`${BASE}${path}`, {
      method,
      // 파일 올리기(FormData)는 브라우저가 경계값을 넣어 Content-Type 을 정하므로 적지 않는다
      headers: body && 'json' in body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? ('json' in body ? JSON.stringify(body.json) : body.form) : undefined,
    })
  } catch {
    throw new BackOffline('분석기에 연결하지 못했습니다.')
  }
  // 개발 서버의 프록시는 백엔드가 꺼져 있으면 502/504 를 돌려준다
  if (res.status === 502 || res.status === 503 || res.status === 504) throw new BackOffline('분석기에 연결하지 못했습니다.')
  if (res.status === 204) return undefined as T
  const data: unknown = await res.json().catch(() => null)
  if (!res.ok) throw new BackError(res.status, aiText(detail(data) ?? `분석기가 요청을 처리하지 못했습니다 (${res.status}).`))
  // 백엔드는 늘 JSON 을 준다. 성공인데 JSON 이 아니면 다른 서버(주소 설정 오류로 받은 웹 페이지 등)의 응답이다
  if (data === null) throw new BackError(res.status, '분석기의 응답을 읽지 못했습니다. 연결 설정을 확인하세요.')
  return data as T
}

/** FastAPI 오류의 detail. 보통 한글 문장이고, 요청 모양이 틀리면(422) 칸별 목록이다 */
function detail(data: unknown): string | undefined {
  const d = (data as { detail?: unknown } | null)?.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d)) return `요청 모양이 맞지 않습니다: ${d.map((x) => (x as { msg?: string }).msg ?? '').join(', ')}`
  return undefined
}

const json = (v: unknown): Body => ({ json: v })
const id = (recordId: string) => encodeURIComponent(recordId)

// ---------------------------------------------------------------- 처음 실행 · LLM

/** 화면이 켜질 때 한 번: 확인하고, 기초 정리만 남았으면 자동으로 시작한다 */
export const startup = () => call<StartupView>('POST', '/startup')
/** 처음 실행 확인만 (바꾸지 않음). 로그인 · 기초 정리를 기다리는 동안 몇 초마다 부른다 */
export const startupStatus = () => call<StartupView>('GET', '/startup')
export const llmStatus = () => call<LoginStatus>('GET', '/llm/status')
/** 구독 로그인 창을 연다. 끝나면 llmStatus 가 ready 가 된다 */
export const llmLogin = () => call<Message>('POST', '/llm/login')
/** Claude Code 로그아웃(계정을 바꿀 때). 이 컴퓨터의 Claude Code 전체가 풀린다. 분석 · 기초 정리가 도는 중이면 409 */
export const llmLogout = () => call<Message>('POST', '/llm/logout')

// ---------------------------------------------------------------- 설정

export const teamSettings = () => call<TeamSettingsView>('GET', '/settings')
/** 저장하지 않고 확인만. field 가 같은 입력칸 옆에 message 를 보여 준다 */
export const checkTeamSettings = (s: WorkspaceSettings) => call<SettingProblem[]>('POST', '/settings/check', json(s))
/** 바꾼 항목만 채워 보낸다(비운 항목 = 기본값). 틀리면 BackError(400) */
export const saveTeamSettings = (s: WorkspaceSettings) => call<TeamSettingsView>('PUT', '/settings', json(s))
export const localSettings = () => call<LocalSettingsView>('GET', '/settings/local')
export const checkLocalSettings = (s: LocalSettings) => call<SettingProblem[]>('POST', '/settings/local/check', json(s))
export const saveLocalSettings = (s: LocalSettings) => call<LocalSettingsView>('PUT', '/settings/local', json(s))

// ---------------------------------------------------------------- 이 컴퓨터

/** 이 컴퓨터에 폴더 고르기 창을 띄운다. 브라우저는 폴더의 실제 경로를 주지 않으므로 같은 컴퓨터의 백엔드가 창을 연다.
 *  사용자가 창을 닫을 때까지 기다린다. 닫았으면 path 가 빈 글자 */
export const pickFolder = (title: string, initial = '') => call<FolderDialogResult>('POST', '/system/folder-dialog', json({ title, initial }))

// ---------------------------------------------------------------- 기초 정리(환경세팅)

export const environment = () => call<EnvironmentView>('GET', '/environment')
/** 기초 정리를 직접 다시 시작한다(202). 진행은 environmentProgress */
export const buildEnvironment = (req: BuildRequest = {}) => call<Message>('POST', '/environment/build', json(req))
export const environmentProgress = () => call<ProgressEvent[]>('GET', '/environment/progress')

// ---------------------------------------------------------------- 분석 기록

export const records = () => call<RecordSummary[]>('GET', '/records')

/** 공고 파일을 올려 기록 하나를 만든다(분석 대기). 분석은 startRecords */
export function uploadRecord(name: string, files: File[]): Promise<HistoryRecord> {
  const form = new FormData()
  form.append('name', name)
  for (const f of files) form.append('files', f, f.name)
  return call<HistoryRecord>('POST', '/records', { form })
}

/** 폴더 안의 공고(하위 폴더) 목록을 미리 본다(기록을 만들지 않음). folder 를 비우면 자료 폴더 안의 '검토할 공고' 폴더 */
export const folderGroups = (folder = '') =>
  call<FolderGroup[]>('GET', `/records/folder/groups${folder ? `?folder=${encodeURIComponent(folder)}` : ''}`)

/** 폴더 안에서 사용자가 체크해 고른 공고(names)만 기록으로 넣는다(201). 분석은 돌려받은 ID로 startRecords */
export const addFolderRecords = (names: string[], folder = '') => call<HistoryRecord[]>('POST', '/records/folder', json({ folder, names }))

/** 분석 시작(202, 여러 기록 동시에). 진행은 recordProgress. 이미 분석했거나 도는 중이면 BackError(409) */
export const startRecords = (req: StartRequest) => call<Message>('POST', '/records/start', json(req))
/** 진행 중인 분석을 취소한다(202). 이 서버가 돌리는 분석이 아니면 409 */
export const cancelRecord = (recordId: string) => call<Message>('POST', `/records/${id(recordId)}/cancel`)
export const record = (recordId: string) => call<HistoryRecord>('GET', `/records/${id(recordId)}`)
/** 같은 파일로 새 기록을 만든다(다시 분석). 이전 기록은 그대로 */
export const recordAgain = (recordId: string) => call<HistoryRecord>('POST', `/records/${id(recordId)}/again`)
/** 분석 기록 하나를 삭제한다(작업 폴더에서 영구 제거). 실행 중인 기록은 409, 멈춘 기록 강제 삭제는 force: true */
export const deleteRecord = (recordId: string, force = false) =>
  call<HistoryRecord>('DELETE', `/records/${id(recordId)}${force ? '?force=true' : ''}`)
/** 분석 진행 알림(시간 순서). 마지막 줄의 stage 가 'finished' 이면 끝, 그 줄의 state 가 '오류' 이면 실패 */
export const recordProgress = (recordId: string) => call<ProgressEvent[]>('GET', `/records/${id(recordId)}/progress`)
/** 판정 보고서. 분석 전 · 중이면 BackError(404) */
export const report = (recordId: string) => call<JudgmentReport>('GET', `/records/${id(recordId)}/report`)
/** 사람의 검토들. 마지막 것이 유효하다 */
export const reviews = (recordId: string) => call<Review[]>('GET', `/records/${id(recordId)}/reviews`)
export const saveReview = (recordId: string, req: ReviewRequest) => call<Review>('POST', `/records/${id(recordId)}/reviews`, json(req))

/** 진행 알림 목록이 끝났는지: 마지막 줄의 stage 가 finished */
export function finished(events: ProgressEvent[]): { done: boolean; failed?: string; cancelled?: boolean } {
  const last = events.at(-1)
  if (last?.stage !== 'finished') return { done: false }
  if (last.state === '취소') return { done: true, cancelled: true }
  return last.state === '오류' ? { done: true, failed: last.message } : { done: true }
}

