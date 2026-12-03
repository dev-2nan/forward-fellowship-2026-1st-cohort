/* 수집기(collector/, Flask) API. 1·2단계 공고 탐색 · 선택이 쓴다.
   주소는 VITE_COLLECTOR_URL 로 바꿀 수 있고, 기본은 '/collector' 다(개발 서버가 127.0.0.1:8766 로 넘겨 준다. vite.config.ts).
   수집기의 응답은 파이썬 이름(snake_case)이라 여기서 화면 이름(camelCase)으로 바꾼다. */
import type { DownloadResult, FoundNotice, NoticeKind, ReceivedFile, SearchQuery, SearchResult } from './types'

const BASE = (import.meta.env.VITE_COLLECTOR_URL as string | undefined)?.replace(/\/$/, '') || '/collector'

/** 수집기에 닿지 못했을 때(꺼져 있음 등). 화면은 예시 결과로 넘어갈 수 있다 */
export class CollectorOffline extends Error {}

async function call<T>(path: string, body?: unknown): Promise<T> {
  let res: Response
  try {
    res = await fetch(`${BASE}${path}`, {
      method: body === undefined ? 'GET' : 'POST',
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new CollectorOffline('수집기에 연결하지 못했습니다.')
  }
  // 개발 서버의 프록시는 수집기가 꺼져 있으면 502/504 를 돌려준다
  if (res.status === 502 || res.status === 503 || res.status === 504) throw new CollectorOffline('수집기에 연결하지 못했습니다.')
  const data = await res.json().catch(() => null)
  if (!data) throw new Error(`수집기 응답을 읽지 못했습니다 (${res.status}).`)
  if (!data.ok) throw new Error(data.error ?? '수집기가 요청을 처리하지 못했습니다.')
  return data as T
}

type RawAttachment = { name: string; url: string; origin?: string; doc?: string }
type RawNotice = {
  source: string
  notice_id: string
  title: string
  org: string
  posted_at?: string | null
  close_at?: string | null
  url: string
  kind: string
  attachments: RawAttachment[]
  matched: string[]
  notice_kind?: string
}

const fromRaw = (n: RawNotice): FoundNotice => ({
  source: n.source,
  noticeId: n.notice_id,
  title: n.title,
  org: n.org,
  postedAt: n.posted_at ?? undefined,
  closeAt: n.close_at ?? undefined,
  url: n.url,
  kind: n.kind,
  attachments: n.attachments.map((a) => ({ name: a.name, url: a.url, origin: a.origin || undefined, doc: a.doc || undefined })),
  matched: n.matched ?? [],
})

const toRaw = (n: FoundNotice): RawNotice => ({
  source: n.source,
  notice_id: n.noticeId,
  title: n.title,
  org: n.org,
  posted_at: n.postedAt ?? null,
  close_at: n.closeAt ?? null,
  url: n.url,
  kind: n.kind,
  attachments: n.attachments.map((a) => ({ name: a.name, url: a.url, origin: a.origin ?? '', doc: a.doc ?? '' })),
  matched: n.matched,
})

export type CollectorState = {
  /** 나라장터 API 키가 저장돼 있는지 */
  hasG2bKey: boolean
  /** 키 만료까지 남은 날(만료일을 넣었을 때만). 0 이하면 만료 */
  keyDaysLeft?: number
  /** 수집기에 저장한 기본 검색 조건 */
  defaults?: Partial<SearchQuery>
}

/** 수집기 상태: API 키 유무와 기본 검색 조건 */
export async function fetchState(): Promise<CollectorState> {
  type Raw = {
    sources: { id: string; has_key: boolean; days_left?: number | null }[]
    default_search?: { include?: string[]; exclude?: string[]; max_count?: number; lookback_days?: number; kinds?: NoticeKind[] }
  }
  const d = await call<Raw>('/api/state')
  const s = d.default_search
  return {
    hasG2bKey: d.sources.some((x) => x.id === 'g2b' && x.has_key),
    keyDaysLeft: d.sources.find((x) => x.id === 'g2b')?.days_left ?? undefined,
    defaults: s && { include: s.include, exclude: s.exclude, maxCount: s.max_count, lookbackDays: s.lookback_days, kinds: s.kinds },
  }
}

export async function searchNotices(q: SearchQuery): Promise<SearchResult> {
  const d = await call<{ notices: RawNotice[]; excluded: number; warnings: string[] }>('/api/search', {
    source: q.source,
    include: q.include,
    exclude: q.exclude,
    max_count: q.maxCount,
    lookback_days: q.lookbackDays,
    kinds: q.kinds,
  })
  return { query: q, notices: d.notices.map(fromRaw), excluded: d.excluded ?? 0, warnings: d.warnings ?? [] }
}

/** 받아 둔 공고 파일 목록. 받지 않은 공고면 빈 목록 */
export async function receivedFiles(noticeId: string): Promise<ReceivedFile[]> {
  const d = await call<{ files: ReceivedFile[] }>(`/api/notice-files?notice_id=${encodeURIComponent(noticeId)}`)
  return d.files
}

/** 받아 둔 공고 파일 하나의 내용. 3단계가 받아서 분석 백엔드에 올린다(src/data/back/api.ts uploadRecord).
 *  수집기는 그 공고 폴더 바로 아래의 파일만 준다(공고정보.txt · 받는 중인 .part 제외) */
export async function receivedFileContent(noticeId: string, name: string): Promise<File> {
  const query = `notice_id=${encodeURIComponent(noticeId)}&name=${encodeURIComponent(name)}`
  let res: Response
  try {
    res = await fetch(`${BASE}/api/notice-file?${query}`)
  } catch {
    throw new CollectorOffline('수집기에 연결하지 못했습니다.')
  }
  if (res.status === 502 || res.status === 503 || res.status === 504) throw new CollectorOffline('수집기에 연결하지 못했습니다.')
  if (!res.ok) {
    // 실패하면 다른 요청처럼 {ok: false, error} JSON 이 온다
    const data = (await res.json().catch(() => null)) as { error?: string } | null
    throw new Error(data?.error ?? `수집기에서 파일을 받지 못했습니다: ${name}`)
  }
  return new File([await res.blob()], name)
}

/** 공고 첨부(+ 제안요청정보 e발주 첨부)를 수집기 저장 폴더의 '공고명_마감일' 폴더에 받는다 */
export async function downloadNotice(n: FoundNotice): Promise<DownloadResult> {
  const d = await call<Omit<DownloadResult, 'files'> & { warning?: string | null }>('/api/download', { notice: toRaw(n) })
  const files = await receivedFiles(n.noticeId)
  return { folder: d.folder, saved: d.saved, skipped: d.skipped, failed: d.failed, warning: d.warning ?? undefined, files }
}

/** 수집기는 열린 화면이 5분 넘게 없으면 스스로 꺼진다. 이 화면이 열려 있는 동안 30초마다 살아 있다고 알린다 */
export function keepCollectorAlive(): () => void {
  const beat = () => void fetch(`${BASE}/api/heartbeat`, { method: 'POST' }).catch(() => {})
  beat()
  const id = window.setInterval(beat, 30_000)
  return () => window.clearInterval(id)
}

// ---------------------------------------------------------------- 공고 수집 설정 (설정 › 공고 수집 탭)

/** 공고 수집 설정 탭이 보는 값(GET /api/state). 키 자체는 돌려주지 않고 있는지만 안다 */
export type CollectorSettings = {
  hasKey: boolean
  /** 키 만료일(YYYY-MM-DD)과 남은 날. 넣지 않았으면 없다 */
  keyExpiry?: string
  daysLeft?: number
  /** 직접 지정한 저장 폴더(받는 방식이 custom 일 때 쓴다) */
  downloadDir: string
  /** 받는 곳. auto: 자료 폴더/검토할 공고 폴더(팀 설정, 예: 06_성능테스트)로 자동 · custom: downloadDir.
   *  path 는 지금 실제로 받는 곳. 자동인데 자료 폴더를 아직 정하지 않았거나 분석 백엔드가 꺼져 있으면
   *  fallback 이 참이고 수집기의 나라장터_공고 폴더에 받으며, autoProblem 에 이유가 있다 */
  download: DownloadPlace
  /** 오늘(한국 시각) 나라장터 API 를 부른 횟수와 하루 한도 */
  usage: { today: number; limit: number }
}

export type DownloadMode = 'auto' | 'custom'
export type DownloadPlace = { mode: DownloadMode; path: string; autoPath?: string; autoProblem?: string; fallback: boolean }

export async function fetchCollectorSettings(): Promise<CollectorSettings> {
  type Raw = {
    sources: { id: string; has_key: boolean; key_expiry?: string | null; days_left?: number | null }[]
    download_dir: string
    download?: { mode: DownloadMode; path: string; auto_path?: string | null; auto_problem?: string | null; fallback?: boolean }
    api_usage: { today: number; limit: number }
  }
  const d = await call<Raw>('/api/state')
  const g2b = d.sources.find((x) => x.id === 'g2b')
  return {
    hasKey: !!g2b?.has_key,
    keyExpiry: g2b?.key_expiry ?? undefined,
    daysLeft: g2b?.days_left ?? undefined,
    downloadDir: d.download_dir,
    // 예전 수집기(받는 방식이 없던 버전)는 직접 지정으로 본다
    download: d.download
      ? { mode: d.download.mode, path: d.download.path, autoPath: d.download.auto_path ?? undefined, autoProblem: d.download.auto_problem ?? undefined, fallback: !!d.download.fallback }
      : { mode: 'custom', path: d.download_dir, fallback: false },
    usage: d.api_usage,
  }
}

/** 저장할 것만 담는다. apiKey 를 비우면 저장된 키를 그대로 둔다. keyExpiry 를 빈 글자로 주면 만료일을 지운다 */
export type CollectorSettingsInput = { apiKey?: string; keyExpiry?: string; dailyLimit?: number; downloadDir?: string; downloadMode?: DownloadMode }

/** 나라장터 설정 저장(POST /api/settings). 새 키는 수집기가 바로 나라장터에 확인하고, 아직 통하지 않으면 저장한 뒤 warning 을 준다(막 승인된 키는 1~2시간 뒤 통함) */
export async function saveCollectorSettings(s: CollectorSettingsInput): Promise<{ warning?: string }> {
  const d = await call<{ warning?: string | null }>('/api/settings', {
    source: 'g2b',
    ...(s.apiKey ? { api_key: s.apiKey } : {}),
    ...(s.keyExpiry !== undefined ? { key_expiry: s.keyExpiry } : {}),
    ...(s.dailyLimit !== undefined ? { api_daily_limit: s.dailyLimit } : {}),
    ...(s.downloadDir ? { download_dir: s.downloadDir } : {}),
    ...(s.downloadMode ? { download_mode: s.downloadMode } : {}),
  })
  return { warning: d.warning ?? undefined }
}

/** 이 컴퓨터의 폴더 선택 창(수집기가 띄움, POST /api/pick-folder). 창을 닫으면 빈 글자 */
export async function pickCollectorFolder(initial: string, title: string): Promise<string> {
  const d = await call<{ path: string }>('/api/pick-folder', { initial, title })
  return d.path
}
