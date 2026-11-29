import type { Meta, StoryObj } from '@storybook/react-vite'
import { ArrowRight } from 'lucide-react'
import { BarNum, BarSep, StepBar, StepFrame, WorkArea } from './StepFrame'
import { Button } from './ui/Button'

/* 모든 단계가 공유하는 화면 틀. 앱 바 → 공고 머리 → 작업 영역 → 하단 바.
   새 단계 화면은 이 틀 안에 작업 영역(WorkArea)만 채운다. */

const meta = {
  title: '유기체/화면 틀',
  parameters: { layout: 'fullscreen' },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

const Box = ({ label }: { label: string }) => (
  <div className="grid min-h-[240px] place-items-center border border-dashed border-rule bg-sheet text-body text-ink-3">{label}</div>
)

const bar = (
  <StepBar
    summary={
      <p>
        요약 <BarNum>3</BarNum>건
        <BarSep />
        상태 글자
      </p>
    }
    actions={
      <Button variant="primary" trailingIcon={<ArrowRight aria-hidden size={17} />}>
        다음 단계로
      </Button>
    }
  />
)

/** 2단(목록 1.4 : 근거 칸 1). 3·4단계 */
export const 두_칸: Story = {
  render: () => (
    <StepFrame step="upload" footer={bar}>
      <WorkArea layout="split">
        <Box label="왼쪽 목록" />
        <Box label="오른쪽 칸 (최소 460px)" />
      </WorkArea>
    </StepFrame>
  ),
}

/** 가운데 한 칸. 처리 중 화면 */
export const 가운데: Story = {
  render: () => (
    <StepFrame step="judge" note="처리 중" footer={<StepBar summary={<p>사람이 할 일이 없는 화면은 버튼을 두지 않는다</p>} />}>
      <WorkArea layout="center">
        <div className="w-full max-w-[640px]">
          <Box label="가운데 한 칸 (최대 640px)" />
        </div>
      </WorkArea>
    </StepFrame>
  ),
}

/** 위에서부터 쌓이는 문서. 5단계 보고서 */
export const 문서: Story = {
  render: () => (
    <StepFrame step="result" footer={bar}>
      <WorkArea layout="page">
        <div className="w-full max-w-[960px]">
          <Box label="문서 (최대 960px)" />
        </div>
      </WorkArea>
    </StepFrame>
  ),
}
