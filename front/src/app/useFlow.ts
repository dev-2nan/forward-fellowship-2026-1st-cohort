import { useCallback, useMemo, useState } from 'react'
import type { HistoryRecord, RecordSummary, Review } from '../data/back/types'
import type { DownloadResult, FoundNotice, HeaderNotice, SearchResult } from '../data/types'
import type { Current, WorkspaceTabItem } from './current'
import { dateTime, stampNow } from './format'
import { loadRecordStamps, saveRecordStamps } from './recordStamps'
import { go, type Route } from './route'
import type { StepKey, StepStamps } from './steps'
import { useStoredState } from './stored'
import { useTabStatuses } from './useTabStatuses'

/** 탭이 머물 수 있는 경로(설정 · 분석 기록 같은 전역 화면은 제외) */
export type TabRoute = 'start' | 'search' | 'select' | 'upload' | 'judging' | 'judge' | 'report'

const STEP_OF: Partial<Record<Route, StepKey>> = {
  search: 'search',
  select: 'select',
  upload: 'upload',
  judging: 'judge',
  judge: 'judge',
  report: 'result',
}

const isTabRoute = (r: Route): r is TabRoute =>
  r === 'start' || r === 'search' || r === 'select' || r === 'upload' || r === 'judging' || r === 'judge' || r === 'report'

const toHeader = (n: FoundNotice): HeaderNotice => ({ numberCode: n.noticeId, title: n.title, deadline: dateTime(n.closeAt) || undefined })

/** 분석 기록 화면에서 열었거나 직접 업로드로 시작한 기록 */
type Opened = { recordId: string; name: string; addedAt: string; files: number }

const openedHeader = (o: Opened): HeaderNotice => ({ numberCode: '', title: o.name })

/** 공고 작업 탭 하나. 각 탭은 독립된 공고 · 분석 기록 · 진행 시각 · 현재 단계를 가진다. */
type NoticeTab = {
  id: string
  route: TabRoute
  chosen?: FoundNotice
  recordId?: string
  opened?: Opened
  stamps: Partial<StepStamps>
  uploadSession: number
  savedReview?: { recordId?: string; review: Review }
}

const makeTab = (route: TabRoute = 'start', patch: Partial<NoticeTab> = {}): NoticeTab => ({
  id: `tab-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`,
  route,
  stamps: {},
  uploadSession: 0,
  ...patch,
})

function openedStamps(o: Opened): Partial<StepStamps> {
  const saved = loadRecordStamps(o.recordId)
  return {
    search: saved.search ?? { time: '' },
    select: saved.select ?? { time: '' },
    upload: saved.upload ?? { time: dateTime(o.addedAt).slice(5), note: `파일 ${o.files}개` },
  }
}

function tabLabel(tab: NoticeTab, active: boolean, picked?: FoundNotice): { title: string; empty: boolean } {
  if (tab.chosen) return { title: tab.chosen.title, empty: false }
  if (tab.opened) return { title: tab.opened.name, empty: false }
  if (active && tab.route === 'select' && picked) return { title: picked.title, empty: false }
  if (tab.route === 'search') return { title: '공고 탐색', empty: true }
  if (tab.route === 'select') return { title: '공고 선택', empty: true }
  if (tab.route === 'upload') return { title: '직접 파일 업로드', empty: true }
  return { title: '새 공고', empty: true }
}

const INITIAL_TAB = makeTab('start')

/** 다중 공고 크롬 탭형 워크스페이스 상태.
 *  검색 결과 · 살펴볼 공고 · 받은 파일 캐시는 탭끼리 공유하고, 각 탭은 자기만의 공고 · 분석 기록 · 1~5단계 시각을 독립 유지한다.
 *  sessionStorage 에 저장돼 새로고침해도 열린 탭과 진행 중 기록이 그대로 남는다. */
