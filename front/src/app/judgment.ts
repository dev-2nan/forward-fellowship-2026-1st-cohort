/* 분석 백엔드 판정 보고서의 값을 화면 부품에 맞추는 규칙.
   글자는 백엔드가 주는 한글을 그대로 쓰고(back/handover/README.md 8절 7), 여기서는 도장의 색조와 아이콘만 정한다.
   색조는 디자인 시스템의 판정 상태색 넷, 조건부 권장 전용 cond(호박), 중립(plain)뿐이다(DESIGN.md Status Badge). 같은 색조끼리는 아이콘으로 구분한다. */
import { CircleAlert, CircleCheck, CircleHelp, CircleSlash, CircleX, ClipboardList, type LucideIcon } from 'lucide-react'
import type { BadgeTone } from '../components/ui/StatusBadge'
import type { CardSource, EvaluationItem, Evidence, JudgmentReport, Location, QualitativeRating, ReasonItem, RequirementResult, RequirementStatus, TopicFit, UsefulCard, Verdict } from '../data/back/types'
import type { SourceRef } from '../data/types'
import { aiText, fileFormat } from './format'

export type Mark = { tone: BadgeTone; icon: LucideIcon }

/** 요구 하나의 상태 6종 */
export const STATUS_MARK: Record<RequirementStatus, Mark> = {
  '충족·증명': { tone: 'ok', icon: CircleCheck },
  '충족·미증명': { tone: 'cond', icon: CircleAlert },
  미충족: { tone: 'fail', icon: CircleX },
  '확인 필요': { tone: 'check', icon: CircleHelp },
  '제출 준비': { tone: 'plain', icon: ClipboardList },
  '해당 없음': { tone: 'plain', icon: CircleSlash },
}

/** 공고 전체의 자동 · 최종 판정 */
export const VERDICT_MARK: Record<Verdict, Mark> = {
  권장: { tone: 'ok', icon: CircleCheck },
  '조건부 권장': { tone: 'cond', icon: CircleAlert },
  비권장: { tone: 'fail', icon: CircleX },
}

/** 사업 영역 적합성 */
export const TOPIC_MARK: Record<TopicFit, Mark> = {
  적합: { tone: 'ok', icon: CircleCheck },
  '일부 적합': { tone: 'cond', icon: CircleAlert },
  부적합: { tone: 'fail', icon: CircleX },
  '확인 필요': { tone: 'check', icon: CircleHelp },
}

export const VERDICTS: Verdict[] = ['권장', '조건부 권장', '비권장']

/** 백엔드 출처의 파일 이름. original_name 은 "기록 이름/파일 이름"(공고) 또는 "역할 폴더/…/파일 이름"(회사 자료)이라 마지막 조각만 쓴다 */
export const fileName = (originalName: string) => originalName.split('/').at(-1) ?? originalName

/** 백엔드 출처(공고 원문 Evidence · 회사 카드 CardSource) → 출처 칩. 위치 글자(location.text)는 백엔드가 만든 그대로 쓴다 */
export function sourceRef(src: Evidence | CardSource): SourceRef {
  const name = fileName(src.original_name)
  return { format: fileFormat(name), file: name.replace(/\.[^.]+$/, ''), at: src.location?.text ?? '' }
}

/** 판정 주체 표시: "코드" → "규칙", "LLM:<모델>" → "AI" */
export const decidedBy = (by?: string) => {
  if (!by) return ''
  if (by.startsWith('LLM')) return 'AI'
  if (by === '코드') return '규칙'
  return aiText(by)
}

/** 판정 이유 하나가 가리키는 것: 요구(subject 가 "R20 …")면 그 요구, 아니면 사업 영역 판단.
 *  도장 · 설명 · 판정 주체를 여기서 정한다. explanation 이 비면 요구의 이유나 사업 영역 이유를 쓴다 */
