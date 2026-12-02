import type { FolderGroup } from '../../data/back/types'

/** 폴더 그룹 안의 실제 읽을 수 있는 파일 수(g.files 에는 미지원 파일도 포함된다) */
export const readableCount = (g: FolderGroup) => Math.max(0, g.files.length - (g.unsupported?.length ?? 0))

/** 이전 기록 상태 문구를 자연스럽게 정리한다 */
export function pastLabel(status?: string): string {
  if (!status) return '이전 기록 있음'
  if (status === '실행 중') return '분석 중'
  if (status === '대기' || status === '취소됨' || status === '오류') return `이전 기록 · ${status}`
  return `이미 분석함 · ${status}`
}
