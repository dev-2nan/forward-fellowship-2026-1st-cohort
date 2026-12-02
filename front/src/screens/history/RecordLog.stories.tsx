import type { Meta, StoryObj } from '@storybook/react-vite'
import { sampleReport } from '../../data/mock/judgment'
import type { RecordSummary } from '../../data/back/types'
import { RecordLog } from './RecordLog'

/* 분석 기록 목록. 공고 이름은 예시 보고서(mock/judgment.ts)의 실제 공고 이름이고, 상태 글자는 백엔드 값 그대로다.
   기록 번호 · 시각 · 걸린 시간 · 작성자는 시안용 예시. */

const meta = {
  title: '화면/분석 기록 · 부품',
  component: RecordLog,
  parameters: { layout: 'padded' },
  decorators: [(Story) => <div className="w-[1200px]">{Story()}</div>],
  args: { onOpen: () => {} },
} satisfies Meta<typeof RecordLog>

export default meta
type Story = StoryObj<typeof meta>

const record = (id: string, at: string, extra: Partial<RecordSummary>): RecordSummary => ({
  record: { record_id: id, name: sampleReport.group_name, files: ['공고문.hwp', '제안요청서.pdf'], added_by: '예시', added_at: at },
  status: '사람 판단 대기',
  ...extra,
})

/** 백엔드 상태 다섯 가지: 실행 중(주황 회전) · 사람 판단 대기 · 검토 완료 · 오류(빨강 경고) · 대기(분석 시작 전이라 열 수 없음). */
export const 여러_상태: Story = {
  args: {
    list: [
      record('20261201-140210_a1b2c3', '2026-12-01T14:02:10', { status: '실행 중', progress: '6/9 LLM 판정' }),
      record('20261201-133512_d4e5f6', '2026-12-01T13:35:12', { status: '사람 판단 대기', automatic_verdict: '비권장', seconds: 214 }),
      record('20261201-112003_a7b8c9', '2026-12-01T11:20:03', { status: '검토 완료', automatic_verdict: '조건부 권장', final_verdict: '비권장', reviewed_by: '예시', seconds: 93 }),
      record('20261201-101500_c0d1e2', '2026-12-01T10:15:00', { status: '오류' }),
      record('20261201-093000_f3a4b5', '2026-12-01T09:30:00', { status: '대기' }),
    ],
  },
}

/** 최종 판정이 자동 판정과 같을 때와 다를 때. 최종 판정 칸 아래에 검토자. */
export const 검토_완료만: Story = {
  args: {
    list: [
      record('20261201-112003_a7b8c9', '2026-12-01T11:20:03', { status: '검토 완료', automatic_verdict: '권장', final_verdict: '권장', reviewed_by: '예시', seconds: 40 }),
      record('20261201-102003_b7c8d9', '2026-12-01T10:20:03', { status: '검토 완료', automatic_verdict: '조건부 권장', final_verdict: '비권장', reviewed_by: '예시', seconds: 93 }),
    ],
  },
}

/** 다중 선택 체크박스 + 줄별 삭제 버튼. 실행 중인 기록은 선택 · 삭제 모두 비활성이다. */
export const 선택_및_삭제: Story = {
  args: {
    selected: ['20261201-133512_d4e5f6', '20261201-101500_c0d1e2'],
    onToggle: () => {},
    onToggleAll: () => {},
    onDelete: () => {},
    list: [
      record('20261201-140210_a1b2c3', '2026-12-01T14:02:10', { status: '실행 중', progress: '6/9 LLM 판정' }),
      record('20261201-133512_d4e5f6', '2026-12-01T13:35:12', { status: '사람 판단 대기', automatic_verdict: '비권장', seconds: 214 }),
      record('20261201-112003_a7b8c9', '2026-12-01T11:20:03', { status: '검토 완료', automatic_verdict: '조건부 권장', final_verdict: '비권장', reviewed_by: '예시', seconds: 93 }),
      record('20261201-101500_c0d1e2', '2026-12-01T10:15:00', { status: '오류' }),
    ],
  },
}