export function reasonTarget(report: JudgmentReport, item: ReasonItem): { mark?: Mark; label?: string; explanation: string; decidedBy: string; requirement?: RequirementResult } {
  const number = item.subject?.split(' ')[0] ?? ''
  const requirement = report.requirements.find((r) => r.number === number)
  if (requirement)
    return { mark: STATUS_MARK[requirement.status], label: requirement.status, explanation: aiText(item.explanation || requirement.reason || ''), decidedBy: decidedBy(item.decided_by || requirement.decided_by), requirement }
  if (isTopicReason(item)) {
    const fit = report.topic?.fit ?? '확인 필요'
    return { mark: TOPIC_MARK[fit], label: fit, explanation: aiText(item.explanation || report.topic?.reason || ''), decidedBy: decidedBy(item.decided_by || report.topic?.decided_by) }
  }
  // 유사 실적 · 자격 요구 요약처럼 요구도 사업 영역도 아닌 이유: 백엔드가 따로 상태를 주지 않으므로 도장 없이 설명만 둔다
  return { explanation: aiText(item.explanation ?? ''), decidedBy: decidedBy(item.decided_by) }
}

/** 사업 영역 판단에서 나온 이유인지. 백엔드는 이 이유에만 subject "사업 영역"을 붙인다(back/bidkit/judging/verdict.py decide_verdict) */
export const isTopicReason = (item: ReasonItem) => item.subject === '사업 영역'

/** 보고서에 내용이 실린 회사 카드(활용 정보 · 유사 실적 · 결과 피드백). 요구 · 평가 항목은 카드 ID 만 갖고 있어 여기서 찾는다.
 *  없으면 그 카드의 내용은 보고서에 없다(백엔드에 요구별 근거 추가를 요청해 둠) */
export function cardsById(r: JudgmentReport): Map<string, UsefulCard> {
  const all = [...Object.values(r.useful ?? {}).flat(), ...(r.similar_performance ?? []), ...(r.feedback_all ?? [])]
  return new Map(all.map((c) => [c.card_id, c]))
}

/** 카드 한 줄 요약: 백엔드 label("실적 | 엑셀 정리 | …")을 화면 구분자로 */
export const cardLabel = (c: UsefulCard) => c.label.split(' | ').join(' · ')

/** 카드 내용(card)에 담긴 출처들 */
export const cardSources = (c: UsefulCard) => ((c.card as { sources?: CardSource[] } | undefined)?.sources ?? []) as CardSource[]

export type CardDifference = { kind?: string; field?: string; field_name?: string; other_value?: unknown; evidence?: Evidence[] }

const DIFF_FIELD_FALLBACK: Record<string, string> = {
  client: '발주처',
  title: '사업명',
  period: '기간',
  amount: '금액',
  participants: '인원',
  content: '내용',
  note: '비고',
  name: '이름',
  holder: '보유 기업',
  scope: '인증 범위',
  rank: '수상 등급',
  first_certified: '최초 인증일',
  issued: '발급일',
  validity: '유효기간',
  issuer: '발급 기관',
  when: '시기',
  value: '값',
  as_of: '기준일',
  affiliation: '소속',
  position: '직위',
  specialty: '전문 분야',
  career: '경력',
  education: '학력',
  lecture_career: '강의 경력',
  employment: '근무 유형',
}

/** 카드 안 SourcedValue 의 value(문자 · 숫자 · 기간 · 금액 · 배열)를 사람이 읽는 한 줄 글자로 바꾼다 */
function formatAdoptedValue(raw: unknown): string {
  if (raw == null || raw === '') return ''
  if (typeof raw === 'string' || typeof raw === 'number') return String(raw)
  if (Array.isArray(raw)) return raw.map(formatAdoptedValue).filter(Boolean).join(', ')
  if (typeof raw === 'object') {
    const obj = raw as Record<string, unknown>
    if (typeof obj.won === 'number') {
      const base = `${obj.won.toLocaleString('ko-KR')}원`
      return typeof obj.vat === 'string' && obj.vat && obj.vat !== '모름' ? `${base}(VAT ${obj.vat})` : base
    }
    if (typeof obj.start === 'string' && typeof obj.end === 'string') {
      const len = obj.precision === 'year' ? 4 : obj.precision === 'month' ? 7 : 10
      const s = obj.start.slice(0, len)
      const e = obj.end.slice(0, len)
      return s === e ? s : `${s} ~ ${e}`
    }
  }
  return ''
}

