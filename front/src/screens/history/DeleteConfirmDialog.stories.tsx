import type { Meta, StoryObj } from '@storybook/react-vite'
import { sampleReport } from '../../data/mock/judgment'
import type { RecordSummary } from '../../data/back/types'
import { DeleteConfirmDialog } from './DeleteConfirmDialog'

/* 분석 기록 삭제 확인 팝업. 단건 · 다중(5건 이상 스크롤) · 삭제 중 · 오류 상태. */

const meta = {
  title: '화면/분석 기록 · 삭제 확인',
  component: DeleteConfirmDialog,
  parameters: { layout: 'fullscreen' },
  args: { busy: false, onClose: () => {}, onConfirm: () => {} },
} satisfies Meta<typeof DeleteConfirmDialog>

export default meta
type Story = StoryObj<typeof meta>

const record = (id: string, at: string, name: string, status = '사람 판단 대기'): RecordSummary => ({
  record: { record_id: id, name, files: ['공고문.hwp', '제안요청서.pdf'], added_by: '예시', added_at: at },
  status,
})

/** 1건 삭제 확인 */
export const 단건_삭제_확인: Story = {
  args: {
    targets: [record('20261201-133512_d4e5f6', '2026-12-01T13:35:12', sampleReport.group_name, '검토 완료')],
  },
}

/** 6건 선택 시: 상단 제목과 하단 버튼은 고정되고 가운데 목록 영역만 세로 스크롤된다 */
export const 다중_삭제_스크롤: Story = {
  args: {
    targets: [
      record('20261201-140210_a1b2c3', '2026-12-01T14:02:10', sampleReport.group_name, '검토 완료'),
      record('20261201-133512_d4e5f6', '2026-12-01T13:35:12', '교직원 AI 디지털 역량 연수 프로그램 운영 용역', '사람 판단 대기'),
      record('20261201-112003_a7b8c9', '2026-12-01T11:20:03', 'AX 자율주행 공동조사 차량 구축 용역', '검토 완료'),
      record('20261201-101500_c0d1e2', '2026-12-01T10:15:00', 'AI 전공 공통 교육과정 개발 용역', '오류'),
      record('20261130-164500_e1f2a3', '2026-11-30T16:45:00', '스마트 교육 플랫폼 고도화 사업', '대기'),
      record('20261129-091000_b4c5d6', '2026-11-29T09:10:00', '공공기관 데이터 분석 컨설팅', '검토 완료'),
    ],
  },
}

/** 삭제 요청 처리 중: 버튼이 비활성화되고 회전 아이콘이 표시된다 */
export const 삭제_중: Story = {
  args: {
    busy: true,
    targets: [
      record('20261201-133512_d4e5f6', '2026-12-01T13:35:12', sampleReport.group_name, '사람 판단 대기'),
      record('20261201-101500_c0d1e2', '2026-12-01T10:15:00', 'AI 전공 공통 교육과정 개발 용역', '오류'),
    ],
  },
}

/** 삭제 실패 오류(분석기 꺼짐 · 실행 중 409 등): 팝업 안에 오류 줄을 표시한다 */
export const 삭제_실패_오류: Story = {
  args: {
    error: '분석기에 연결하지 못했습니다. 분석기가 켜져 있는지 확인하세요.',
    targets: [record('20261201-133512_d4e5f6', '2026-12-01T13:35:12', sampleReport.group_name, '사람 판단 대기')],
  },
}
