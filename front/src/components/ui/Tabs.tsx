import { type KeyboardEvent, useRef } from 'react'

/** part 를 주면 건수를 "part / count"(꼭 볼 것 / 전체)로 찍는다. 둘 다 같은 고정폭 글꼴 */
export type TabItem<K extends string> = { key: K; label: string; count?: number; part?: number }

type Props<K extends string> = {
  items: TabItem<K>[]
  value: K
  onChange: (key: K) => void
  /** 탭 목록의 이름(스크린리더용) */
  label: string
  /** 탭과 짝이 되는 패널 id 앞부분. 주면 aria-controls 를 단다 */
  panelIdPrefix?: string
  className?: string
}

/** 밑줄 탭. 활성은 ink 글자 + 2px ink 밑줄, 건수는 고정폭.
 *  키보드: 좌우 방향키로 이동하며 바로 고르고, Home·End로 처음·끝. 고른 탭만 Tab 순서에 들어간다(WAI-ARIA 탭 패턴). */
export function Tabs<K extends string>({ items, value, onChange, label, panelIdPrefix, className = '' }: Props<K>) {
  const refs = useRef<(HTMLButtonElement | null)[]>([])

  const move = (e: KeyboardEvent, i: number) => {
    const last = items.length - 1
    const next = e.key === 'ArrowRight' ? (i === last ? 0 : i + 1) : e.key === 'ArrowLeft' ? (i === 0 ? last : i - 1) : e.key === 'Home' ? 0 : e.key === 'End' ? last : -1
    if (next < 0) return
    e.preventDefault()
    onChange(items[next].key)
    refs.current[next]?.focus()
  }

  return (
    <div role="tablist" aria-label={label} className={`flex gap-5 border-b border-rule ${className}`}>
      {items.map((t, i) => {
        const on = t.key === value
        return (
          <button
            key={t.key}
            ref={(el) => {
              refs.current[i] = el
            }}
            type="button"
            role="tab"
            id={panelIdPrefix ? `${panelIdPrefix}-tab-${t.key}` : undefined}
            aria-selected={on}
            aria-controls={panelIdPrefix ? `${panelIdPrefix}-${t.key}` : undefined}
            tabIndex={on ? 0 : -1}
            onClick={() => onChange(t.key)}
            onKeyDown={(e) => move(e, i)}
            className={`-mb-px flex items-center gap-1.5 border-b-2 py-2.5 text-body font-semibold transition-colors ${
              on ? 'border-ink text-ink' : 'border-transparent text-ink-3 hover:text-ink'
            }`}
          >
            {t.label}
            {t.count !== undefined && (
              <span className="font-mono text-caption font-medium">
                {t.part !== undefined && `${t.part} / `}
                {t.count}
              </span>
            )}
          </button>
        )
      })}
    </div>
  )
}