/** 다른 자료와 값이 다른 항목들(card.differences). 예: 실적증명서와 엑셀 정리의 기간 차이 */
export const cardDifferences = (c: UsefulCard) => ((c.card as { differences?: CardDifference[] } | undefined)?.differences ?? []) as CardDifference[]

/** 값 하나와 그 출처 한 줄. at 은 짧은 위치("표 37", "1쪽 표 1"), title 은 마우스를 올리면 보일 전체 경로 · 위치 */
export type SourcedLine = { text: string; file: string; at: string; title: string }

/** 다른 자료와 값 차이의 항목 하나: 카드에 쓴 값과, 그와 다른 자료의 값들 */
export type DifferenceRow = { field: string; label: string; used: SourcedLine; others: SourcedLine[] }

/** 위치를 짧게: 쪽 · 표 · 시트 칸만. 구역 · 문단 · 행 · 열은 전체 위치(title)에서 본다. 줄일 것이 없으면 백엔드 위치 글자 그대로 */
export function shortLocation(location?: Location): string {
  if (!location) return ''
  const parts = [
    location.page != null ? `${location.page}쪽` : '',
    location.sheet ? `시트 ${location.sheet}${location.cell ? ` ${location.cell}` : ''}` : '',
    location.table != null ? `표 ${location.table + 1}` : '',
  ].filter(Boolean)
  return parts.length > 0 ? parts.join(' ') : location.text
}

/** 값과 그 값의 첫 근거(Evidence)를 한 줄로 */
function sourcedLine(text: string, evidence?: Evidence[]): SourcedLine {
  const first = evidence?.[0]
  if (!first) return { text, file: '', at: '', title: '' }
  const file = fileName(first.original_name).replace(/\.[^.]+$/, '')
  return { text, file, at: shortLocation(first.location), title: `${first.original_name} · ${first.location.text}` }
}

/** 다른 자료와 값 차이를 항목별로 묶는다(같은 항목의 다른 값이 여럿이면 한 항목 아래에). 차이 종류(표기 차이 등)는 쓰지 않는다:
 *  제목 "다른 자료와 값 차이"가 이미 말해 준다 */
export function differenceRows(c: UsefulCard): DifferenceRow[] {
  const cardObj = (c.card ?? {}) as Record<string, unknown>
  const rows = new Map<string, DifferenceRow>()
  for (const d of cardDifferences(c)) {
    const field = d.field ?? ''
    let row = rows.get(field)
    if (!row) {
      const entry = cardObj[field] as { value?: unknown; evidence?: Evidence[] } | undefined
      row = {
        field,
        label: d.field_name || DIFF_FIELD_FALLBACK[field] || field,
        used: sourcedLine(formatAdoptedValue(entry?.value), entry?.evidence),
        others: [],
      }
      rows.set(field, row)
    }
    row.others.push(sourcedLine(d.other_value != null ? String(d.other_value) : '', d.evidence))
  }
  return [...rows.values()]
}

/** 정량은 예상 / 배점, 정성은 사람이 매긴 내 평가, 그 밖은 종류 */
export function evalSide(x: EvaluationItem, rating?: QualitativeRating) {
  if (x.type === '정량' && x.max_points != null) return `${x.expected_points ?? '-'} / ${x.max_points}점`
  if (x.type === '정성') return rating?.rating ? `내 평가 ${rating.rating}` : '내 평가 전'
  return x.type
}
/** 평가 기준 원문에서 "평가항목:" 부분만 줄 제목으로 */
export const evalTitle = (x: EvaluationItem) => x.text.split('평가항목: ')[1]?.split(' | ')[0] ?? x.text

