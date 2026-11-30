import type { Meta, StoryObj } from '@storybook/react-vite'
import { sampleNotices, sampleReceived } from '../../data/mock/search'
import { NoticeDetail } from './NoticeDetail'

/* 2단계 오른쪽 "고른 공고" 칸. 공고와 받은 파일은 2026-11-30 나라장터에서 찾아 받은 실제 값(예시)이다.
   받기 실패 사유 문구는 화면 확인용 예시다. */
const notice = sampleNotices[1]
const files = sampleReceived[notice.noticeId]

const meta = {
  title: '화면/2단계 · 부품',
  parameters: { layout: 'padded' },
  decorators: [(Story) => <div className="w-[520px]">{Story()}</div>],
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

/** 받기 전: 공고 첨부 목록과 "첨부파일 받기". */
export const 받기_전: Story = { render: () => <NoticeDetail notice={notice} busy={false} onDownload={() => {}} /> }

/** 받는 중: 버튼이 꺼지고(비활성) 돌아가는 아이콘이 붙는다. */
export const 받는_중: Story = { render: () => <NoticeDetail notice={notice} busy onDownload={() => {}} /> }

/** 받은 뒤: 받은 파일과 크기, 저장 위치. */
export const 받은_뒤: Story = {
  render: () => (
    <NoticeDetail
      notice={notice}
      busy={false}
      onDownload={() => {}}
      download={{ folder: 'collector\\나라장터_공고\\(예시 폴더)', saved: files.map((f) => f.name), skipped: [], failed: [], files }}
    />
  ),
}

/** 수집기에 닿지 못했을 때(오류). */
export const 받기_실패: Story = {
  render: () => (
    <NoticeDetail
      notice={notice}
      busy={false}
      onDownload={() => {}}
      error="수집기에 연결하지 못했습니다. collector 폴더의 run_windows.bat을 실행한 뒤 다시 받으세요."
    />
  ),
}

/** 일부 파일만 받지 못했을 때(예시 사유). */
export const 일부_실패: Story = {
  render: () => (
    <NoticeDetail
      notice={notice}
      busy={false}
      onDownload={() => {}}
      download={{
        folder: 'collector\\나라장터_공고\\(예시 폴더)',
        saved: files.slice(1).map((f) => f.name),
        skipped: [],
        failed: [{ name: files[0].name, error: '예시 · 응답 시간 초과' }],
        files: files.slice(1),
      }}
    />
  ),
}

/** 공고일이 없는 공고: 값 자리에 "공고일 없음"을 글자로 적는다. */
export const 공고일_없음: Story = {
  render: () => <NoticeDetail notice={{ ...notice, postedAt: undefined }} busy={false} onDownload={() => {}} />,
}
