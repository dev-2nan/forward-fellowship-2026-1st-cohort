import type { ReactNode } from 'react'

/* 공고 한 건이 지나가는 5단계. 진행 노선(TrackBar)과 화면 틀(StepFrame)이 쓴다.
   1·2단계(search, select)는 수집기(collector/)로 나라장터 공고를 찾고 첨부파일을 받는다. */

export const STEPS = [
  { key: 'search', label: '공고 탐색' },
  { key: 'select', label: '공고 선택' },
  { key: 'upload', label: '파일 업로드' },
  { key: 'judge', label: '적합 판정' },
  { key: 'result', label: '판단 보고서' },
] as const

export type StepKey = (typeof STEPS)[number]['key']
export type StepState = 'done' | 'current' | 'waiting' | 'skipped'
export type Step = { key: StepKey; label: string; time: string; state: StepState; note?: string; badge?: ReactNode }

/** 각 단계에 도달한 시각과 메모. 지금은 mock 에서, API가 붙으면 공고 처리 기록에서 받는다 */
export type StepStamps = Record<StepKey, { time: string; note?: string; skipped?: boolean }>

/** current 단계를 기준으로 진행 노선의 각 단계 상태를 만든다. note를 주면 현재 단계 메모를 바꾼다 */
export function stepsAt(current: StepKey, stamps: StepStamps, note?: string): Step[] {
  const at = STEPS.findIndex((s) => s.key === current)
  return STEPS.map((s, i) => {
    const stamp = stamps[s.key]
    if (i < at) {
      if (stamp.skipped) return { ...s, state: 'skipped', time: '', note: stamp.note ?? '건너뜀' }
      return { ...s, state: 'done', time: stamp.time, note: stamp.note }
    }
    if (i === at) return { ...s, state: 'current', time: stamp.time, note: note ?? stamp.note }
    return { ...s, state: 'waiting', time: '대기' }
  })
}
