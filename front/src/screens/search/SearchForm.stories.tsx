import type { Meta, StoryObj } from '@storybook/react-vite'
import { defaultQuery } from '../../data/mock/search'
import { SearchForm } from './SearchForm'

/* 1단계 오른쪽 검색 조건 칸. 처음 값은 수집기의 기본 검색 조건과 같다. */
const meta = {
  title: '화면/1단계 · 부품',
  parameters: { layout: 'padded' },
  decorators: [(Story) => <div className="w-[520px]">{Story()}</div>],
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

export const 기본: Story = { render: () => <SearchForm initial={defaultQuery} busy={false} hasKey onSearch={() => {}} /> }

/** 수집기에 나라장터 API 키가 없을 때: 어디서 넣는지 알린다. 데모(가상 공고)는 키 없이 된다. */
export const 키_없음: Story = { render: () => <SearchForm initial={defaultQuery} busy={false} hasKey={false} onSearch={() => {}} /> }

/** 찾는 중: 검색 버튼이 꺼진다(비활성). */
export const 찾는_중: Story = { render: () => <SearchForm initial={defaultQuery} busy hasKey onSearch={() => {}} /> }

/** 포함 키워드가 비어 있는 상태로 시작. 검색을 누르면 칸 아래에 오류 문구가 나온다. */
export const 키워드_없음: Story = {
  render: () => <SearchForm initial={{ ...defaultQuery, include: [] }} busy={false} hasKey onSearch={() => {}} />,
}
