import type { FormatTagKind, SourceRef } from '../data/types'

const FORMATS: Record<string, SourceRef['format']> = { hwp: 'HWP', hwpx: 'HWPX', pdf: 'PDF', docx: 'DOCX', xlsx: 'XLSX', xlsm: 'XLSM', txt: 'TXT' }
const ATTACHMENT_FORMATS: Record<string, FormatTagKind> = { ...FORMATS, zip: 'ZIP' }

const extOf = (name: string) => {
  const i = name.lastIndexOf('.')
  return i > 0 && i < name.length - 1 ? name.slice(i + 1).toLowerCase() : ''
}

/** 파일 이름의 확장자로 분석 가능 형식을 정한다. 받지 않는 형식이면 비운다(형식을 지어 붙이지 않는다) */
export const fileFormat = (name: string): SourceRef['format'] | undefined => FORMATS[extOf(name)]

/** 2단계 공고 첨부 목록용 형식. 분석 가능 형식에 더해 수집기가 자동으로 푸는 ZIP도 표시한다 */
export const attachmentFormat = (name: string): FormatTagKind | undefined => ATTACHMENT_FORMATS[extOf(name)]

/** 미지원 파일에 점선 칩으로 보여 줄 확장자 글자(예: PPTX, DOC, ALZ). 확장자가 없거나 너무 길면 비운다 */
export const fileExtension = (name: string): string | undefined => {
  const ext = extOf(name)
  return /^[a-z0-9]{1,5}$/.test(ext) ? ext.toUpperCase() : undefined
}

/** 바이트 → 화면용 크기(0B · KB · MB) */
export const kb = (bytes: number) =>
  bytes <= 0 ? '0B' : bytes >= 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)}MB` : `${Math.max(1, Math.round(bytes / 1024))}KB`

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
  const dateOnly = /^(\d{4})-(\d{2})-(\d{2})$/.exec(closeAt.trim())
  const close = dateOnly
    ? new Date(Number(dateOnly[1]), Number(dateOnly[2]) - 1, Number(dateOnly[3]), 23, 59, 59)
    : new Date(closeAt)
  if (Number.isNaN(close.getTime())) return undefined
  if (close.getTime() <= now.getTime()) return -1
  const day = (d: Date) => Date.UTC(d.getFullYear(), d.getMonth(), d.getDate())
  return Math.round((day(close) - day(now)) / 86_400_000)
}

/** 남은 날 표시: 'D-3', 'D-day', '마감' */
export const dDay = (left: number | undefined) => (left === undefined ? '마감일 없음' : left < 0 ? '마감' : left === 0 ? 'D-day' : `D-${left}`)

/** 걸린 시간(초) → '8초', '1분 33초', '1시간 2분'. 분석 백엔드의 timing.seconds · stages[].seconds 를 찍을 때 쓴다 */
export function took(seconds: number): string {
  const s = Math.max(0, Math.round(seconds))
  if (s < 60) return `${s}초`
  if (s < 3600) return s % 60 ? `${Math.floor(s / 60)}분 ${s % 60}초` : `${s / 60}분`
  return `${Math.floor(s / 3600)}시간 ${Math.floor((s % 3600) / 60)}분`
}

/** 두 ISO 시각 사이의 초 */
export const secondsBetween = (from: string, to: string) => Math.max(0, (new Date(to).getTime() - new Date(from).getTime()) / 1000)

/** 사용자 화면에 표시되는 문구의 "LLM" 표기를 한국어 조사에 맞춰 "AI"로 바꾼다. */
export function aiText(text: string): string {
  return text
    .replace(/\bLLM이(?=\s|$|[.,):])/g, 'AI가')
    .replace(/\bLLM을(?=\s|$|[.,):])/g, 'AI를')
    .replace(/\bLLM은(?=\s|$|[.,):])/g, 'AI는')
    .replace(/\bLLM과(?=\s|$|[.,):])/g, 'AI와')
    .replace(/\bLLM으로(?=\s|$|[.,):])/g, 'AI로')
    .replace(/\bLLM\b/g, 'AI')
    .replace(/LLM(?=[가-힣])/g, 'AI')
}
