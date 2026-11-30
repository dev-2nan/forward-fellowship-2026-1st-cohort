import type { SourceRef } from '../data/types'

const FORMATS: Record<string, SourceRef['format']> = { hwp: 'HWP', hwpx: 'HWPX', pdf: 'PDF', docx: 'DOCX', xlsx: 'XLSX' }

/** 파일 이름의 확장자로 형식을 정한다. 받지 않는 형식이면 비운다(형식을 지어 붙이지 않는다) */
export const fileFormat = (name: string): SourceRef['format'] | undefined => FORMATS[name.split('.').pop()?.toLowerCase() ?? '']

/** 바이트 → 화면용 크기(KB · MB) */
export const kb = (bytes: number) => (bytes >= 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)}MB` : `${Math.max(1, Math.round(bytes / 1024))}KB`)

/** ISO 시각 → 'YYYY-MM-DD HH:mm'. 값이 없으면 빈 문자열 */
export const dateTime = (iso?: string) => (iso ? iso.slice(0, 16).replace('T', ' ') : '')

/** 지금 시각 → 'MM-DD HH:mm' (진행 노선에 찍는 단계 도달 시각) */
export const stampNow = (d = new Date()) => {
  const p = (n: number) => String(n).padStart(2, '0')
  return `${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

/** 마감까지 남은 날. 마감이 지났으면 음수, 마감일이 없으면 undefined. 날짜 단위로 센다(오늘 마감 = 0) */
export function daysLeft(closeAt: string | undefined, now = new Date()): number | undefined {
  if (!closeAt) return undefined
  const close = new Date(closeAt)
  if (Number.isNaN(close.getTime())) return undefined
  if (close.getTime() <= now.getTime()) return -1
  const day = (d: Date) => Date.UTC(d.getFullYear(), d.getMonth(), d.getDate())
  return Math.round((day(close) - day(now)) / 86_400_000)
}

/** 남은 날 표시: 'D-3', 'D-day', '마감' */
export const dDay = (left: number | undefined) => (left === undefined ? '마감일 없음' : left < 0 ? '마감' : left === 0 ? 'D-day' : `D-${left}`)
