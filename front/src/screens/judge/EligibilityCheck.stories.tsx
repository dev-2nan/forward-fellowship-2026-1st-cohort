import type { Meta, StoryObj } from '@storybook/react-vite'
import { EligibilityCheck } from './EligibilityCheck'

const meta = {
  title: '화면/4단계 적합 판정',
  component: EligibilityCheck,
  parameters: { layout: 'fullscreen' },
} satisfies Meta<typeof EligibilityCheck>

export default meta
type Story = StoryObj<typeof meta>

/** 디자인 시스템의 기준 화면. 노트북 한 화면(1366~1440px) 기준. 기록 없이 열어 예시 보고서(mock/judgment.ts, 회사 쪽 값은 예시)를 보인다.
 *  결론 탭의 판정 요약부터 시작하고, 최종 판정은 비어 있다. */
export const 기본: Story = {}

/** 백엔드에 닿지 못하거나 보고서가 없는 기록: 오류 안내만 보인다(백엔드가 꺼져 있으면 이 상태). */
export const 불러오기_실패: Story = { args: { recordId: '20261201-000000_없음' } }
