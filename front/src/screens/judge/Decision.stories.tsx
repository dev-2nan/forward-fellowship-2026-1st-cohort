import type { Meta, StoryObj } from '@storybook/react-vite'
import { useState } from 'react'
import type { QualitativeRating, Verdict } from '../../data/back/types'
import { FinalDecisionDialog } from './FinalDecisionDialog'
import { MyRating } from './MyRating'

/* 4단계에서 사람이 정하는 것: 최종 판정 팝업과 정성 평가 항목별 내 평가. */
const meta = {
  title: '화면 부품/4단계 결정',
  parameters: { layout: 'fullscreen' },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

function DecisionPopup({
  start,
  reason = '',
  errors,
  saving,
}: {
  start?: Verdict
  reason?: string
  errors?: { verdict?: string; reason?: string }
  saving?: boolean
}) {
  const [v, setV] = useState(start)
  const [r, setR] = useState(reason)
  return (
    <FinalDecisionDialog
      open
      onClose={() => {}}
      automatic="비권장"
      value={v}
      reason={r}
      onChange={setV}
      onReason={setR}
      onSave={() => {}}
      errors={errors}
      saving={saving}
    />
  )
}

/** 처음: 최종 판정은 비어 있고 사람이 직접 고른다. */
export const 최종_판정_처음: Story = { render: () => <DecisionPopup /> }

/** 자동 판정과 다르게 골랐는데 이유가 없을 때 저장하면. */
export const 최종_판정_이유_없음: Story = { render: () => <DecisionPopup start="조건부 권장" errors={{ reason: '자동 판정(비권장)과 다르게 골랐습니다. 이유를 적어 주세요.' }} /> }

/** 고르지 않고 저장하면. */
export const 최종_판정_안_고름: Story = { render: () => <DecisionPopup errors={{ verdict: '최종 판정을 고르세요.' }} /> }

/** 저장하는 동안. 이유 문구는 예시. */
export const 최종_판정_저장_중: Story = { render: () => <DecisionPopup start="조건부 권장" reason="그룹웨어 운영은 협력사와 공동으로 보완 가능 (예시)" saving /> }

function Rating({ start }: { start?: QualitativeRating }) {
  const [v, setV] = useState(start)
  return (
    <div className="m-6 w-[640px] border border-rule bg-field px-5 py-3">
      <MyRating value={v} onChange={setV} />
    </div>
  )
}

/** 정성 평가 내 평가: 비어 있는 처음 상태(비워 둬도 저장된다). */
export const 내_평가_처음: Story = { render: () => <Rating /> }

/** 고르고 메모를 적은 상태. 메모는 예시. */
export const 내_평가_입력: Story = { render: () => <Rating start={{ rating: '하', memo: '정보시스템 운영 실적이 없어 낮게 봄 (예시)' }} /> }
