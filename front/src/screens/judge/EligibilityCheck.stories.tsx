import type { Meta, StoryObj } from '@storybook/react-vite'
import { EligibilityCheck } from './EligibilityCheck'

const meta = {
  title: '화면/4단계 적합 판정',
  component: EligibilityCheck,
  parameters: { layout: 'fullscreen' },
} satisfies Meta<typeof EligibilityCheck>

export default meta
type Story = StoryObj<typeof meta>

/** 디자인 시스템의 기준 화면. 노트북 한 화면(1366~1440px) 기준. */
export const 기본: Story = {}
