import { useState } from 'react'
import type { DownloadResult, FoundNotice, HeaderNotice, SearchResult } from '../data/types'
import type { Current } from './current'
import { dateTime, stampNow } from './format'
import type { Route } from './route'
import type { StepKey } from './steps'
import { useStoredState } from './stored'

// setup(처음 실행 확인 · 설정)은 공고의 단계가 아니라 시각을 남기지 않는다
const STEP_OF: Record<Exclude<Route, 'setup'>, StepKey> = { search: 'search', select: 'select', upload: 'upload', judging: 'judge', judge: 'judge', report: 'result' }

const toHeader = (n: FoundNotice): HeaderNotice => ({ numberCode: n.noticeId, title: n.title, deadline: dateTime(n.closeAt) || undefined })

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

  // 단계에 처음 들어온 시각을 남긴다. 경로가 바뀐 렌더에서 바로 고친다(효과 안에서 상태를 바꾸지 않는다)
  const [seen, setSeen] = useState<Route>()
  if (seen !== route) {
    setSeen(route)
    if (route !== 'setup') {
      const key = STEP_OF[route]
      setStamps((prev) => (prev[key] ? prev : { ...prev, [key]: { time: stampNow() } }))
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
      : '직접 올린 공고 · 공고 정보는 분석이 끝나면 공고 파일에서 읽은 값으로 보입니다'
  const current: Current = { notice: headerSource ? toHeader(headerSource) : null, emptyNote: headerSource ? undefined : emptyNote, stamps }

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
    setRecordId,
    choose: (n: FoundNotice) => {
      setChosen(n)
      // 새 공고로 3단계부터 다시 지나가므로 이전 기록과 3단계 이후 시각을 지운다
      setRecordId(undefined)
      setStamps((prev) => ({ search: prev.search, select: prev.select }))
    },
  }
}
