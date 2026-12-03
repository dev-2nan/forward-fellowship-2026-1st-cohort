import { ArrowRight } from 'lucide-react'
import { useEffect, useState } from 'react'
import { NoticeLog } from '../../components/NoticeLog'
import { BarNum, BarSep, StepBar, StepFrame, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { Tabs } from '../../components/ui/Tabs'
import { CollectorOffline, fetchState, searchNotices } from '../../data/api'
import { defaultQuery, sampleCapturedAt, sampleNotices } from '../../data/mock/search'
import type { FoundNotice, SearchQuery, SearchResult } from '../../data/types'
import { SearchForm } from './SearchForm'

type Props = {
  result?: SearchResult
  onResult?: (r: SearchResult) => void
  shortlist?: FoundNotice[]
  onToggle?: (n: FoundNotice) => void
  onNext?: () => void
}

type View = 'all' | 'picked'

/** 1단계 공고 탐색. 오른쪽 조건으로 수집기(collector/)가 나라장터를 검색하고, 왼쪽 목록에서 살펴볼 공고를 체크한다.
 *  수집기가 꺼져 있으면 숨기지 않고 알리며, 저장해 둔 예시 결과로 흐름을 볼 수 있게 한다. */
export function SearchScreen({ result, onResult, shortlist = [], onToggle, onNext }: Props) {
  const [initial, setInitial] = useState<SearchQuery | undefined>(result?.query)
  const [hasKey, setHasKey] = useState<boolean>()
  const [keyDaysLeft, setKeyDaysLeft] = useState<number>()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string>()
  const [offline, setOffline] = useState(false)
  const [view, setView] = useState<View>('all')

  useEffect(() => {
    let alive = true
    fetchState()
      .then((s) => {
        if (!alive) return
        setHasKey(s.hasG2bKey)
        setKeyDaysLeft(s.keyDaysLeft)
        setInitial((prev) => prev ?? { ...defaultQuery, ...Object.fromEntries(Object.entries(s.defaults ?? {}).filter(([, v]) => v !== undefined)) })
      })
      .catch(() => {
        if (!alive) return
        setOffline(true)
        setInitial((prev) => prev ?? defaultQuery)
      })
    return () => {
      alive = false
    }
  }, [])

  const run = async (q: SearchQuery) => {
    setBusy(true)
    setError(undefined)
    try {
      onResult?.(await searchNotices(q))
      setOffline(false)
      setView('all')
    } catch (e) {
      if (e instanceof CollectorOffline) setOffline(true)
      else setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  // 예시 공고는 한 건마다 sample 을 붙인다. 실제 공고와 한 목록(살펴볼 공고)에 섞여도 각자 맞게 처리된다
  const showSample = () =>
    onResult?.({ query: initial ?? defaultQuery, notices: sampleNotices.map((n) => ({ ...n, sample: true })), excluded: 0, warnings: [], sample: true })

  const notices = result?.notices ?? []
  const picked = shortlist.map((n) => n.noticeId)
  const items = view === 'all' ? notices : shortlist

  return (
    <StepFrame
      step="search"
      note={result ? `공고 ${notices.length}건` : undefined}
      footer={
        <StepBar
          summary={
            <p>
              찾은 공고 <BarNum>{notices.length}</BarNum>건
              {result && result.excluded > 0 && (
                <>
                  <BarSep />
                  제외 키워드로 뺀 공고 <BarNum>{result.excluded}</BarNum>건
                </>
              )}
              <BarSep />
              살펴볼 공고 <BarNum>{shortlist.length}</BarNum>건
            </p>
          }
          actions={
            <Button variant="primary" disabled={shortlist.length === 0} onClick={onNext} trailingIcon={<ArrowRight aria-hidden size={17} />}>
              고른 공고 살펴보기
            </Button>
          }
        />
      }
    >
      <WorkArea layout="split" scroll={false}>
        <div className="flex min-h-0 min-w-0 flex-col gap-3">
          {offline && (
            <Callout
              kind="error"
              title="공고 수집 프로그램에 연결하지 못했습니다"
              action={!result?.sample && <Button onClick={showSample}>예시 결과 보기</Button>}
            >
              공고 수집 프로그램을 먼저 켠 뒤 다시 검색해 주세요. (실행 파일: collector 폴더 › run_windows.bat, 맥은 run_mac.command) 예시 결과는 {sampleCapturedAt}에 미리 수집해 둔 공고입니다.
            </Callout>
          )}
          {error && (
            <Callout kind="error" title="검색하지 못했습니다">
              {error}
            </Callout>
          )}
          {result?.sample && (
            <Callout kind="note" title="예시 결과입니다">
              수집기에 연결되지 않아, {sampleCapturedAt}에 나라장터에서 찾아 둔 실제 공고 {sampleNotices.length}건을 보여 줍니다. 지금 검색한 결과가 아닙니다.
            </Callout>
          )}
          {result?.query.source === 'demo' && !result.sample && (
            <Callout kind="note" title="데모 · 가상 공고입니다">
              수집기의 시연용 가상 데이터입니다. 실제 나라장터 공고가 아니며, 받는 첨부파일도 내용이 비어 있는 시연용 파일입니다.
            </Callout>
          )}
          {result?.warnings.map((w) => (
            <Callout key={w} kind="note" title="검색 중 알림">
              {w}
            </Callout>
          ))}
          <NoticeLog
            label="찾은 공고"
            items={items}
            mode="check"
            selected={picked}
            onPress={(n) => onToggle?.(n)}
            toolbar={
              <Tabs
                label="목록 보기"
                className="px-4"
                value={view}
                onChange={setView}
                items={[
                  { key: 'all', label: '찾은 공고', count: notices.length },
                  { key: 'picked', label: '살펴볼 공고', count: shortlist.length },
                ]}
              />
            }
            empty={
              view === 'picked'
                ? '아직 체크한 공고가 없습니다. 찾은 공고에서 살펴볼 공고를 누르세요.'
                : result
                  ? '조건에 맞는 진행 중 공고가 없습니다. 키워드를 넓히거나 조회 기간을 늘려 보세요.'
                  : '오른쪽 조건으로 검색하면 여기에 공고가 쌓입니다.'
            }
          />
        </div>
        <div className="relative min-h-0 overflow-y-auto">
          {initial ? <SearchForm initial={initial} busy={busy} hasKey={hasKey} keyDaysLeft={keyDaysLeft} onSearch={run} /> : <p className="px-5 py-3 text-body text-ink-3">수집기의 기본 조건을 불러오는 중</p>}
        </div>
      </WorkArea>
    </StepFrame>
  )
}
