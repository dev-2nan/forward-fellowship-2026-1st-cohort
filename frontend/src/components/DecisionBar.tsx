import { ArrowRight } from 'lucide-react'
import { JUDGED_AT, type Requirement } from '../data/notice'

type Props = { items: Requirement[] }

/** 화면 맨 아래 고정. 에이전트 판정 요약과 다음 단계(참여 판단 보고서). */
export function DecisionBar({ items }: Props) {
  const fail = items.filter((r) => r.verdict === 'fail').length
  const missing = items.filter((r) => r.verdict === 'missing').length
  const check = items.filter((r) => r.verdict === 'check').length
  return (
    <footer className="flex items-center gap-5 border-t border-rule bg-sheet px-5 py-3">
      <p className="text-sm text-ink-2">
        에이전트 판정 <span className="font-mono text-ink-3">{JUDGED_AT}</span>
        <span className="mx-2 text-rule-strong">|</span>
        요건 <span className="font-mono font-semibold text-ink">{items.length}</span>건 중 부적합{' '}
        <span className="font-mono font-semibold text-ink">{fail}</span> · 자료 없음{' '}
        <span className="font-mono font-semibold text-ink">{missing}</span> · 확인 필요{' '}
        <span className="font-mono font-semibold text-ink">{check}</span>
      </p>
      <span className="flex-1" />
      <button
        type="button"
        className="inline-flex h-10 items-center gap-2 rounded-sm bg-ink px-4 text-[15px] font-semibold text-sheet transition-colors hover:bg-ink/85"
      >
        참여 판단 보고서로
        <ArrowRight aria-hidden size={17} />
      </button>
    </footer>
  )
}
