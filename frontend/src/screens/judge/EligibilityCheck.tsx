import { useState } from 'react'
import { StepFrame, WorkArea } from '../../components/StepFrame'
import { requirements } from '../../data/mock/notice'
import type { Approval } from '../../data/types'
import { DecisionBar } from './DecisionBar'
import { EvidencePanel } from './EvidencePanel'
import { type Filter, RequirementLog } from './RequirementLog'

type Approvals = Record<string, Approval | undefined>

type Props = {
  /** 값 승인 기록. 앱에서는 보고서와 공유하려고 밖에서 넘기고, 스토리에서는 비워 두면 화면 안에서 들고 있는다 */
  approvals?: Approvals
  onApprove?: (key: string, approval: Approval | undefined) => void
  onNext?: () => void
}

/** 4단계 적합/부적합 확인. 에이전트가 내린 요건별 판정의 근거와 출처를 보여 주고, 참여 판단 보고서로 넘긴다.
 *  자료끼리 값이 다르면 사람이 값을 승인한다. 판정 자체는 에이전트가 다시 내린다. */
export function EligibilityCheck({ approvals: outer, onApprove: outerApprove, onNext }: Props) {
  const [selectedId, setSelectedId] = useState('R-08')
  const [filter, setFilter] = useState<Filter>('all')
  const [local, setLocal] = useState<Approvals>({})
  const approvals = outer ?? local
  const onApprove = outerApprove ?? ((key: string, a: Approval | undefined) => setLocal((prev) => ({ ...prev, [key]: a })))
  const selected = requirements.find((r) => r.id === selectedId) ?? requirements[0]

  return (
    <StepFrame step="judge" footer={<DecisionBar items={requirements} onNext={onNext} />}>
      {/* 목록과 근거 칸이 각자 스크롤하므로 작업 영역 자체는 스크롤하지 않는다 */}
      <WorkArea layout="split" scroll={false}>
        <RequirementLog items={requirements} selectedId={selected.id} filter={filter} onFilter={setFilter} onSelect={setSelectedId} />
        <EvidencePanel req={selected} approvals={approvals} onApprove={onApprove} />
      </WorkArea>
    </StepFrame>
  )
}
