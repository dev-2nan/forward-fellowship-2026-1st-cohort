import type { Meta, StoryObj } from '@storybook/react-vite'
import { SourcePanel } from './SourcePanel'

/* 3단계의 "무엇으로 분석할지" 칸. 골라진 칸(ink 테두리 + 왼쪽 파랑 3px)과 안 골라진 칸. */

const meta = {
  title: '화면/파일 업로드 · 분석할 칸',
  component: SourcePanel,
  args: {
    name: 'story-source',
    title: '폴더의 공고 여러 건',
    description: '06_성능테스트 안의 하위 폴더를 하나씩 공고로 읽습니다',
    status: '선택 1건',
    onSelect: () => {},
    children: <p className="text-body-sm text-ink-2">칸 내용</p>,
  },
  decorators: [(Story) => <div className="h-56 w-[560px]">{Story()}</div>],
} satisfies Meta<typeof SourcePanel>
export default meta
type Story = StoryObj<typeof meta>

export const 골라짐: Story = { args: { active: true } }
export const 안_골라짐: Story = { args: { active: false } }
