import type { Meta, StoryObj } from '@storybook/react-vite'
import { CurrentContext } from '../app/current'
import { progressFinished, progressRunning } from '../data/mock/progress'
import { defaultQuery, sampleNotices, sampleReceived } from '../data/mock/search'
import { JudgingView } from './judging/JudgingScreen'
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

/** 2단계를 거치지 않고 바로 연 상태: 빈 목록에서 시작하고, 오른쪽은 "직접 올린 공고" 안내다. */
export const 단계3_빈_상태: Story = { render: () => <UploadScreen /> }

/** 2단계에서 받은 파일로 시작한 상태. 파일은 "올릴 준비"이고 줄마다 뺄 수 있다.
 *  "적합 판정 시작"을 누르면 실제로 수집기와 분석 백엔드를 부른다(꺼져 있으면 오류 안내가 뜬다). */
export const 단계3_받은_파일로_시작: Story = {
  render: () => <UploadScreen notice={sampleNotices[1]} received={sampleReceived[sampleNotices[1].noticeId]} />,
}

/** 받은 파일 중 받지 않는 형식(zip)이 있을 때: 오류로 남고 올리지 않는다. zip 이름과 크기는 예시. */
export const 단계3_받지_않는_형식: Story = {
  render: () => (
    <UploadScreen notice={sampleNotices[1]} received={[...sampleReceived[sampleNotices[1].noticeId], { name: '제출서식 모음(예시).zip', size: 52000 }]} />
  ),
}

/** 1단계 "예시 결과"(수집기 미연결)에서 고른 공고: 파일을 실제로 받지 않았으므로 올릴 수 없다고 밝힌다. */
export const 단계3_예시_공고: Story = { render: () => <UploadScreen received={sampleReceived[picked.noticeId]} /> }

/** 분석 중: 분석 백엔드의 진행 알림을 몇 초마다 읽어 9단계를 보여 준다. 알림 문구는 back/README.md 의 실제 출력, 시각은 예시. */
export const 단계4_처리_중: Story = { render: () => <JudgingView recordId="20261201-134049_e2b50e" events={progressRunning} /> }

/** "적합 판정 시작"을 누른 직후: 진행 알림이 아직 하나도 오지 않은 상태. */
export const 단계4_시작_직후: Story = { render: () => <JudgingView recordId="20261201-134049_e2b50e" events={[]} /> }

/** 분석을 마친 순간. 앱에서는 곧바로 판정 근거 화면으로 넘어간다. */
export const 단계4_처리_끝: Story = { render: () => <JudgingView recordId="20261201-134049_e2b50e" events={progressFinished} /> }

/** 3단계를 거치지 않고 바로 연 상태: 분석한 기록이 없다고 알리고 3단계로 돌려보낸다. */
export const 단계4_기록_없음: Story = { render: () => <JudgingView events={[]} onBack={() => {}} /> }

/** 분석 백엔드에 닿지 못할 때: 읽은 데까지 두고, 다시 연결되면 이어서 보여 준다. */
export const 단계4_백엔드_꺼짐: Story = {
  render: () => (
    <JudgingView recordId="20261201-134049_e2b50e" events={progressRunning} error="분석 백엔드에 연결하지 못했습니다. 다시 연결되면 이어서 보여 줍니다." />
  ),
}

/** 기록 없이 연 상태: 예시 보고서(mock/judgment.ts)이고 최종 판정은 저장 전이라 점선 "최종 판정 전". */
export const 단계5_보고서_최종_판정_전: Story = { render: () => <ReportScreen /> }

/** 4단계에서 최종 판정을 저장한 뒤: 자동 판정과 최종 판정이 나란히, 이유와 정성 평가 내 평가가 보고서에 남는다. 검토 값은 예시. */
export const 단계5_보고서_최종_판정_후: Story = {
  render: () => (
    <ReportScreen
      review={{
        reviewer: '예시',
        saved_at: '2026-12-01T09:06:01',
        automatic_verdict: '비권장',
        final_verdict: '조건부 권장',
        reason: '그룹웨어 운영은 협력사와 공동으로 보완할 수 있어 조건부로 본다 (예시)',
        ratings: { E33: { rating: '하', memo: '정보시스템 운영 실적이 없어 낮게 봄 (예시)' } },
        memo: '',
      }}
    />
  ),
}
