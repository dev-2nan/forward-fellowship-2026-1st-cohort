import type { Meta, StoryObj } from '@storybook/react-vite'
import { JudgingScreen } from './judging/JudgingScreen'
import { ReportScreen } from './report/ReportScreen'
import { UploadScreen } from './upload/UploadScreen'

/* 3·4·5단계 화면. 앱에서는 주소의 #/upload · #/judging · #/judge · #/report 로 오간다.
   1·2단계(공고 탐색·선택)는 다른 팀원이 만든다. */

const meta = {
  title: '화면/단계',
  parameters: { layout: 'fullscreen' },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

export const 단계3_파일_업로드: Story = { render: () => <UploadScreen /> }

/** 시간 경과로 처리 과정을 흉내 낸다(약 6초). 끝나면 곧바로 근거 화면으로 넘어간다(스토리에서는 이동할 곳이 없어 마지막 상태로 머문다). */
export const 단계4_처리_중: Story = { render: () => <JudgingScreen /> }

/** 값 승인 전: 값 충돌 2건이 "값 승인 대기"로 남는다. */
export const 단계5_보고서_승인_전: Story = { render: () => <ReportScreen /> }

/** R-08 값을 승인한 뒤: 승인자·시각이 보고서에 남고 해야 할 일이 완료로 바뀐다. */
export const 단계5_보고서_승인_후: Story = {
  render: () => (
    <ReportScreen
      approvals={{
        'R-08-통신대기업-B-수행-기간': { value: '2022-11-01 ~ 2023-08-31', candidateId: 'b-cert', by: '서하늘', at: '11-29 10:12' },
      }}
    />
  ),
}
