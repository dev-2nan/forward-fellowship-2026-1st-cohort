import { requirements } from '../../data/mock/notice'
import { type Approval, conflictKey, type SourceRef, type ValueItem } from '../../data/types'

export type Approvals = Record<string, Approval | undefined>

/** 값 충돌 항목의 승인 기록과, 승인한 후보의 출처. 승인 전이면 undefined.
 *  4단계 승인 기록(요건 · 근거 기준 키)을 5단계 항목(reqId · field)과 이어 준다. */
export function approvalOf(item: ValueItem, approvals: Approvals): { approval: Approval; source?: SourceRef } | undefined {
  if (!item.conflict) return undefined
  const req = requirements.find((r) => r.id === item.conflict!.reqId)
  const ev = req?.evidence.find((e) => e.conflict?.field === item.conflict!.field)
  if (!req || !ev) return undefined
  const approval = approvals[conflictKey(req, ev)]
  if (!approval) return undefined
  return { approval, source: ev.conflict!.candidates.find((c) => c.id === approval.candidateId)?.source }
}
