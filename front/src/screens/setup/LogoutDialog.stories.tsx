import type { Meta, StoryObj } from '@storybook/react-vite'
import { LogoutDialog } from './LogoutDialog'

/* AI 로그아웃 확인 팝업. 확인 · 로그아웃 중. */

const meta = {
  title: '화면/설정 · 로그아웃 확인',
  component: LogoutDialog,
  parameters: { layout: 'fullscreen' },
  args: { open: true, busy: false, onClose: () => {}, onConfirm: () => {} },
} satisfies Meta<typeof LogoutDialog>
export default meta
type Story = StoryObj<typeof meta>

export const 확인: Story = {}
export const 로그아웃_중: Story = { args: { busy: true } }
