import { useState } from 'react'
import { AppBar } from '../components/AppBar'
import { DecisionBar } from '../components/DecisionBar'
import { EvidencePanel } from '../components/EvidencePanel'
import { type Filter, RequirementLog } from '../components/RequirementLog'
import { TrackBar } from '../components/TrackBar'
import { WaybillHeader } from '../components/WaybillHeader'
import { type Approval, requirements } from '../data/notice'

/** 4단계 적합/부적합 확인. 에이전트가 내린 요건별 판정의 근거와 출처를 보여 주고, 참여 판단 보고서로 넘긴다.
 *  자료끼리 값이 다르면 사람이 값을 승인한다. 판정 자체는 에이전트가 다시 내린다. */
export function EligibilityCheck() {
  const [selectedId, setSelectedId] = useState('R-08')
  const [filter, setFilter] = useState<Filter>('all')
  const [approvals, setApprovals] = useState<Record<string, Approval | undefined>>({})
  const selected = requirements.find((r) => r.id === selectedId) ?? requirements[0]

  return (
    <div className="flex h-screen min-w-[1280px] flex-col">
      {/* 머리: 어두운 앱 바 한 줄 + 중간 톤 공고 머리(제목과 진행 단계를 한 배경으로). 아래 작업 영역과 나뉜다 */}
      <AppBar />
      <header className="bg-head text-ink">
        <WaybillHeader />
        <TrackBar />
      </header>
      <main className="grid min-h-0 flex-1 grid-cols-[minmax(0,1.4fr)_minmax(460px,1fr)] gap-3 px-5 py-3">
        <RequirementLog
          items={requirements}
          selectedId={selected.id}
          filter={filter}
          onFilter={setFilter}
          onSelect={setSelectedId}
        />
        <EvidencePanel
          req={selected}
          approvals={approvals}
          onApprove={(key, a) => setApprovals((prev) => ({ ...prev, [key]: a }))}
        />
      </main>
      <DecisionBar items={requirements} />
    </div>
  )
}
