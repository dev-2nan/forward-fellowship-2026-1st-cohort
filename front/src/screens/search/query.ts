import type { SearchQuery } from '../../data/types'

/** 쉼표·줄바꿈으로 나눈 키워드 목록. 빈 칸과 같은 말(대소문자 무시)은 한 번만 */
export function splitKeywords(text: string): string[] {
  const seen = new Set<string>()
  return text
    .split(/[,\n]/)
    .map((k) => k.trim())
    .filter((k) => k && !seen.has(k.toLowerCase()) && seen.add(k.toLowerCase()))
}

export const joinKeywords = (list: string[]) => list.join(', ')

/** 화면 입력칸의 값(글자) */
export type QueryForm = { source: SearchQuery['source']; include: string; exclude: string; maxCount: string; lookbackDays: string; kinds: SearchQuery['kinds'] }

export const toForm = (q: SearchQuery): QueryForm => ({
  source: q.source,
  include: joinKeywords(q.include),
  exclude: joinKeywords(q.exclude),
  maxCount: String(q.maxCount),
  lookbackDays: String(q.lookbackDays),
  kinds: q.kinds,
})

/** 입력칸 값을 검색 조건으로 바꾼다. 잘못된 칸이 있으면 칸별 오류 문구를 돌려준다 */
export function fromForm(f: QueryForm): { query?: SearchQuery; errors: Partial<Record<keyof QueryForm, string>> } {
  const errors: Partial<Record<keyof QueryForm, string>> = {}
  const include = splitKeywords(f.include)
  const count = Number(f.maxCount)
  const days = Number(f.lookbackDays)
  if (include.length === 0) errors.include = '포함 키워드를 하나 이상 넣어 주세요.'
  if (!Number.isInteger(count) || count < 1 || count > 500) errors.maxCount = '1~500 사이 숫자'
  if (!Number.isInteger(days) || days < 1 || days > 365) errors.lookbackDays = '1~365 사이 숫자'
  if (f.kinds.length === 0) errors.kinds = '업무구분을 하나 이상 골라 주세요.'
  if (Object.keys(errors).length) return { errors }
  return { errors, query: { source: f.source, include, exclude: splitKeywords(f.exclude), maxCount: count, lookbackDays: days, kinds: f.kinds } }
}
