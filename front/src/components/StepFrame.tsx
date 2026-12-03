import type { ReactNode } from 'react'
import { useCurrent } from '../app/current'
import { type StepKey, type StepStamps, stepsAt } from '../app/steps'
import { stepStamps } from '../data/mock/notice'
import { AppBar } from './AppBar'
import { NoticeTabBar } from './NoticeTabBar'
import { TrackBar } from './TrackBar'

const EMPTY_STAMPS: StepStamps = { search: { time: '' }, select: { time: '' }, upload: { time: '' }, judge: { time: '' }, result: { time: '' } }

type Props = {
  /** 진행 노선에서 현재 단계 */
  step: StepKey
  /** 현재 단계 메모를 바꿀 때("처리 중" 등) */
  note?: string
  /** 지나온 단계의 메모를 바꿀 때(5단계에서 4단계 아래 "최종 판정" 등) */
  notes?: Partial<Record<StepKey, string>>
  /** 단계 이름 옆에 붙는 판정 도장(4단계의 자동 · 최종 판정). StatusBadge size="sm" 를 넘긴다 */
  badges?: Partial<Record<StepKey, ReactNode>>
  children: ReactNode
  /** 화면 맨 아래 고정 바(StepBar) */
  footer: ReactNode
}

/** 모든 단계가 공유하는 화면 틀: 앱 바 → 공고 머리(운송장 칸 + 진행 노선) → 작업 영역 → 하단 바.
 *  작업 영역(children)만 단계마다 바뀐다. 인쇄할 때는 작업 영역만 남는다. */
export function StepFrame({ step, note, notes = {}, badges = {}, children, footer }: Props) {
  // 스토리(CurrentContext notice === undefined)만 예시 시각을 쓰고, 실제 앱에서는 기록되지 않은 단계 시각을 빈 값으로 둔다
  const current = useCurrent()
  const base = current.notice === undefined ? stepStamps : EMPTY_STAMPS
  const stamps: StepStamps = { ...base, ...current.stamps }
  for (const [key, text] of Object.entries(notes) as Array<[StepKey, string]>) stamps[key] = { ...stamps[key], note: text }
  return (
    <div className="flex h-screen min-w-[1280px] flex-col print:block print:h-auto print:min-w-0">
      <div className="print:hidden">
        <AppBar />
        <header className="bg-head text-ink">
          <NoticeTabBar />
          <TrackBar steps={stepsAt(step, stamps, note).map((s) => ({ ...s, badge: badges[s.key] }))} />
        </header>
      </div>
      {children}
      <div className="print:hidden">{footer}</div>
    </div>
  )
}

type AreaProps = {
  /** split: 왼쪽 목록 1.4 : 오른쪽 칸 1(최소 460px). halves: 같은 무게의 두 칸 1 : 1(3단계 파일 / 폴더). center: 위아래·좌우 가운데 한 칸. page: 위에서부터 쌓이는 가운데 문서 */
  layout: 'split' | 'halves' | 'center' | 'page'
  /** 칸마다 따로 스크롤하면(목록·근거 칸) false. 기본은 작업 영역 전체가 스크롤한다 */
  scroll?: boolean
  children: ReactNode
  className?: string
}

/** 작업 영역. 바깥 여백 12px 20px, 칸 사이 12px(DESIGN.md Layout). 스크롤은 이 안에서만 일어난다. */
export function WorkArea({ layout, scroll = true, children, className = '' }: AreaProps) {
  const base = `min-h-0 flex-1 px-5 py-3 ${scroll ? 'relative overflow-y-auto' : ''}`
  const grid = {
    split: 'grid grid-cols-[minmax(0,1.4fr)_minmax(460px,1fr)] gap-3',
    halves: 'grid grid-cols-2 gap-3',
    center: 'flex items-center justify-center',
    page: 'flex items-start justify-center',
  }[layout]
  return <main className={`${base} ${grid} ${className}`}>{children}</main>
}

type BarProps = {
  /** 왼쪽 요약. 숫자는 font-mono로, 묶음 사이는 BarSep */
  summary: ReactNode
  /** 오른쪽 동작. 주요 버튼은 하나만. 처리 중처럼 사람이 할 일이 없으면 비운다 */
  actions?: ReactNode
}

/** 화면 맨 아래 고정 바. 왼쪽에 지금 상태 요약, 오른쪽에 다음 단계로 가는 유일한 주요 버튼. */
export function StepBar({ summary, actions }: BarProps) {
  return (
    <footer className="flex min-h-[48px] items-center gap-5 border-t border-rule bg-sheet px-5 py-1.5">
      <div className="min-w-0 text-body text-ink-2">{summary}</div>
      <span className="flex-1" />
      {actions && <div className="flex shrink-0 items-center gap-3">{actions}</div>}
    </footer>
  )
}

/** 하단 바 요약 안에서 묶음을 나누는 세로 구분선 */
export function BarSep() {
  return (
    <span aria-hidden className="mx-2 text-rule-strong">
      |
    </span>
  )
}

/** 하단 바 요약 안의 강조 숫자 */
export function BarNum({ children }: { children: ReactNode }) {
  return <span className="font-mono font-semibold text-ink">{children}</span>
}
