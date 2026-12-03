import type { ReactNode } from 'react'

const TONE = {
  ok: 'text-ok',
  check: 'text-check',
  missing: 'text-missing',
  diff: 'text-diff',
  plain: 'text-ink-2',
  dim: 'text-ink-3',
} as const

export type StateTone = keyof typeof TONE

/** 판정 도장보다 한 단계 가벼운 상태 글자(12px 600). "증빙 있음", "값 충돌", "발급 필요" 같은 항목 상태에 쓴다.
 *  색은 판정 상태색 체계를 따르고, 글자가 의미를 담으므로 색만으로 구분하지 않는다. */
export function StateText({ tone, children }: { tone: StateTone; children: ReactNode }) {
  return <span className={`shrink-0 text-caption font-semibold whitespace-nowrap ${TONE[tone]}`}>{children}</span>
}