export function useFlow(route: Route) {
  const [result, setResult] = useStoredState<SearchResult | undefined>('result', undefined)
  const [shortlist, setShortlist] = useStoredState<FoundNotice[]>('shortlist', [])
  const [pickedId, setPickedId] = useStoredState<string | undefined>('picked', undefined)
  const [downloads, setDownloads] = useStoredState<Record<string, DownloadResult>>('downloads', {})
  const [tabs, setTabs] = useStoredState<NoticeTab[]>('tabs', [INITIAL_TAB])
  const [activeTabId, setActiveTabId] = useStoredState<string>('activeTab', INITIAL_TAB.id)

  const activeTab = useMemo(() => tabs.find((t) => t.id === activeTabId) ?? tabs[0] ?? INITIAL_TAB, [tabs, activeTabId])

  const updateTab = useCallback(
    (id: string, fn: (tab: NoticeTab) => NoticeTab) => {
      setTabs((prev) => {
        const list = prev.length > 0 ? prev : [INITIAL_TAB]
        return list.map((t) => (t.id === id ? fn(t) : t))
      })
    },
    [setTabs],
  )

  const updateActive = useCallback(
    (fn: (tab: NoticeTab) => NoticeTab) => {
      updateTab(activeTab.id, fn)
    },
    [activeTab.id, updateTab],
  )

  // 열린 탭 중 분석 기록이 있는 것들의 백그라운드 상태(실행 중 6/9 · 완료 판정 · 실패)를 실시간 폴링한다
  const tabRecordIds = useMemo(() => tabs.map((t) => t.recordId).filter((id): id is string => Boolean(id)), [tabs])
  const handleCompleted = useCallback(
    (doneIds: string[]) => {
      const doneSet = new Set(doneIds)
      setTabs((prev) => {
        let changed = false
        const next = prev.map((t) => {
          // 백그라운드 탭이 분석을 마치면 클릭 시 바로 4단계 판정 근거로 열리게 경로를 갱신한다
          if (t.id !== activeTab.id && t.route === 'judging' && t.recordId && doneSet.has(t.recordId)) {
            changed = true
            return { ...t, route: 'judge' as const }
          }
          return t
        })
        return changed ? next : prev
      })
    },
    [activeTab.id, setTabs],
  )
  const statuses = useTabStatuses(tabRecordIds, handleCompleted)

  // 현재 탭의 경로와 단계 도달 시각을 동기화한다(렌더 단계에서 바로 보정해 추가 효과를 피한다)
  const [syncKey, setSyncKey] = useState('')
  const curSyncKey = `${activeTab.id}:${route}`
  if (syncKey !== curSyncKey) {
    setSyncKey(curSyncKey)
    if (isTabRoute(route) && !(route === 'start' && (activeTab.chosen || activeTab.recordId))) {
      const stepKey = STEP_OF[route]
      setTabs((prev) =>
        prev.map((t) => {
          if (t.id !== activeTab.id) return t
          const nextStamps = stepKey && (!t.stamps[stepKey] || t.stamps[stepKey]?.skipped) ? { ...t.stamps, [stepKey]: { time: stampNow() } } : t.stamps
          if (t.route === route && nextStamps === t.stamps) return t
          return { ...t, route, stamps: nextStamps }
        }),
      )
    }
  }

  const toggle = (n: FoundNotice) =>
    setShortlist((prev) => (prev.some((p) => p.noticeId === n.noticeId) ? prev.filter((p) => p.noticeId !== n.noticeId) : [...prev, n]))

  const picked = shortlist.find((n) => n.noticeId === pickedId) ?? shortlist[0]

  const early = route === 'search' || route === 'select'
  const late = route === 'judge' || route === 'report'
  const headerSource = route === 'select' ? (picked ?? activeTab.chosen) : activeTab.chosen
  const emptyNote = early
    ? undefined
    : late && !activeTab.recordId
      ? '예시 보고서 · 분석한 기록이 없어 예시 공고의 판정 보고서를 보여 줍니다'
      : '직접 올린 공고 · 올린 파일로 바로 적합 판정을 시작합니다'
  const fromRecord = !headerSource && !early && activeTab.opened?.recordId === activeTab.recordId ? activeTab.opened : undefined
  const notice = headerSource ? toHeader(headerSource) : fromRecord ? openedHeader(fromRecord) : null

  const selectTab = useCallback(
    (tabId: string) => {
      const target = tabs.find((t) => t.id === tabId)
      if (!target) return
      setActiveTabId(target.id)
      // 백그라운드에서 이미 끝난 분석 탭을 누르면 처리 중 대신 4단계 판정 근거로 바로 연다
      const live = target.recordId ? statuses[target.recordId] : undefined
      const nextRoute: TabRoute = target.route === 'judging' && live?.state === 'done' ? 'judge' : target.route
      if (nextRoute !== target.route) updateTab(target.id, (t) => ({ ...t, route: nextRoute }))
      go(nextRoute)
    },
    [setActiveTabId, statuses, tabs, updateTab],
  )

  const newTab = useCallback(() => {
    const created = makeTab('start')
    setTabs((prev) => [...prev, created])
    setActiveTabId(created.id)
    go('start')
  }, [setActiveTabId, setTabs])

  const closeTab = useCallback(
    (tabId: string) => {
      const idx = tabs.findIndex((t) => t.id === tabId)
      if (idx < 0) return
      if (tabs.length <= 1) {
        const fresh = makeTab('start')
        setTabs([fresh])
        setActiveTabId(fresh.id)
        if (isTabRoute(route)) go('start')
        return
      }
      const nextTabs = tabs.filter((t) => t.id !== tabId)
      setTabs(nextTabs)
      if (activeTab.id === tabId) {
        const fallback = nextTabs[Math.min(idx, nextTabs.length - 1)]
        setActiveTabId(fallback.id)
        if (isTabRoute(route)) go(fallback.route)
      }
    },
    [activeTab.id, route, setActiveTabId, setTabs, tabs],
  )

  const workspaceItems: WorkspaceTabItem[] = useMemo(
    () =>
      tabs.map((t) => {
        const active = t.id === activeTab.id
        const { title, empty } = tabLabel(t, active, picked)
        const live = t.recordId ? statuses[t.recordId] : undefined
        const status =
          live ??
          (t.savedReview && t.savedReview.recordId === t.recordId
            ? { state: 'done' as const, verdict: t.savedReview.review.final_verdict }
            : t.route === 'judging' && t.recordId
              ? { state: 'running' as const }
              : undefined)
        return { id: t.id, title, empty, active, recordId: t.recordId, status }
      }),
    [activeTab.id, picked, statuses, tabs],
  )

  const current: Current = {
    notice,
    emptyNote: notice ? undefined : emptyNote,
    stamps: activeTab.stamps,
    workspace: {
      items: workspaceItems,
      onSelect: selectTab,
      onClose: closeTab,
      onNew: newTab,
    },
  }

  return {
    current,
    activeTabId: activeTab.id,
    result,
    setResult,
    shortlist,
    toggle,
    picked,
    pick: setPickedId,
    downloads,
    setDownload: (id: string, d: DownloadResult) => setDownloads((prev) => ({ ...prev, [id]: d })),
    chosen: activeTab.chosen,
    recordId: activeTab.recordId,
    uploadSession: activeTab.uploadSession,
    savedReview: activeTab.savedReview,
    newTab,
    selectTab,
    closeTab,
    saveReview: (review: Review) => {
      updateActive((t) => ({ ...t, savedReview: { recordId: t.recordId, review } }))
    },
    /** 3단계에서 2단계 공고의 파일을 모두 빼고 다른 파일을 올릴 때, 현재 탭의 이전 공고명 연결만 끊는다 */
    detachNotice: () => {
      updateActive((t) => ({ ...t, chosen: undefined }))
    },
    /** 3단계에서 분석을 시작했을 때 현재 탭에 기록 번호와 이름을 묶는다 */
    setRecordId: (id: string | undefined, name?: string, fileCount = 0) => {
      updateActive((t) => {
        const nextOpened = id && !t.chosen && name ? { recordId: id, name, addedAt: new Date().toISOString(), files: fileCount } : undefined
        if (id) saveRecordStamps(id, t.stamps)
        return { ...t, recordId: id, opened: nextOpened, savedReview: undefined }
      })
    },
    /** 3단계에서 폴더 일괄 병렬 분석을 시작했을 때: 생성된 기록마다 크롬 탭을 열고 첫 번째 기록으로 전환한다 */
    openBatchRecords: (created: HistoryRecord[]) => {
      if (created.length === 0) return
      const now = stampNow()
      const makeBatchTab = (r: HistoryRecord): NoticeTab => {
        const stamps: Partial<StepStamps> = {
          search: { time: '', skipped: true },
          select: { time: '', skipped: true },
          upload: { time: now, note: `파일 ${r.files.length}개` },
          judge: { time: now },
        }
        saveRecordStamps(r.record_id, stamps)
        return makeTab('judging', {
          recordId: r.record_id,
          opened: { recordId: r.record_id, name: r.name, addedAt: r.added_at, files: r.files.length },
          stamps,
        })
      }
      const newTabs = created.map(makeBatchTab)
      const replaceActive = !activeTab.chosen && !activeTab.recordId
      setTabs((prev) => {
        const base = replaceActive ? prev.filter((t) => t.id !== activeTab.id) : prev
        return [...base, ...newTabs]
      })
      setActiveTabId(newTabs[0].id)
      go('judging')
    },
    /** 다시 분석으로 만든 새 기록으로 현재 탭을 갱신한다 */
    againRecord: (id: string) => {
      updateActive((t) => {
        const kept = { search: t.stamps.search, select: t.stamps.select, upload: t.stamps.upload }
        saveRecordStamps(id, kept)
        return {
          ...t,
          route: 'judging',
          recordId: id,
          opened: t.opened ? { ...t.opened, recordId: id } : undefined,
          stamps: kept,
          savedReview: undefined,
        }
      })
    },
    /** 분석 기록 화면에서 기록을 연다: 이미 열린 탭이면 그 탭으로 전환하고, 현재 탭에 다른 공고가 있으면 새 탭으로 연다 */
    openRecord: (s: RecordSummary, target: 'judging' | 'judge' | 'report') => {
      const id = s.record.record_id
      const existing = tabs.find((t) => t.recordId === id)
      if (existing) {
        setActiveTabId(existing.id)
        updateTab(existing.id, (t) => ({ ...t, route: target }))
        return
      }
      const o: Opened = { recordId: id, name: s.record.name, addedAt: s.record.added_at, files: s.record.files.length }
      const stamps = openedStamps(o)
      const activeIsBusy = Boolean(activeTab.chosen || activeTab.recordId)
      if (activeIsBusy) {
        const created = makeTab(target, { recordId: id, opened: o, stamps })
        setTabs((prev) => [...prev, created])
        setActiveTabId(created.id)
      } else {
        updateActive((t) => ({ ...t, route: target, chosen: undefined, recordId: id, opened: o, stamps, savedReview: undefined }))
      }
    },
    /** 삭제한 기록이 열려 있는 탭에서 지운다 */
    forgetRecords: (ids: string[]) => {
      const removed = new Set(ids)
      setTabs((prev) =>
        prev.map((t) =>
          t.recordId && removed.has(t.recordId)
            ? { ...t, recordId: undefined, opened: undefined, savedReview: undefined, route: t.chosen ? 'upload' : 'start' }
            : t,
        ),
      )
    },
    /** 1단계(공고 탐색)부터 시작 */
    startSearch: () => {
      updateActive((t) => ({
        ...t,
        route: 'search',
        stamps: t.stamps.search?.skipped ? { search: { time: stampNow() } } : t.stamps,
      }))
    },
    /** 1·2단계를 건너뛰고 3단계(파일 바로 업로드)부터 시작 */
    startDirectUpload: () => {
      updateActive((t) => ({
        ...t,
        route: 'upload',
        chosen: undefined,
        recordId: undefined,
        opened: undefined,
        savedReview: undefined,
        uploadSession: t.uploadSession + 1,
        stamps: {
          search: { time: '', skipped: true },
          select: { time: '', skipped: true },
          upload: { time: stampNow() },
        },
      }))
    },
    choose: (n: FoundNotice) => {
      updateActive((t) => ({
        ...t,
        route: 'upload',
        chosen: n,
        recordId: undefined,
        opened: undefined,
        savedReview: undefined,
        uploadSession: t.uploadSession + 1,
        stamps: { search: t.stamps.search, select: t.stamps.select },
      }))
    },
  }
}
