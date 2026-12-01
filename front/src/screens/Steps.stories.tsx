import type { Meta, StoryObj } from '@storybook/react-vite'
import { CurrentContext } from '../app/current'
import { defaultQuery, sampleNotices, sampleReceived } from '../data/mock/search'
import { JudgingScreen } from './judging/JudgingScreen'
import { ReportScreen } from './report/ReportScreen'
import { SearchScreen } from './search/SearchScreen'
import { SelectScreen } from './select/SelectScreen'
import { UploadScreen } from './upload/UploadScreen'

/* 단계별 화면. 앱에서는 주소의 #/search · #/select · #/upload · #/judging · #/judge · #/report 로 오간다.
   1·2단계는 수집기(collector/)를 부른다. 스토리에서는 수집기 없이 예시 공고(2026-11-30 나라장터 실제 공고 2건)로 보여 준다. */

const meta = {
  title: '화면/단계',
  parameters: { layout: 'fullscreen' },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

const samples = sampleNotices.map((n) => ({ ...n, sample: true }))
const picked = samples[1]
/** 1단계와 2단계 빈 상태: 아직 고른 공고가 없어 머리는 한 줄 안내다(예시 공고를 띄우지 않는다) */
const noNotice = { notice: null, stamps: {} }
/** 2단계: 머리에 지금 보고 있는 공고 */
const pickedNotice = { notice: { numberCode: picked.noticeId, title: picked.title, deadline: '2026-12-15 13:00' }, stamps: {} }

/** 예시 결과를 띄운 상태. 수집기가 켜져 있으면 오른쪽 조건으로 실제 검색도 된다. */
export const 단계1_공고_탐색: Story = {
  render: () => (
    <CurrentContext value={noNotice}>
      <SearchScreen result={{ query: defaultQuery, notices: samples, excluded: 0, warnings: [], sample: true }} shortlist={[picked]} />
    </CurrentContext>
  ),
}

/** 검색 전. 수집기가 없으면(스토리북) 연결하지 못했다는 오류와 "예시 결과 보기"가 나온다. */
export const 단계1_검색_전: Story = {
  render: () => (
    <CurrentContext value={noNotice}>
      <SearchScreen />
    </CurrentContext>
  ),
}

/** 고른 공고의 첨부를 받은 뒤. 이 공고로 3단계에 넘어갈 수 있다. */
export const 단계2_공고_선택: Story = {
  render: () => (
    <CurrentContext value={pickedNotice}>
      <SelectScreen
        shortlist={samples}
        picked={picked}
        downloads={{ [picked.noticeId]: { folder: '', saved: [], skipped: [], failed: [], files: sampleReceived[picked.noticeId] } }}
      />
    </CurrentContext>
  ),
}

/** 첨부를 받기 전. 주요 버튼 "이 공고로 파일 업로드"는 꺼져 있다(비활성). */
export const 단계2_받기_전: Story = {
  render: () => (
    <CurrentContext value={pickedNotice}>
      <SelectScreen shortlist={samples} picked={picked} />
    </CurrentContext>
  ),
}

/** 1단계에서 체크한 공고가 없을 때. */
export const 단계2_빈_상태: Story = {
  render: () => (
    <CurrentContext value={noNotice}>
      <SelectScreen shortlist={[]} />
    </CurrentContext>
  ),
}

export const 단계3_파일_업로드: Story = { render: () => <UploadScreen /> }

/** 2단계에서 받은 파일로 시작한 상태. */
export const 단계3_받은_파일로_시작: Story = { render: () => <UploadScreen received={sampleReceived[sampleNotices[1].noticeId]} /> }

/** 받은 파일 중 받지 않는 형식(zip)이 있을 때: 완료가 아니라 오류로 보이고 "읽지 못했습니다" 안내가 나온다. zip 이름과 크기는 예시. */
export const 단계3_받지_않는_형식: Story = {
  render: () => <UploadScreen received={[...sampleReceived[sampleNotices[1].noticeId], { name: '제출서식 모음(예시).zip', size: 52000 }]} />,
}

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
