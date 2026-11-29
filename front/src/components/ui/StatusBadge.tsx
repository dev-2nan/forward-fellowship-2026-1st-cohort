import { CircleCheck, CircleHelp, CircleMinus, CircleX } from 'lucide-react'
import { VERDICT_LABEL, type Verdict } from '../../data/types'

/* 인쇄 서식처럼: 흰 칸 + 상태색 테두리와 글자. 자료 없음만 점선. */
const STYLE: Record<Verdict, string> = {
  ok: 'border-ok text-ok',
  fail: 'border-fail text-fail bg-fail-soft',
  check: 'border-check text-check',
  missing: 'border-missing border-dashed text-missing',
}

const ICON: Record<Verdict, typeof CircleCheck> = {
  ok: CircleCheck,
  fail: CircleX,
  check: CircleHelp,
  missing: CircleMinus,
}

type Props = { verdict: Verdict; size?: 'md' | 'sm' }

/** 판정 상태. 색, 아이콘, 글자를 항상 함께 쓴다. 부적합만 바탕을 채워 가장 먼저 보이게 한다. */
export function StatusBadge({ verdict, size = 'md' }: Props) {
  const Icon = ICON[verdict]
  const sizing = size === 'sm' ? 'h-[22px] px-1.5 text-caption gap-1' : 'h-6 px-1.5 text-caption gap-1'
  return (
    <span
      className={`inline-flex shrink-0 items-center whitespace-nowrap rounded-none border bg-sheet font-semibold ${sizing} ${STYLE[verdict]}`}
    >
      <Icon aria-hidden size={14} strokeWidth={2.25} />
      {VERDICT_LABEL[verdict]}
    </span>
  )
}
