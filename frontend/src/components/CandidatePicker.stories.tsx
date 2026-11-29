import type { Meta, StoryObj } from '@storybook/react-vite'
import { requirements } from '../data/mock/notice'
import type { ValueConflict } from '../data/types'
import { CandidatePicker } from './CandidatePicker'

/* 값 충돌에서 사람이 값을 고르는 자리. 판정을 확정하는 것이 아니라, 에이전트가 다시 판정할 때 쓸 값을 승인한다. */

const conflictOf = (reqId: string): ValueConflict =>
  requirements.find((r) => r.id === reqId)!.evidence.find((e) => e.conflict)!.conflict!

const meta = {
  title: '분자/CandidatePicker',
  component: CandidatePicker,
  parameters: { backgrounds: { value: 'sheet' } },
  decorators: [(Story) => <div className="w-[540px]">{Story()}</div>],
  args: { conflict: conflictOf('R-08'), approver: '서하늘', now: () => '11-29 10:12' },
} satisfies Meta<typeof CandidatePicker>

export default meta
type Story = StoryObj<typeof meta>

/** 정해진 규칙(실적증명서 우선)이 있어 권장 후보가 맨 위에 있고 미리 골라져 있다. */
export const 권장_후보_있음: Story = {}

/** 최신 커리큘럼 기준이 없어 권장 후보를 두지 않는다. 그 이유를 적고, 아무것도 미리 고르지 않는다. */
export const 권장_후보_없음: Story = {
  args: { conflict: conflictOf('R-06') },
}

export const 승인함: Story = {
  args: {
    conflict: {
      ...conflictOf('R-08'),
      approval: { value: '2022-11-01 ~ 2023-08-31', candidateId: 'b-cert', by: '서하늘', at: '11-29 10:12' },
    },
  },
}

/** 직접 입력한 값은 출처가 없으므로 "출처 없음"과 사유가 함께 남는다. */
export const 직접_입력으로_승인함: Story = {
  args: {
    conflict: {
      ...conflictOf('R-08'),
      approval: { value: '2022-11-01 ~ 2023-08-31', reason: '발주처 담당자에게 전화로 기간 확인', by: '서하늘', at: '11-29 10:20' },
    },
  },
}
