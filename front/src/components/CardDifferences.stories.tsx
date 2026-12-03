import type { Meta, StoryObj } from '@storybook/react-vite'
import { differenceRows } from '../app/judgment'
import type { UsefulCard } from '../data/back/types'
import { staffCardWithDifferences } from '../data/mock/differences'
import { CardDifferences } from './CardDifferences'

/* 다른 자료와 값 차이. 값은 실제 분석 기록의 인력 카드를 줄이고 이름만 예시로 바꿨다(mock/differences.ts). */
const meta = {
  title: '유기체/CardDifferences',
  parameters: { layout: 'padded' },
  decorators: [(Story) => <div className="w-[520px] border border-rule bg-sheet px-5 py-3">{Story()}</div>],
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

const card = staffCardWithDifferences.card as Record<string, unknown>

/** 기본: 항목 넷, 소속 · 경력은 다른 값이 둘. 카드에 쓴 값은 바탕과 굵은 글자, 값마다 아래 줄에 출처 */
export const 기본: Story = { render: () => <CardDifferences rows={differenceRows(staffCardWithDifferences)} /> }

/** 항목 하나 · 다른 값 하나 */
export const 항목_하나: Story = {
  render: () => {
    const one: UsefulCard = { ...staffCardWithDifferences, card: { ...card, differences: (card.differences as unknown[]).slice(-1) } }
    return <CardDifferences rows={differenceRows(one)} />
  },
}

/** 근거가 없는 값: 출처 줄 없이 값만. 카드에 쓴 값을 정하지 못했으면(같은 날짜의 값이 엇갈림) "값 없음" */
export const 출처_없음: Story = {
  render: () => {
    const bare: UsefulCard = {
      ...staffCardWithDifferences,
      card: { employment: { value: null }, differences: [{ field: 'employment', field_name: '근무 유형', kind: '표기 차이', other_value: '정규' }] },
    }
    return <CardDifferences rows={differenceRows(bare)} />
  },
}

/** 차이가 없으면 아무것도 그리지 않는다 */
export const 차이_없음: Story = {
  render: () => <CardDifferences rows={differenceRows({ ...staffCardWithDifferences, card: { ...card, differences: [] } })} />,
}
