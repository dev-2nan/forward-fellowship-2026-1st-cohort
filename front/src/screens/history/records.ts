/* 분석 기록 목록(GET /records)을 화면에 맞추는 규칙. 상태 글자는 백엔드 그대로 쓴다(judging/records.py):
   대기 → 실행 중 → 사람 판단 대기 → 검토 완료 (또는 오류). 예전 형식의 보고서는 "읽을 수 없음 (…)" */
import { BackError, BackOffline } from '../../data/back/api'
import type { RecordSummary } from '../../data/back/types'

export const RUNNING = '실행 중'
export const WAITING = '대기'
const FAILED = '오류'
const CANCELLED = '취소됨'
const NEEDS_REVIEW = '사람 판단 대기'
const REVIEWED = '검토 완료'

/** 기록을 누르면 갈 화면 = 그 기록이 와 있는 단계.
 *  실행 중 · 실패 · 취소됨 → 4단계 처리 중(진행 · 실패/취소 안내 및 다시 분석), 사람 판단 대기 → 4단계 판정 근거(최종 판정을 정할 곳),
 *  검토 완료(최종 판정 저장함) → 5단계 판단 보고서. 분석을 시작하지 않은 기록과 읽을 수 없는 기록은 줄의 복구 버튼으로 실행한다 */
export function openTarget(s: RecordSummary): 'judging' | 'judge' | 'report' | undefined {
  if (s.status === RUNNING || s.status === FAILED || s.status === CANCELLED) return 'judging'
  if (s.status === REVIEWED && s.final_verdict) return 'report'
  if (s.automatic_verdict) return 'judge'
  return undefined
}

export const isWaiting = (s: RecordSummary) => s.status === WAITING
export const isOldFormat = (s: RecordSummary) => s.status.startsWith('읽을 수 없음')

/** 열 수 없는 기록의 이유 */
export const closedNote = (s: RecordSummary) => (isWaiting(s) ? '분석 시작 전' : '예전 형식 · 다시 분석 필요')

/** 최근 것부터 */
export const newestFirst = (list: RecordSummary[]) => [...list].sort((a, b) => b.record.added_at.localeCompare(a.record.added_at))

export const countNeedsReview = (list: RecordSummary[]) => list.filter((s) => s.status === NEEDS_REVIEW).length
export const isFailed = (s: RecordSummary) => s.status === FAILED
/** 실행 중인 기록은 다중 삭제에서 제외하고 단건 강제 삭제로만 다룬다 */
export const canDelete = (s: RecordSummary) => s.status !== RUNNING

/** 목록을 읽지 못한 이유 */
export const readError = (e: unknown) =>
  e instanceof BackOffline ? '분석기에 연결하지 못했습니다. 분석기가 켜져 있는지 확인해 주세요.' : e instanceof Error ? e.message : String(e)

/** 기록 삭제 실패 이유 */
export function deleteError(e: unknown): string {
  if (e instanceof BackOffline) return '분석기에 연결하지 못했습니다. 분석기가 켜져 있는지 확인해 주세요.'
  if (e instanceof BackError && e.status === 405) return '분석기에서 아직 기록 삭제 기능을 지원하지 않습니다.'
  return e instanceof Error ? e.message : String(e)
}
