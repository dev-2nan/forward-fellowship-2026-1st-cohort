import type { Meta, StoryObj } from '@storybook/react-vite'
import { sampleTeamFields, sampleTeamProblems } from '../../data/mock/teamSettings'
import { TeamSettings } from './TeamSettings'

/* 팀 설정 화면(설정의 두 번째 탭, #/team). 값은 2026-12-01 이 컴퓨터의 분석 백엔드가 준 GET /settings 응답 그대로다. */
const meta = {
  title: '화면/팀 설정',
  parameters: { layout: 'fullscreen' },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

/** 처음 연 상태: 아무것도 바꾸지 않아 모두 기본값 */
export const 기본값: Story = { render: () => <TeamSettings fields={sampleTeamFields} problems={sampleTeamProblems} sourceDir="C:\company_docs" /> }

/** 판정 기준을 바꾼 상태. 사업 영역 · 메모 글은 시안용 예시 입력이다 */
export const 판정_기준을_바꾼_뒤: Story = {
  render: () => (
    <TeamSettings
      fields={sampleTeamFields}
      problems={sampleTeamProblems}
      initial={{
        business_domains: 'AI 교육, AI 컨설팅, AX, 인공지능, 역량진단, 디지털 리터러시',
        judgment_memo: '(예시) 공공기관 대상 교육 용역은 적극 검토한다. 사업 금액 3천만 원 미만은 우선순위를 낮춘다.',
      }}
    />
  ),
}

/** 자료 읽기 항목을 바꾼 상태: 저장하면 기초 정리를 다시 한다는 안내가 맨 위에 붙는다. 회사 이름은 시안용 예시 입력이다 */
export const 자료_읽기를_바꾼_뒤: Story = {
  render: () => <TeamSettings fields={sampleTeamFields} problems={sampleTeamProblems} initial={{ company_name: '(예시) 러닝메이트랩 주식회사' }} />,
}
