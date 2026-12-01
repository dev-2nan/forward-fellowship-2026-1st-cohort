import { Check } from 'lucide-react'
import type { ReactNode } from 'react'
import { dDay, dateTime, daysLeft } from '../app/format'
import type { FoundNotice } from '../data/types'
import { StateText } from './ui/StateText'

type Props = {
  items: FoundNotice[]
  /** check: 여러 건을 체크(1단계) · pick: 한 건을 고름(2단계) */
  mode: 'check' | 'pick'
  /** 체크했거나 고른 공고번호 */
  selected: string[]
  onPress: (n: FoundNotice) => void
  /** 목록 위 탭 같은 도구 줄 */
  toolbar?: ReactNode
  /** 줄 오른쪽 끝에 덧붙일 상태(예: "받음") */
  status?: (n: FoundNotice) => ReactNode
  /** 목록이 비었을 때 문구 */
  empty?: ReactNode
  /** 남은 날을 셀 기준 시각(스토리에서 고정할 때) */
  now?: Date
  label: string
}

const COLS = 'grid grid-cols-[20px_176px_minmax(0,1fr)_112px] items-center gap-x-4'

/** 공고 목록. 처리 기록(RequirementLog)과 같은 줄 문법: R번호 자리에 공고번호(고정폭), 판정 도장 자리에 마감까지 남은 날(고정폭).
 *  줄 전체가 버튼이다. 체크 · 고름은 주황(선택)으로, 마감 임박은 글자로 드러낸다. */
export function NoticeLog({ items, mode, selected, onPress, toolbar, status, empty, now, label }: Props) {
  return (
    <section aria-label={label} className="flex min-h-0 flex-1 flex-col border border-rule bg-sheet">
      {toolbar}
      <div aria-hidden className={`${COLS} border-b border-rule bg-field px-4 py-2 text-caption font-medium text-ink-3`}>
        <span />
        <span>공고번호</span>
        <span>공고명 · 공고기관</span>
        <span>입찰 마감</span>
      </div>
      <div className="relative min-h-0 flex-1 overflow-y-auto">
        {items.length === 0 && <div className="px-4 py-10 text-center text-body text-ink-3">{empty ?? '공고가 없습니다.'}</div>}
        {items.map((n) => {
          const on = selected.includes(n.noticeId)
          const left = daysLeft(n.closeAt, now)
          return (
            <button
              key={n.noticeId}
              type="button"
              aria-pressed={on}
              onClick={() => onPress(n)}
              className={`${COLS} w-full cursor-pointer border-b border-rule px-4 py-2.5 text-left transition-colors focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-ink ${
                on ? 'bg-track-soft ring-1 ring-inset ring-track' : 'hover:bg-field'
              }`}
            >
              <Mark mode={mode} on={on} />
              <span className={`truncate font-mono text-body-sm font-semibold ${on ? 'text-track-ink' : 'text-ink-2'}`}>{n.noticeId}</span>
              <span className="flex min-w-0 flex-col gap-0.5">
                <span className="text-body font-medium leading-snug text-ink">{n.title}</span>
                <span className="flex min-w-0 flex-wrap items-center gap-x-2 text-caption text-ink-3">
                  <span className="truncate">{n.org}</span>
                  <span aria-hidden>·</span>
                  <span>{n.kind}</span>
                  {n.matched.length > 0 && (
                    <>
                      <span aria-hidden>·</span>
                      <span>키워드 {n.matched.join(', ')}</span>
                    </>
                  )}
                  {status?.(n)}
                </span>
              </span>
              <span className="flex flex-col items-start gap-0.5">
                <span className="font-mono text-body font-semibold text-ink">{dDay(left)}</span>
                <span className="flex items-center gap-1.5">
                  <span className="font-mono text-label text-ink-3">{dateTime(n.closeAt)}</span>
                </span>
                {left !== undefined && left >= 0 && left <= 3 && <StateText tone="check">마감 임박</StateText>}
              </span>
            </button>
          )
        })}
      </div>
    </section>
  )
}

/** 체크 칸(여러 건) 또는 선택 원(한 건). 고르면 주황으로 채운다 */
function Mark({ mode, on }: { mode: 'check' | 'pick'; on: boolean }) {
  if (mode === 'pick')
    return (
      <span aria-hidden className={`grid size-4 place-items-center rounded-full border-2 ${on ? 'border-track' : 'border-control'}`}>
        {on && <span className="size-2 rounded-full bg-track" />}
      </span>
    )
  return (
    <span aria-hidden className={`grid size-4 place-items-center rounded-xs border ${on ? 'border-track bg-track text-sheet' : 'border-control bg-sheet'}`}>
      {on && <Check size={12} strokeWidth={3} />}
    </span>
  )
}
