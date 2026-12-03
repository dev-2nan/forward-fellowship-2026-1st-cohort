/* 분석 백엔드의 진행 알림(GET /records/{id}/progress) → 화면의 진행 단계(AgentProgress).
   대응 규칙은 back/handover/README.md 5절 "분석 중" 표를 따른다:
   label = stage_name, detail = 그 단계 마지막 줄의 message, state = 마지막 줄의 state 가 '진행'이면 current,
   그 밖(완료 · 저장된 결과 사용 · LLM 미실행 …)이면 done, 줄이 아직 없는 단계는 waiting. 막대는 current / total(0이면 없음).
   단계 이름은 백엔드가 주는 한글을 그대로 쓰고, 아직 줄이 없는 단계는 번호만 보인다(이름 표를 front 에 두지 않는다). */
import type { ProgressStep } from '../components/AgentProgress'
import { finished } from '../data/back/api'
import { aiText, secondsBetween, took } from './format'
import type { ProgressEvent } from '../data/back/types'

export type ProgressView = {
  steps: ProgressStep[]
  /** 끝났으면 처음 알림부터 마지막 알림까지 걸린 시간('1분 33초') */
  total?: string
  /** 지금 단계의 셀 수 있는 진행. 백엔드가 total 을 주지 않으면 없다 */
  bar?: { done: number; total: number; unit: string }
  done: boolean
  /** 실패했으면 백엔드가 준 이유 */
  failed?: string
  /** 사람이 분석을 취소했는지 */
  cancelled?: boolean
}

/** ISO 시각 → 'HH:mm' */
const clock = (iso: string) => iso.slice(11, 16)

export function progressView(events: ProgressEvent[]): ProgressView {
  const end = finished(events)
  const count = events.reduce((n, e) => Math.max(n, e.stage_count), 0)
  const steps: ProgressStep[] = []
  let bar: ProgressView['bar']
  // 단계가 걸린 시간 = 앞 단계의 마지막 알림부터 이 단계의 마지막 알림까지(백엔드 timing.stages 와 같은 계산)
  let start = events[0]?.time
  for (let number = 1; number <= count; number++) {
    const last = events.filter((e) => e.stage_number === number).at(-1)
    if (!last) {
      steps.push({ label: `${number}단계`, state: 'waiting' })
      continue
    }
    const current = last.state === '진행' && !end.done
    const spent = !current && start ? took(secondsBetween(start, last.time)) : undefined
    steps.push({ label: aiText(last.stage_name), detail: aiText(last.message), time: clock(last.time), took: spent, state: current ? 'current' : 'done' })
    start = last.time
    if (current && last.total) bar = { done: last.current ?? 0, total: last.total, unit: aiText(last.stage_name) }
  }
  const total = end.done && events.length > 0 ? took(secondsBetween(events[0].time, events[events.length - 1].time)) : undefined
  return { steps, bar, total, done: end.done, failed: end.failed ? aiText(end.failed) : undefined, cancelled: end.cancelled }
}
