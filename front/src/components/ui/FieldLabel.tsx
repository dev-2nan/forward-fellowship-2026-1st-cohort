import type { ReactNode } from 'react'

type Props = {
  children: ReactNode
  /** default: 운송장 칸 라벨(ink-2). dim: 근거 칸 소제목처럼 한 단계 낮은 라벨(ink-3) */
  tone?: 'default' | 'dim'
  /** 입력칸 라벨처럼 label 요소가 필요하면 htmlFor 를 준다 */
  htmlFor?: string
  /** 문단 안에 들어갈 때(span). 기본은 값 위에 놓이는 블록(div) */
  inline?: boolean
  className?: string
}

/** 11px 칸 라벨. 값이 있는 칸의 필드 이름으로만 쓴다(장식용 머리말 금지, DESIGN.md "라벨 붙은 칸" 규칙). */
export function FieldLabel({ children, tone = 'default', htmlFor, inline = false, className = '' }: Props) {
  const cls = `text-label font-medium ${tone === 'dim' ? 'text-ink-3' : 'text-ink-2'} ${className}`
  if (htmlFor)
    return (
      <label htmlFor={htmlFor} className={cls}>
        {children}
      </label>
    )
  return inline ? <span className={cls}>{children}</span> : <div className={cls}>{children}</div>
}
