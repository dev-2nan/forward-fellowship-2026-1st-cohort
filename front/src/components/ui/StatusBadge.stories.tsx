import type { Meta, StoryObj } from '@storybook/react-vite'
import { StatusBadge } from './StatusBadge'

const meta = {
  title: '원자/StatusBadge',
  component: StatusBadge,
  parameters: { backgrounds: { value: 'sheet' } },
  argTypes: {
    verdict: { control: 'inline-radio', options: ['ok', 'fail', 'check', 'missing'] },
    size: { control: 'inline-radio', options: ['md', 'sm'] },
  },
  args: { verdict: 'check', size: 'md' },
} satisfies Meta<typeof StatusBadge>

export default meta
type Story = StoryObj<typeof meta>

export const 기본: Story = {}

/** 판정 상태 네 가지. 색만으로 구분하지 않고 아이콘과 글자를 함께 쓴다. 부적합만 바탕을 채운다. */
export const 모든_상태: Story = {
  render: (args) => (
    <div className="flex flex-col gap-4">
      {(['md', 'sm'] as const).map((size) => (
        <div key={size} className="flex items-center gap-3">
          <span className="w-8 font-mono text-caption text-ink-3">{size}</span>
          {(['ok', 'fail', 'check', 'missing'] as const).map((v) => (
            <StatusBadge key={v} {...args} verdict={v} size={size} />
          ))}
        </div>
      ))}
    </div>
  ),
}
