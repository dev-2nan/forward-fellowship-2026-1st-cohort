import type { Meta, StoryObj } from '@storybook/react-vite'
import { CircleSlash, ClipboardList } from 'lucide-react'
import { StatusBadge } from './StatusBadge'

const meta = {
  title: '원자/StatusBadge',
  component: StatusBadge,
  parameters: { backgrounds: { value: 'sheet' } },
  argTypes: {
    verdict: { control: 'inline-radio', options: ['ok', 'fail', 'check', 'missing'] },
    size: { control: 'inline-radio', options: ['lg', 'md', 'sm'] },
  },
  args: { verdict: 'check', size: 'md' },
} satisfies Meta<typeof StatusBadge>

export default meta
type Story = StoryObj<typeof meta>

export const 기본: Story = {}

/** 판정 상태 네 가지. 색만으로 구분하지 않고 아이콘과 글자를 함께 쓴다. 부적합만 바탕을 채운다. */
export const 모든_상태: Story = {
  render: () => (
    <div className="flex flex-col gap-4">
      {(['lg', 'md', 'sm'] as const).map((size) => (
        <div key={size} className="flex items-center gap-3">
          <span className="w-8 font-mono text-caption text-ink-3">{size}</span>
          {(['ok', 'fail', 'check', 'missing'] as const).map((v) => (
            <StatusBadge key={v} verdict={v} size={size} />
          ))}
        </div>
      ))}
    </div>
  ),
}

/** 중립(plain): 판정 결과도 자료 없음도 아닌 상태. 회색 실선이라 점선(자료 없음)과 구분된다.
 *  글자는 백엔드가 주는 한글 값(back/handover/values.md 의 요구 상태)을 그대로 넘기고, 아이콘으로 서로 구분한다. */
export const 중립: Story = {
  render: () => (
    <div className="flex flex-col gap-4">
      {(['md', 'sm'] as const).map((size) => (
        <div key={size} className="flex items-center gap-3">
          <span className="w-8 font-mono text-caption text-ink-3">{size}</span>
          <StatusBadge tone="plain" label="제출 준비" icon={ClipboardList} size={size} />
          <StatusBadge tone="plain" label="해당 없음" icon={CircleSlash} size={size} />
          <StatusBadge verdict="missing" size={size} />
        </div>
      ))}
    </div>
  ),
}
