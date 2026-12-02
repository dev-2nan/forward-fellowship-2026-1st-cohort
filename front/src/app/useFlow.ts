import { useState } from 'react'
import type { RecordSummary } from '../data/back/types'
import type { DownloadResult, FoundNotice, HeaderNotice, SearchResult } from '../data/types'
import type { Current } from './current'
import { dateTime, stampNow } from './format'
import { loadRecordStamps, saveRecordStamps } from './recordStamps'
import type { Route } from './route'
import type { StepKey } from './steps'
import { useStoredState } from './stored'

// start(시작 선택) · setup(처음 실행 확인 · 설정) · team(팀 설정) · collect(공고 수집 설정) · history(분석 기록)는 공고의 단계가 아니라 시각을 남기지 않는다
const STEP_OF: Record<Exclude<Route, 'start' | 'setup' | 'team' | 'collect' | 'history'>, StepKey> = {
  search: 'search',
  select: 'select',
  upload: 'upload',
  judging: 'judge',
  judge: 'judge',
  report: 'result',
}

const toHeader = (n: FoundNotice): HeaderNotice => ({ numberCode: n.noticeId, title: n.title, deadline: dateTime(n.closeAt) || undefined })

/** 분석 기록 화면에서 연 기록. 1·2단계를 거치지 않았으므로 공고번호 · 마감은 모른다(지어내지 않고 비워 둔다) */
type Opened = { recordId: string; name: string; addedAt: string; files: number }

/** 연 기록의 머리: 기록 이름(= 판정 보고서의 group_name)만 알고, 공고번호는 비워 "공고문 확인 전"으로 둔다 */
const openedHeader = (o: Opened): HeaderNotice => ({ numberCode: '', title: o.name })

/** 연 기록의 단계 시각: 분석을 시작할 때 이 브라우저에 저장해 둔 실제 시각(recordStamps)을 쓴다.
 *  저장된 것이 없으면(다른 PC에서 분석한 기록 등) 1·2단계는 비워 두고(예시 시각을 쓰지 않음), 3단계는 백엔드 기록의 넣은 시각 */
function openedStamps(o: Opened): Current['stamps'] {
  const saved = loadRecordStamps(o.recordId)
  return {
    search: saved.search ?? { time: '' },
    select: saved.select ?? { time: '' },
    upload: saved.upload ?? { time: dateTime(o.addedAt).slice(5), note: `파일 ${o.files}개` },
  }
}

/** 1 → 2 → 3단계를 지나며 화면 사이에 넘기는 상태.
 *  result: 1단계 검색 결과(다시 돌아와도 남는다) · shortlist: 1단계에서 고른 공고 · picked: 2단계에서 보고 있는 공고
 *  downloads: 공고별로 받은 파일 · chosen: 3단계로 넘긴 공고 · stamps: 실제로 지나간 단계의 시각
 *  recordId: 3단계에서 분석 백엔드에 올려 분석을 시작한 기록(4·5단계가 이 기록을 본다)
 *  모두 sessionStorage 에 같이 저장한다. 3~5단계에서 새로고침해도 고른 공고가 예시 공고로 바뀌지 않는다. */
