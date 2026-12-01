import { ChevronDown, ChevronRight } from 'lucide-react'
import { useState } from 'react'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { type TabItem, Tabs } from '../../components/ui/Tabs'
import type { LogGroup, Tab } from './items'

type Props = {
  tabs: TabItem<Tab>[]
  tab: Tab
  onTab: (t: Tab) => void
  groups: LogGroup[]
  selectedKey: string
  onSelect: (key: string) => void
  /** 번호 칸을 둘지. 결론 탭은 요구 번호가 없는 이유가 대부분이라 뺀다 */
  numbered?: boolean
}

/** 번호 칸이 있는 탭(자격 요구 · 평가 항목 · 기타 요구: 백엔드 R · E 번호)과 없는 탭(결론) */
const COLS = 'grid grid-cols-[56px_minmax(0,1fr)_128px] items-center gap-x-4'
const COLS_PLAIN = 'grid grid-cols-[minmax(0,1fr)_128px] items-center gap-x-4'

/** 4단계 판정 기록. 탭(결론 · 자격 요구 · 평가 항목 · 기타 요구) 안을 백엔드 분류로 묶어 쌓는다.
 *  덜 중요한 묶음(제출 준비 · 해당 없음 · 가격 · 기타 · 안내)은 접어 두고, 머리를 누르면 펼친다. 줄 모양은 NoticeLog 와 같은 문법이다. */
export function JudgeLog({ tabs, tab, onTab, groups, selectedKey, onSelect, numbered = true }: Props) {
  const cols = numbered ? COLS : COLS_PLAIN
  const [open, setOpen] = useState<Set<string>>(new Set())
  const toggle = (name: string) =>
    setOpen((prev) => {
      const next = new Set(prev)
      if (next.has(name)) next.delete(name)
      else next.add(name)
      return next
    })

  return (
    <section aria-label="판정 기록" className="flex min-h-0 flex-col border border-rule bg-sheet">
      <Tabs label="판정 기록 나누기" className="px-4" value={tab} onChange={onTab} items={tabs} />
      <div aria-hidden className={`${cols} border-b border-rule bg-field px-4 py-2 text-caption font-medium text-ink-3`}>
        {numbered && <span>번호</span>}
        <span>요구 · 평가 항목</span>
        <span>상태</span>
      </div>
      <div className="relative min-h-0 flex-1 overflow-y-auto">
        {groups.length === 0 && <p className="px-4 py-10 text-center text-body text-ink-3">이 탭에 해당하는 항목이 없습니다.</p>}
        {groups.map((g) => {
          const shown = !g.folded || open.has(g.name)
          return (
            <div key={g.name} role="group" aria-label={g.name}>
              {g.bare ? null : g.folded ? (
                <button
                  type="button"
                  aria-expanded={shown}
                  onClick={() => toggle(g.name)}
                  className="flex w-full cursor-pointer items-baseline gap-2 border-b border-rule bg-ground px-4 py-1.5 text-left text-caption font-semibold text-ink-2 hover:bg-field focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-ink"
                >
                  {shown ? <ChevronDown aria-hidden size={12} className="self-center" /> : <ChevronRight aria-hidden size={12} className="self-center" />}
                  {g.name}
                  <span className="font-mono font-medium text-ink-3">{g.rows.length}</span>
                  <span className="ml-auto font-medium text-ink-3">{shown ? '접기' : '펼치기'}</span>
                </button>
              ) : (
                <div className="flex items-baseline gap-2 border-b border-rule bg-ground px-4 py-1.5 text-caption font-semibold text-ink-2">
                  {g.name}
                  <span className="font-mono font-medium text-ink-3">{g.rows.length}</span>
                </div>
              )}
              {shown &&
                g.rows.map((r) => {
                  const on = r.key === selectedKey
                  return (
                    <button
                      key={r.key}
                      type="button"
                      aria-pressed={on}
                      onClick={() => onSelect(r.key)}
                      // 선택: 주황 바림 + 1px 안쪽 주황 윤곽. 포커스: 2px 잉크 윤곽(NoticeLog 와 같다)
                      className={`${cols} w-full cursor-pointer border-b border-rule px-4 py-2.5 text-left transition-colors focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-ink ${
                        on ? 'bg-track-soft ring-1 ring-inset ring-track' : 'hover:bg-field'
                      }`}
                    >
                      {numbered && <span className={`font-mono text-body-sm font-semibold ${on ? 'text-track-ink' : 'text-ink-2'}`}>{r.number}</span>}
                      <span className="min-w-0">
                        <span className="line-clamp-2 text-body leading-snug font-medium text-ink">{r.text}</span>
                        {r.sub && <span className="mt-0.5 block text-caption text-ink-3">{r.sub}</span>}
                      </span>
                      <span className="flex justify-start">
                        {r.mark && r.markLabel ? (
                          <StatusBadge tone={r.mark.tone} icon={r.mark.icon} label={r.markLabel} size="sm" />
                        ) : (
                          <span className="font-mono text-caption font-semibold whitespace-nowrap text-ink-2">{r.side}</span>
                        )}
                      </span>
                    </button>
                  )
                })}
            </div>
          )
        })}
      </div>
    </section>
  )
}
