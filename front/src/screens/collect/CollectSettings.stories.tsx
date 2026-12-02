import type { Meta, StoryObj } from '@storybook/react-vite'
import { CollectSettings } from './CollectSettings'

/* 설정 › 공고 수집 탭(#/collect). 값은 시안용 예시다(저장 폴더 · 사용량 · 만료일). */
const meta = {
  title: '화면/공고 수집 설정',
  parameters: { layout: 'fullscreen' },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

const base = { hasKey: true, downloadDir: 'C:\\collector\\나라장터_공고', usage: { today: 12, limit: 1000 } }

/** 키가 저장돼 있고 만료일을 넣어 둔 상태(예시 값) */
export const 키_있음: Story = { render: () => <CollectSettings settings={{ ...base, keyExpiry: '2028-11-28', daysLeft: 728 }} /> }

/** 키가 없음: 1단계는 데모(가상 공고)만 된다 */
export const 키_없음: Story = { render: () => <CollectSettings settings={{ ...base, hasKey: false }} /> }

/** 키 만료 */
export const 키_만료: Story = { render: () => <CollectSettings settings={{ ...base, keyExpiry: '2026-11-30', daysLeft: -2 }} /> }

/** 새 키를 저장했지만 나라장터가 아직 받지 않음(막 승인된 키) */
export const 키_반영_대기: Story = {
  render: () => <CollectSettings settings={base} warning="키는 저장했지만 아직 나라장터 API가 이 키를 받지 않습니다. (예시 오류 문구)" savedNote="저장했어요" />,
}

/** 수집기가 꺼져 있음 */
export const 수집기_꺼짐: Story = { render: () => <CollectSettings offline onRetry={() => {}} /> }
