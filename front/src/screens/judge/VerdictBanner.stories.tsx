import type { Meta, StoryObj } from '@storybook/react-vite'
import { RotateCw } from 'lucide-react'
import { Button } from '../../components/ui/Button'
import { sampleReport } from '../../data/mock/judgment'
import { VerdictBanner } from './VerdictBanner'

/* 4단계 맨 위 판정 띠. 예시 보고서(mock/judgment.ts: 실제 분석을 줄이고 회사 쪽 값을 예시로 바꾼 것)로 그린다.
   VerdictBanner 는 판정 화면의 split 격자에서 두 칸에 걸치므로(col-span-2) 스토리도 두 칸 격자에 넣는다. */

const meta = {
  title: '화면 부품/4단계 판정 띠',
  component: VerdictBanner,
  parameters: { layout: 'padded' },
  decorators: [(Story) => <div className="grid w-[1400px] grid-cols-2">{Story()}</div>],
  args: { report: sampleReport },
} satisfies Meta<typeof VerdictBanner>

export default meta
type Story = StoryObj<typeof meta>

/** 최종 판정을 저장하기 전: 최종 판정 칸은 점선 "최종 판정 전". "단계별"을 누르면 단계마다 걸린 시간이 펼쳐진다. */
export const 최종_판정_전: Story = {}

/** 실제 기록일 때 분석 시간 옆에 소형 "다시 분석" 버튼이 같은 줄에 놓인다. */
export const 다시_분석_포함: Story = {
  args: {
    again: (
      <Button size="sm" icon={<RotateCw aria-hidden size={13} />}>
        다시 분석
      </Button>
    ),
  },
}

/** 사람이 자동 판정과 다르게 최종 판정을 저장한 뒤. 검토자 · 시각은 예시. */
export const 최종_판정_저장_후: Story = {
  args: {
    last: { reviewer: '예시', saved_at: '2026-12-01T09:12:00', automatic_verdict: sampleReport.verdict, final_verdict: '조건부 권장', reason: '예시 이유' },
  },
}

/** 걸린 시간 기록이 없는 예전 보고서: "기록 없음". */
export const 시간_기록_없음: Story = {
  args: { report: { ...sampleReport, timing: null } },
}

/** 판정 이유가 없을 때(걸린 요구가 없어 권장). */
export const 이유_없음: Story = {
  args: { report: { ...sampleReport, verdict: '권장', verdict_reasons: [], conditions: [] } },
}
