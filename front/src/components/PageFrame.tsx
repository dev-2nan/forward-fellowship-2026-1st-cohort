import type { ReactNode } from 'react'
import { AppBar } from './AppBar'
import { FieldLabel } from './ui/FieldLabel'

type Props = {
  title: string
  description?: string
  /** head 면 오른쪽의 라벨 붙은 값 칸(예: "준비 2 / 4", "기록 12") */
  figure?: { label: string; value: ReactNode }
  /** 작업 영역(WorkArea) */
  children: ReactNode
  /** 화면 맨 아래 고정 바(StepBar) */
  footer: ReactNode
}

/** 공고 한 건의 단계가 아닌 화면(처음 실행 · 설정, 분석 기록)의 틀: 앱 바 → head 면(제목 · 설명 · 값 칸) → 작업 영역 → 하단 바.
 *  StepFrame 과 같은 네 층이지만 운송장 칸 · 5단계 진행 노선 대신 제목을 둔다. */
export function PageFrame({ title, description, figure, children, footer }: Props) {
  return (
    <div className="flex h-screen min-w-[1280px] flex-col">
      <AppBar />
      <header className="flex items-end justify-between gap-5 border-b border-ink/20 bg-head px-5 py-2">
        <div className="min-w-0">
          <h1 className="text-headline font-bold text-ink">{title}</h1>
          {description && <p className="mt-0.5 text-body-sm text-ink-2">{description}</p>}
        </div>
        {figure && (
          <div className="shrink-0 border-l border-ink/20 pl-5 text-right">
            <FieldLabel>{figure.label}</FieldLabel>
            <p className="text-title font-semibold text-ink">{figure.value}</p>
          </div>
        )}
      </header>
      {children}
      {footer}
    </div>
  )
}
