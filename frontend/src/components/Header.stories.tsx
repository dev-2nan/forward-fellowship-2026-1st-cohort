import type { Meta, StoryObj } from '@storybook/react-vite'
import { steps } from '../data/notice'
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
        <TrackBar />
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
      {steps.map((_, current) => (
        <div key={current} className="bg-head">
          <TrackBar
            steps={steps.map((s, i) => ({
              ...s,
              state: i < current ? 'done' : i === current ? 'current' : 'waiting',
              time: i <= current ? s.time : '대기',
            }))}
          />
        </div>
      ))}
    </div>
  ),
}
