import { CircleMinus, Info, TriangleAlert } from 'lucide-react'
import type { ReactNode } from 'react'

export type CalloutKind = 'empty' | 'error' | 'note'

/* empty: 결과나 자료가 비어 있음. 자료 없음과 같은 점선 회색으로 "없음"을 숨기지 않는다.
   error: 업로드 실패, 연결 끊김 같은 시스템 오류. fail 빨강을 쓰되 도장 모양은 쓰지 않는다.
   note: 판정과 무관한 안내. 잉크와 field 면만 쓴다. */
const STYLE: Record<CalloutKind, { box: string; icon: typeof Info; tone: string }> = {
  empty: { box: 'border-dashed border-missing bg-missing-soft', icon: CircleMinus, tone: 'text-missing' },
  error: { box: 'border-fail bg-fail-soft', icon: TriangleAlert, tone: 'text-fail' },
  note: { box: 'border-rule bg-field', icon: Info, tone: 'text-ink-2' },
}

type Props = {
  kind: CalloutKind
  title: string
  children?: ReactNode
  /** 다음에 할 수 있는 일. 보조 버튼 하나를 둔다 */
  action?: ReactNode
  className?: string
}

/** 빈 상태 · 오류 · 안내 줄. 무엇이 비었거나 잘못됐는지, 다음에 무엇을 하면 되는지를 함께 적는다. */
export function Callout({ kind, title, children, action, className = '' }: Props) {
  const s = STYLE[kind]
  const Icon = s.icon
  return (
    <div
      role={kind === 'error' ? 'alert' : 'status'}
      className={`flex items-start gap-2.5 border px-4 py-3 ${s.box} ${className}`}
    >
      <Icon aria-hidden size={16} strokeWidth={2.25} className={`mt-0.5 shrink-0 ${s.tone}`} />
      <div className="min-w-0 flex-1">
        <p className={`text-body font-semibold ${kind === 'note' ? 'text-ink' : s.tone}`}>{title}</p>
        {children && <div className="mt-0.5 text-body-sm text-ink-2">{children}</div>}
      </div>
      {action && <div className="shrink-0 self-center">{action}</div>}
    </div>
  )
}
