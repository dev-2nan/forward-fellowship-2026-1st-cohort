import type { Meta, StoryObj } from '@storybook/react-vite'
import { useState } from 'react'
import { ChoiceGroup } from './ChoiceGroup'

const meta = {
  title: '원자/ChoiceGroup',
  parameters: { backgrounds: { value: 'sheet' } },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

const VERDICTS = ['권장', '조건부 권장', '비권장'].map((v) => ({ value: v, label: v }))

function Live({ start, error, disabled }: { start?: string; error?: string; disabled?: boolean }) {
  const [v, setV] = useState(start)
  return <ChoiceGroup legend="최종 판정" options={VERDICTS} value={v} onChange={setV} error={error} disabled={disabled} />
}

/** 처음: 아무것도 고르지 않았다(미리 골라 두지 않는다). 방향키로 옮기며 고른다. */
export const 기본: Story = { render: () => <Live /> }

/** 하나를 고른 상태: 고른 글자만 ink 600. */
export const 고름: Story = { render: () => <Live start="조건부 권장" /> }

/** 고르지 않고 저장하려 할 때. */
export const 오류: Story = { render: () => <Live error="최종 판정을 고르세요." /> }

/** 저장하는 동안. */
export const 비활성: Story = { render: () => <Live start="비권장" disabled /> }
