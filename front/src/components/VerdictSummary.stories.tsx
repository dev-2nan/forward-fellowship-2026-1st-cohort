import type { Meta, StoryObj } from '@storybook/react-vite'
import { sampleReport } from '../data/mock/judgment'
import { VerdictSummary } from './VerdictSummary'

/* 판정 요약. 값은 분석 백엔드의 실제 보고서를 줄인 예시(mock/judgment.ts, 회사 쪽 값은 예시)다. */
const meta = {
  title: '유기체/VerdictSummary',
  parameters: { layout: 'padded' },
  decorators: [(Story) => <div className="w-[640px] border border-rule bg-sheet px-5 py-3">{Story()}</div>],
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

/** 비권장: 이유 3개(사업 영역 부적합, 자격 요구 미충족 2). 이유마다 공고 원문 위치와 회사 근거 출처. 사업 영역 이유에는 회사 근거가 없다. */
export const 비권장: Story = { render: () => <VerdictSummary report={sampleReport} /> }

/** 출처 칩을 하나씩만(5단계 보고서). */
export const 출처_하나씩: Story = { render: () => <VerdictSummary report={sampleReport} maxSources={1} /> }

/** 조건부 권장: 할 일이 있는 경우. 예시 보고서의 미충족 이유를 할 일 자리에 옮겨 모양만 보인다(값은 예시). */
export const 조건부_권장: Story = {
  render: () => (
    <VerdictSummary report={{ ...sampleReport, verdict: '조건부 권장', verdict_reasons: sampleReport.verdict_reasons.slice(0, 1), conditions: sampleReport.verdict_reasons.slice(1) }} />
  ),
}
