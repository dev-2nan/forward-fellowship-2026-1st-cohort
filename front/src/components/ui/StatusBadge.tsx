import { CircleCheck, CircleHelp, CircleMinus, CircleX, type LucideIcon } from 'lucide-react'
import { VERDICT_LABEL, type Verdict } from '../../data/types'

/** 도장의 색조. 판정 상태색 넷(ok · fail · check · missing), 조건이 붙은 충족(조건부 권장 · 일부 적합 · 충족·미증명) cond, 중립(plain).
 *  plain: 판정 결과도, 자료 없음도 아닌 상태(예: 백엔드 요구 상태의 "제출 준비", "해당 없음"). 회색 실선이라 점선(없음)과 구분된다 */
export type BadgeTone = 'ok' | 'fail' | 'check' | 'cond' | 'missing' | 'plain'

/* 인쇄 서식처럼: 흰 칸 + 상태색 테두리와 글자. 자료 없음만 점선, 부적합만 바탕을 채운다. */
const STYLE: Record<BadgeTone, string> = {
  ok: 'border-ok text-ok',
  fail: 'border-fail text-fail bg-fail-soft',
  check: 'border-check text-check',
  cond: 'border-cond text-cond',
  missing: 'border-missing border-dashed text-missing',
  plain: 'border-missing text-missing',
}

const ICON: Record<Verdict, LucideIcon> = {
  ok: CircleCheck,
  fail: CircleX,
  check: CircleHelp,
  missing: CircleMinus,
}

/* lg: 4단계 맨 위 판정 띠의 자동 판정처럼 화면에서 가장 먼저 읽혀야 하는 도장 한 개. 글자는 headline(17px, 서식의 최대 크기) */
type Props = { size?: 'lg' | 'md' | 'sm' } & (
  | {
      /** front 판정 코드. 색조 · 아이콘 · 글자가 정해져 있다 */
      verdict: Verdict
      tone?: never
      label?: never
      icon?: never
    }
  | {
      verdict?: never
      tone: BadgeTone
      /** 찍을 글자. 백엔드가 주는 한글 값을 그대로 넘긴다 */
      label: string
      /** 같은 색조를 쓰는 상태끼리도 아이콘으로 구분되게 고른다(색만으로 구분하지 않는다) */
      icon: LucideIcon
    }
)

/** 판정 상태. 색, 아이콘, 글자를 항상 함께 쓴다. 부적합만 바탕을 채워 가장 먼저 보이게 한다. */
export function StatusBadge({ size = 'md', ...p }: Props) {
  const tone: BadgeTone = p.verdict ?? p.tone
  const Icon = p.verdict ? ICON[p.verdict] : p.icon
  const label = p.verdict ? VERDICT_LABEL[p.verdict] : p.label
  const sizing = {
    lg: 'h-10 px-3 text-headline gap-2',
    md: 'h-6 px-1.5 text-caption gap-1',
    sm: 'h-[22px] px-1.5 text-caption gap-1',
  }[size]
  return (
    <span
      className={`inline-flex shrink-0 items-center whitespace-nowrap rounded-none border bg-sheet ${size === 'lg' ? 'font-bold' : 'font-semibold'} ${sizing} ${STYLE[tone]}`}
    >
      <Icon aria-hidden size={size === 'lg' ? 20 : 14} strokeWidth={2.25} />
      {label}
    </span>
  )
}
