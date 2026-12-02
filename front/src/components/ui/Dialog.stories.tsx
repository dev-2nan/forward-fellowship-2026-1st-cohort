import type { Meta, StoryObj } from '@storybook/react-vite'
import { useState } from 'react'
import { StepBar, WorkArea } from '../StepFrame'
import { Button } from './Button'
import { Dialog } from './Dialog'

const meta = {
  title: '원자/Dialog',
  parameters: { layout: 'fullscreen' },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

function WideDemo() {
  const [open, setOpen] = useState(true)
  return (
    <div className="p-6">
      <Button onClick={() => setOpen(true)}>팝업 다시 열기</Button>
      <Dialog
        open={open}
        onClose={() => setOpen(false)}
        title="설정"
        description="하던 화면을 벗어나지 않고 설정을 바꿀 수 있습니다."
        figure={{ label: '준비', value: '4 / 4' }}
        footer={
          <StepBar
            summary={<p>저장하지 않은 변경이 없습니다</p>}
            actions={
              <Button variant="primary" onClick={() => setOpen(false)}>
                닫기
              </Button>
            }
          />
        }
      >
        <WorkArea layout="page">
          <div className="w-full border border-rule bg-sheet p-5 text-body text-ink-2">팝업 본문 영역</div>
        </WorkArea>
      </Dialog>
    </div>
  )
}

function CompactDemo() {
  const [open, setOpen] = useState(true)
  return (
    <div className="p-6">
      <Button onClick={() => setOpen(true)}>소형 팝업 열기</Button>
      <Dialog
        open={open}
        onClose={() => setOpen(false)}
        size="compact"
        title="확인"
        description="짧은 안내나 확인에 쓰는 640px 창입니다."
        footer={
          <StepBar
            summary={<p>Esc 키나 우상단 ×로 닫을 수 있습니다</p>}
            actions={<Button onClick={() => setOpen(false)}>확인</Button>}
          />
        }
      >
        <div className="p-5 text-body text-ink-2">본문 내용</div>
      </Dialog>
    </div>
  )
}

/** 대형 서식 팝업(설정 창). 그림자 없이 단색 가림막과 1px 잉크 경계, 우상단 X로 닫는다. */
export const 대형_서식_창: Story = {
  render: () => <WideDemo />,
}

/** 짧은 확인 · 안내용 소형 팝업 */
export const 소형_확인_창: Story = {
  render: () => <CompactDemo />,
}
