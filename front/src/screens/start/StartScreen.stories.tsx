import type { Meta, StoryObj } from '@storybook/react-vite'
import { StartScreen } from './StartScreen'

/* 공고 분석 시작 선택 화면(#/start). 1단계 공고 탐색과 3단계 파일 바로 업로드 중 골라 시작한다. */
const meta = {
  title: '화면/공고 분석 시작',
  parameters: { layout: 'fullscreen' },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

export const 기본: Story = {
  render: () => <StartScreen onSearch={() => {}} onUpload={() => {}} onHistory={() => {}} />,
}
