import { useEffect, useRef } from 'react'
import { groups, type Requirement, type Verdict, VERDICT_LABEL } from '../data/notice'
import { SourceChip } from './SourceChip'
import { StatusBadge } from './StatusBadge'

export type Filter = 'all' | Verdict

type Props = {
  items: Requirement[]
  selectedId: string
  filter: Filter
  onFilter: (f: Filter) => void
  onSelect: (id: string) => void
}

const FILTERS: Filter[] = ['all', 'fail', 'missing', 'check', 'ok']
const COLS = 'grid grid-cols-[52px_minmax(0,1.35fr)_minmax(0,0.85fr)_118px_minmax(0,1fr)] items-center gap-x-4'

/** 에이전트가 내린 요구사항별 판정을 기록처럼 쌓아 보여 준다. 판정 칸에 근거가 몇 건인지 찍힌다.
 *  열은 고정하고 값만 바뀐다. */
export function RequirementLog({ items, selectedId, filter, onFilter, onSelect }: Props) {
  const count = (f: Filter) => (f === 'all' ? items.length : items.filter((r) => r.verdict === f).length)
  const visible = filter === 'all' ? items : items.filter((r) => r.verdict === filter)
  const selectedRef = useRef<HTMLDivElement>(null)
  const userChanged = useRef(false)

  // 선택한 줄은 언제나 목록 안에 보이게 한다. 처음 그릴 때도 근거 칸과 짝이 맞도록 그 줄까지 스크롤한다.
  // scrollIntoView는 창까지 스크롤해 머리가 잘리므로(1280×720에서 실측) 목록의 scrollTop만 옮긴다.
  // 처음에는 줄을 가운데로, 사용자가 고르거나 거를 때는 가려진 만큼만 움직인다
  const listRef = useRef<HTMLDivElement>(null)
  const firstPaint = useRef(true)
  useEffect(() => {
    const first = firstPaint.current
    firstPaint.current = false
    if (!first && !userChanged.current) return
    userChanged.current = false
    const list = listRef.current
    const row = selectedRef.current
    if (!list || !row) return
    const top = row.offsetTop // 목록이 relative 라서 목록 기준 값이다
    const bottom = top + row.offsetHeight
    if (first) list.scrollTop = top - (list.clientHeight - row.offsetHeight) / 2
    else if (top < list.scrollTop) list.scrollTop = top
    else if (bottom > list.scrollTop + list.clientHeight) list.scrollTop = bottom - list.clientHeight
  }, [selectedId, filter])
  const select = (id: string) => {
    userChanged.current = true
    onSelect(id)
  }

  return (
    <section aria-label="요구사항 판정 기록" className="flex min-h-0 flex-col border border-rule bg-sheet">
      <div role="tablist" aria-label="판정으로 거르기" className="flex gap-5 border-b border-rule px-4">
        {FILTERS.map((f) => {
          const on = filter === f
          return (
            <button
              key={f}
              role="tab"
              aria-selected={on}
              onClick={() => {
                userChanged.current = true
                onFilter(f)
              }}
              className={`-mb-px flex items-center gap-1.5 border-b-2 py-2.5 text-body font-semibold transition-colors ${
                on ? 'border-ink text-ink' : 'border-transparent text-ink-3 hover:text-ink'
              }`}
            >
              {f === 'all' ? '전체' : VERDICT_LABEL[f]}
              <span className="font-mono text-caption font-medium">{count(f)}</span>
            </button>
          )
        })}
      </div>

      <div className={`${COLS} border-b border-rule bg-field px-4 py-2 text-caption font-medium text-ink-3`}>
        <span>번호</span>
        <span>공고 요건</span>
        <span>회사 현황</span>
        <span>에이전트 판정</span>
        <span>근거 출처</span>
      </div>

      <div ref={listRef} className="relative min-h-0 flex-1 overflow-y-auto">
        {visible.length === 0 && (
          <p className="px-4 py-10 text-center text-body text-ink-3">이 판정에 해당하는 요건이 없습니다.</p>
        )}
        {groups.map((g) => {
          const rows = visible.filter((r) => r.group === g)
          if (rows.length === 0) return null
          return (
            <div key={g}>
              <div className="flex items-baseline gap-2 border-b border-rule bg-ground px-4 py-1.5 text-caption font-semibold text-ink-2">
                {g}
                <span className="font-mono font-medium text-ink-3">{rows.length}</span>
              </div>
              {rows.map((r) => {
                const on = r.id === selectedId
                return (
                  <div
                    key={r.id}
                    ref={on ? selectedRef : undefined}
                    role="button"
                    tabIndex={0}
                    aria-pressed={on}
                    onClick={() => select(r.id)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault()
                        select(r.id)
                      }
                    }}
                    // 선택: 주황 바림 + 1px 안쪽 주황 윤곽. 포커스: 2px 잉크 윤곽(선택과 같은 주황이면 둘을 구분할 수 없다)
                    className={`${COLS} cursor-pointer border-b border-rule px-4 py-2.5 transition-colors focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-ink ${
                      on ? 'bg-track-soft ring-1 ring-inset ring-track' : 'hover:bg-field'
                    }`}
                  >
                    <span className={`font-mono text-body-sm font-semibold ${on ? 'text-track-ink' : 'text-ink-2'}`}>{r.id}</span>
                    <span className="text-body font-medium leading-snug text-ink">{r.title}</span>
                    <span className="text-body-sm leading-snug text-ink-2">{r.companyValue}</span>
                    <span className="flex flex-col items-start gap-1">
                      <StatusBadge verdict={r.verdict} size="sm" />
                      <span className="text-label leading-none whitespace-nowrap text-ink-3">
                        근거 <span className="font-mono">{r.evidence.length}</span>건
                      </span>
                    </span>
                    <span className="block min-w-0 overflow-hidden">
                      <SourceChip source={r.source} />
                    </span>
                  </div>
                )
              })}
            </div>
          )
        })}
      </div>
    </section>
  )
}