/** 정량은 예상 / 배점, 정성은 원문의 배점(배점기준: 20, 배점: 15, 배점기준: (6)) */
export function evalPoints(x: EvaluationItem): string {
  if (x.type === '정량') return evalSide(x)
  const m = x.text.match(/(?:배점기준|배점)\s*:\s*\(?([\d.]+)\)?/)
  return m ? `배점 ${m[1]}점` : ''
}

/** 평가 기준 원문이 "키: 값 | 키: 값" 구조면 라벨 · 값 줄로 나눈다. 아니면 빈 목록(원문 그대로 출력) */
export function evalFields(text: string): Array<{ label: string; value: string }> {
  const parts = text
    .split(' | ')
    .map((p) => p.trim())
    .filter(Boolean)
  if (parts.length < 2) return []
  const parsed: Array<{ label: string; value: string }> = []
  for (const p of parts) {
    const idx = p.indexOf(':')
    if (idx <= 0) return []
    const label = p.slice(0, idx).trim()
    const value = p.slice(idx + 1).trim()
    if (!label || !value) return []
    parsed.push({ label, value })
  }
  return parsed
}

/** 판정 이유와 조건부일 때 할 일을 화면에 어떻게 나눌지.
 *  백엔드는 조건부 권장일 때 두 칸에 같은 목록을 넣고(back/bidkit/judging/verdict.py decide_verdict), 그 밖의 판정에는 할 일을 비워 준다.
 *  같으면 한 묶음("판정 이유 · 확인할 것")으로 합쳐 두 번 보이지 않게 한다. 백엔드가 다르게 주면 지금처럼 두 묶음으로 나눈다 */
export function reasonGroups(report: JudgmentReport): { title: string; reasons: ReasonItem[]; conditions: ReasonItem[]; merged: boolean } {
  const conditions = report.conditions ?? []
  const merged = conditions.length > 0 && JSON.stringify(conditions) === JSON.stringify(report.verdict_reasons)
  return { title: merged ? '판정 이유 · 확인할 것' : '판정 이유', reasons: report.verdict_reasons, conditions: merged ? [] : conditions, merged }
}

/** LLM 을 부르지 못했거나(로그인 만료 등으로 미실행) 거절된 작업. 있으면 그 부분은 LLM 없이 정해져 판정이 불완전하다.
 *  백엔드는 로그인이 끊기면 남은 LLM 요청을 보내지 않고 pending 에 남긴다(back/README.md 준비 2) */
export function llmGaps(report: JudgmentReport): { pending: string[]; refused: string[]; count: number } {
  const pending = report.llm?.pending ?? []
  const refused = report.llm?.refused ?? []
  return { pending, refused, count: pending.length + refused.length }
}

/** 기초 정리가 분석 직전에 자동으로 돌았다는 알림의 머리말. 이것만 경고가 아니다(back/bidkit/workflows.py refresh_environment 의 문구) */
const REFRESHED = '분석 전에 환경세팅을 자동으로 갱신함'

/** 판정을 믿기 전에 확인할 것. 백엔드가 보고서에 남긴 문제(problems)와 기초 정리 메모(environment_notes)를 나눈다.
 *  noCompany: 회사 자료 기초 정리 없이 분석됨(environment_built_at 이 비어 있음). 회사 자료와 비교하지 못한 판정이라 쓸 수 없다.
 *  warnings: 판정 근거가 빈약할 수 있는 것(공고문으로 볼 문서 없음, 기초 정리 갱신 실패 등). notes: 단순 알림(자동 갱신함) */
export function reportChecks(report: JudgmentReport): { noCompany: boolean; warnings: string[]; notes: string[] } {
  const env = report.environment_notes ?? []
  const noCompany = !report.environment_built_at
  return {
    noCompany,
    // 회사 자료 없이 분석됐으면 기초 정리 메모("갱신하지 못해 저장된 카드로 분석함")는 같은 말을 되풀이하므로 뺀다
    warnings: [...(report.problems ?? []), ...(noCompany ? [] : env.filter((n) => !n.startsWith(REFRESHED)))].map(aiText),
    notes: env.filter((n) => n.startsWith(REFRESHED)).map(aiText),
  }
}