export function useFlow(route: Route) {
  const [result, setResult] = useStoredState<SearchResult | undefined>('result', undefined)
  const [shortlist, setShortlist] = useStoredState<FoundNotice[]>('shortlist', [])
  const [pickedId, setPickedId] = useStoredState<string | undefined>('picked', undefined)
  const [downloads, setDownloads] = useStoredState<Record<string, DownloadResult>>('downloads', {})
  const [chosen, setChosen] = useStoredState<FoundNotice | undefined>('chosen', undefined)
  const [stamps, setStamps] = useStoredState<Current['stamps']>('stamps', {})
  const [recordId, setRecordId] = useStoredState<string | undefined>('record', undefined)
  const [opened, setOpened] = useStoredState<Opened | undefined>('opened', undefined)
  const [uploadSession, setUploadSession] = useStoredState<number>('uploadSession', 0)

  // 단계에 처음 들어온 시각을 남긴다. 경로가 바뀐 렌더에서 바로 고친다(효과 안에서 상태를 바꾸지 않는다)
  const [seen, setSeen] = useState<Route>()
  if (seen !== route) {
    setSeen(route)
    if (route !== 'start' && route !== 'setup' && route !== 'team' && route !== 'collect' && route !== 'history') {
      const key = STEP_OF[route]
      setStamps((prev) => (prev[key] && !prev[key].skipped ? prev : { ...prev, [key]: { time: stampNow() } }))
    }
  }

  const toggle = (n: FoundNotice) =>
    setShortlist((prev) => (prev.some((p) => p.noticeId === n.noticeId) ? prev.filter((p) => p.noticeId !== n.noticeId) : [...prev, n]))

  const picked = shortlist.find((n) => n.noticeId === pickedId) ?? shortlist[0]

  // 화면 머리: 2단계에서는 보고 있는 공고, 그 밖에는 3단계로 넘긴 공고. 고른 공고가 없으면 빈 머리에 안내를 적는다
  // (1 · 2단계: 아직 고르지 않음, 3단계 이후: 직접 올린 공고, 4 · 5단계에 기록도 없으면: 예시 보고서). 앱에서는 예시 공고 머리를 띄우지 않는다
  const early = route === 'search' || route === 'select'
  const late = route === 'judge' || route === 'report'
  const headerSource = route === 'select' ? (picked ?? chosen) : chosen
  const emptyNote = early
    ? undefined
    : late && !recordId
      ? '예시 보고서 · 분석한 기록이 없어 예시 공고의 판정 보고서를 보여 줍니다'
      : '직접 올린 공고 · 올린 파일로 바로 적합 판정을 시작합니다'
  // 기록 화면에서 연 기록이면(고른 공고 없음) 그 기록의 이름으로 머리를 채운다
  const fromRecord = !headerSource && !early && opened?.recordId === recordId ? opened : undefined
  const notice = headerSource ? toHeader(headerSource) : fromRecord ? openedHeader(fromRecord) : null
  const current: Current = { notice, emptyNote: notice ? undefined : emptyNote, stamps }

  return {
    current,
    result,
    setResult,
    shortlist,
    toggle,
    picked,
    pick: setPickedId,
    downloads,
    setDownload: (id: string, d: DownloadResult) => setDownloads((prev) => ({ ...prev, [id]: d })),
    chosen,
    recordId,
    uploadSession,
    /** 3단계에서 2단계 공고의 파일을 모두 빼고 다른 파일을 올릴 때, 이전 공고명 연결을 끊는다(목록 상태는 유지) */
    detachNotice: () => {
      setChosen(undefined)
    },
    /** 3단계에서 분석을 시작했을 때. 고른 공고가 없는 직접 업로드(또는 공고 연결 해제)면 실제 분석 기록 이름으로 머리를 채운다 */
    setRecordId: (id: string | undefined, name?: string, fileCount = 0) => {
      if (id && !chosen && name) {
        setOpened({ recordId: id, name, addedAt: new Date().toISOString(), files: fileCount })
      } else {
        setOpened(undefined)
      }
      setRecordId(id)
      // 이 기록을 나중에 분석 기록 화면에서 다시 열 때 1~3단계 시각을 보여 주려고 저장해 둔다
      if (id) saveRecordStamps(id, stamps)
    },
    /** 다시 분석으로 만든 새 기록으로 바꾼다. 같은 공고이므로 머리(고른 공고 · 연 기록의 이름)와 1~3단계 시각은 두고, 4 · 5단계 시각만 지운다 */
    againRecord: (id: string) => {
      setOpened((prev) => (prev ? { ...prev, recordId: id } : prev))
      setRecordId(id)
      const kept = { search: stamps.search, select: stamps.select, upload: stamps.upload }
      setStamps(kept)
      saveRecordStamps(id, kept)
    },
    /** 분석 기록 화면에서 지난 기록을 연다. 그 기록은 지금 고른 공고와 상관없으므로 고른 공고와 단계 시각을 비운다 */
    openRecord: (s: RecordSummary) => {
      const o: Opened = { recordId: s.record.record_id, name: s.record.name, addedAt: s.record.added_at, files: s.record.files.length }
      setChosen(undefined)
      setOpened(o)
      setRecordId(o.recordId)
      setStamps(openedStamps(o))
    },
    /** 삭제한 기록이 현재 열려 있는 기록이면 흐름에서 비운다 */
    forgetRecords: (ids: string[]) => {
      if (recordId && ids.includes(recordId)) {
        setRecordId(undefined)
        setOpened(undefined)
      }
    },
    /** 1단계(공고 탐색)부터 새 흐름을 시작한다. 앞서 3단계 직행으로 건너뛴 표기가 남아 있으면 지운다 */
    startSearch: () => {
      setStamps((prev) => (prev.search?.skipped ? { search: { time: stampNow() } } : prev))
    },
    /** 1·2단계를 건너뛰고 3단계(파일 바로 업로드)부터 시작한다. 이전에 고른 공고 · 기록은 비우고 1·2단계는 건너뜀으로 남긴다 */
    startDirectUpload: () => {
      setChosen(undefined)
      setRecordId(undefined)
      setOpened(undefined)
      setUploadSession((n) => n + 1)
      setStamps({
        search: { time: '', skipped: true },
        select: { time: '', skipped: true },
        upload: { time: stampNow() },
      })
    },
    choose: (n: FoundNotice) => {
      setChosen(n)
      // 새 공고로 3단계부터 다시 지나가므로 이전 기록과 3단계 이후 시각을 지운다
      setRecordId(undefined)
      setOpened(undefined)
      setUploadSession((s) => s + 1)
      setStamps((prev) => ({ search: prev.search, select: prev.select }))
    },
  }
}
