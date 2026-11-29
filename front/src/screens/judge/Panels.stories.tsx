import type { Meta, StoryObj } from '@storybook/react-vite'
import { useState } from 'react'
import { requirements } from '../../data/mock/notice'
import type { Approval } from '../../data/types'
import { DecisionBar } from './DecisionBar'
import { EvidencePanel } from './EvidencePanel'
import { type Filter, RequirementLog } from './RequirementLog'

const meta = {
  title: '화면/4단계 · 부품',
  parameters: { layout: 'padded' },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

function LogDemo({ initial = 'R-08', initialFilter = 'all' as Filter }) {
  const [selectedId, setSelectedId] = useState(initial)
  const [filter, setFilter] = useState<Filter>(initialFilter)
  return (
    <div className="flex h-[640px] w-[820px] flex-col">
      <RequirementLog items={requirements} selectedId={selectedId} filter={filter} onFilter={setFilter} onSelect={setSelectedId} />
    </div>
  )
}

/** 에이전트 판정 기록. 줄을 누르면 선택되고, 위 탭으로 판정별로 거른다. */
export const 판정_기록: Story = {
  render: () => <LogDemo />,
}

export const 판정_기록_부적합만: Story = {
  render: () => <LogDemo initial="R-06" initialFilter="fail" />,
}

/** 걸러진 결과가 없을 때. */
export const 판정_기록_빈_결과: Story = {
  render: () => {
    const items = requirements.filter((r) => r.verdict !== 'fail')
    return (
      <div className="flex h-[320px] w-[820px] flex-col">
        <RequirementLog items={items} selectedId="" filter="fail" onFilter={() => {}} onSelect={() => {}} />
      </div>
    )
  },
}

function PanelDemo() {
  const [id, setId] = useState('R-08')
  const [approvals, setApprovals] = useState<Record<string, Approval | undefined>>({})
  const req = requirements.find((r) => r.id === id)!
  return (
    <div className="flex flex-col gap-3">
      <label className="flex items-center gap-2 text-body text-ink-2">
        요건
        <select className="h-8 rounded-xs border border-control bg-sheet px-2 font-mono" value={id} onChange={(e) => setId(e.target.value)}>
          {requirements.map((r) => (
            <option key={r.id} value={r.id}>
              {r.id} · {r.title}
            </option>
          ))}
        </select>
      </label>
      <div className="flex h-[720px] w-[580px] flex-col">
        <EvidencePanel req={req} approvals={approvals} onApprove={(k, a) => setApprovals((p) => ({ ...p, [k]: a }))} />
      </div>
    </div>
  )
}

/** 근거 패널. 왼쪽은 공고 요구·판정 이유·처리 이력, 오른쪽은 회사 근거와 출처.
 *  값 충돌(R-06, R-08)이 있으면 두 칸 아래에서 값을 고르고 승인한다. */
export const 근거_패널: Story = {
  render: () => <PanelDemo />,
}

export const 결정_바: Story = {
  parameters: { layout: 'fullscreen' },
  render: () => <DecisionBar items={requirements} />,
}
