import type { Meta, StoryObj } from '@storybook/react-vite'
import { CircleHelp } from 'lucide-react'
import { STEPS, stepsAt } from '../app/steps'
import { stepStamps } from '../data/mock/notice'
import { StatusBadge } from './ui/StatusBadge'
import { AppBar } from './AppBar'
import { TrackBar } from './TrackBar'
import { WaybillHeader } from './WaybillHeader'

/* 머리: 어두운 앱 바 한 줄 + 공고 머리(운송장 칸과 진행 노선이 head 면 하나를 공유). */

const meta = {
  title: '유기체/머리',
  parameters: { layout: 'fullscreen' },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

export const 전체: Story = {
  render: () => (
    <>
      <AppBar />
      <header className="bg-head text-ink">
        <WaybillHeader />
        <TrackBar steps={stepsAt('judge', stepStamps)} />
      </header>
    </>
  ),
}

export const 앱_바: Story = {
  render: () => <AppBar />,
}

export const 운송장_칸: Story = {
  render: () => (
    <div className="bg-head">
      <WaybillHeader />
    </div>
  ),
}

/** 현재 단계는 주황 노선이 멈추는 곳과 단계 이름 색으로만 보여 준다. */
export const 진행_노선_단계별: Story = {
  render: () => (
    <div className="flex flex-col gap-4">
      {STEPS.map((s) => (
        <div key={s.key} className="bg-head">
          <TrackBar steps={stepsAt(s.key, stepStamps)} />
        </div>
      ))}
    </div>
  ),
}

/** 판정이 난 단계(4 적합 판정)는 이름 옆에 작은 판정 도장을 붙인다(StepFrame badges). 노선의 주황과 판정 상태색은 섞지 않는다. */
export const 진행_노선_판정_도장: Story = {
  render: () => (
    <div className="bg-head">
      <TrackBar
        steps={stepsAt('result', { ...stepStamps, judge: { time: '10-28 14:05', note: '최종 판정 · 자동은 조건부 권장' } }).map((s) =>
          s.key === 'judge' ? { ...s, badge: <StatusBadge size="sm" tone="check" icon={CircleHelp} label="조건부 권장" /> } : s,
        )}
      />
    </div>
  ),
}
