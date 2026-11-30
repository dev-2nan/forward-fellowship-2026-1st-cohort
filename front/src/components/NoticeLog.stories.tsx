import type { Meta, StoryObj } from '@storybook/react-vite'
import { useState } from 'react'
import { sampleNotices } from '../data/mock/search'
import { NoticeLog } from './NoticeLog'
import { StateText } from './ui/StateText'

/* 1·2단계 공고 목록. 공고는 2026-11-30 수집기로 나라장터에서 찾은 실제 공고 2건(예시)이다.
   남은 날은 2026-11-29 09:00 기준으로 고정했다(예시 시각). */
const NOW = new Date('2026-11-29T09:00:00')

const meta = {
  title: '유기체/공고 목록',
  parameters: { layout: 'padded' },
  decorators: [(Story) => <div className="flex h-[360px] w-[820px] flex-col">{Story()}</div>],
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

function CheckDemo() {
  const [selected, setSelected] = useState<string[]>([sampleNotices[1].noticeId])
  return (
    <NoticeLog
      label="찾은 공고"
      items={sampleNotices}
      mode="check"
      now={NOW}
      selected={selected}
      onPress={(n) => setSelected((prev) => (prev.includes(n.noticeId) ? prev.filter((x) => x !== n.noticeId) : [...prev, n.noticeId]))}
    />
  )
}

/** 1단계: 여러 건을 체크한다. 마감이 3일 이내면 "마감 임박"을 글자로 붙인다. */
export const 체크_여러_건: Story = { render: () => <CheckDemo /> }

function PickDemo() {
  const [picked, setPicked] = useState(sampleNotices[0].noticeId)
  return (
    <NoticeLog
      label="살펴볼 공고"
      items={sampleNotices}
      mode="pick"
      now={NOW}
      selected={[picked]}
      onPress={(n) => setPicked(n.noticeId)}
      status={(n) => (n.noticeId === sampleNotices[1].noticeId ? <StateText tone="ok">받음 · 파일 4개</StateText> : <StateText tone="dim">아직 받지 않음</StateText>)}
    />
  )
}

/** 2단계: 한 건을 고르고, 첨부를 받았는지 줄마다 적는다. */
export const 한_건_고르기: Story = { render: () => <PickDemo /> }

/** 검색 결과가 없을 때. */
export const 빈_목록: Story = {
  render: () => <NoticeLog label="찾은 공고" items={[]} mode="check" selected={[]} onPress={() => {}} empty="조건에 맞는 진행중 공고가 없습니다. 키워드를 넓히거나 조회 기간을 늘려 보세요." />,
}
