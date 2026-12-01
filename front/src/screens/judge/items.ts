/* 4단계 왼쪽 판정 기록의 탭 · 묶음 · 줄. 판정 보고서(JudgmentReport)에서 화면 목록을 만든다.
   꼭 볼 것은 펼쳐 두고, 덜 중요한 것(제출 준비 · 해당 없음 · 가격 · 기타 · 안내)은 접어 둔다(개수는 묶음 머리에 보인다). */
import { evalSide, evalTitle, type Mark, reasonGroups, reasonTarget, STATUS_MARK } from '../../app/judgment'
import type { EvaluationItem, JudgmentReport, QualitativeRating, ReasonItem, RequirementResult } from '../../data/back/types'

export type Tab = 'conclusion' | 'qualification' | 'evaluation' | 'other'

/** 오른쪽 근거 칸에 무엇을 보일지: 판정 요약, 요구 하나, 평가 항목 하나, 요구 번호가 없는 판정 이유 하나(사업 영역 · 유사 실적 등) */
export type Selected =
  | { kind: 'summary' }
  | { kind: 'requirement'; item: RequirementResult }
  | { kind: 'evaluation'; item: EvaluationItem }
  | { kind: 'reason'; item: ReasonItem; group: string; n: number }

export type LogRow = {
  /** 고를 때 쓰는 키. 화면 안에서 줄마다 달라야 한다(같으면 두 줄이 함께 선택돼 보인다): 'summary', R번호 · E번호, 결론 탭의 이유 줄은 reason-0 · condition-0 */
  key: string
  number: string
  text: string
  sub?: string
  mark?: Mark
  markLabel?: string
  /** 도장 대신 오른쪽에 찍는 글자(평가 점수 등) */
  side?: string
}
/** bare: 묶음 머리 없이 줄만 그린다(결론 탭 맨 위 "판정 요약 전체 보기" 줄처럼 아래 묶음 전체를 아우르는 줄) */
export type LogGroup = { name: string; rows: LogRow[]; folded: boolean; bare?: boolean }

const LOW_STATUS = new Set(['제출 준비', '해당 없음'])
const LOW_EVAL = new Set(['가격', '기타', '안내'])
const qualification = (r: JudgmentReport) => r.requirements.filter((x) => x.kind === '자격')
const others = (r: JudgmentReport) => r.requirements.filter((x) => x.kind !== '자격')
const evals = (r: JudgmentReport) => r.evaluations ?? []

/** 탭 이름과 건수: 꼭 볼 것 / 전체 */
export function tabItems(r: JudgmentReport) {
  const q = qualification(r)
  const e = evals(r)
  return [
    { key: 'conclusion' as Tab, label: '결론', count: r.verdict_reasons.length },
    { key: 'qualification' as Tab, label: '자격 요구', part: q.filter((x) => !LOW_STATUS.has(x.status)).length, count: q.length },
    { key: 'evaluation' as Tab, label: '평가 항목', part: e.filter((x) => !LOW_EVAL.has(x.type)).length, count: e.length },
    { key: 'other' as Tab, label: '기타 요구', count: others(r).length },
  ]
}

const reqRow = (x: RequirementResult): LogRow => ({ key: x.number, number: x.number, text: x.text, mark: STATUS_MARK[x.status], markLabel: x.status })

/** 같은 분류끼리 묶는다. 미충족 · 확인 필요가 위로 오게 상태 순으로 */
function byCategory(items: RequirementResult[], folded: (x: RequirementResult) => boolean, suffix = ''): LogGroup[] {
  const order = ['미충족', '확인 필요', '충족·미증명', '충족·증명', '제출 준비', '해당 없음']
  const groups = new Map<string, RequirementResult[]>()
  for (const x of [...items].sort((a, b) => order.indexOf(a.status) - order.indexOf(b.status))) {
    const name = folded(x) ? `${x.category} · ${x.status}` : x.category + suffix
    groups.set(name, [...(groups.get(name) ?? []), x])
  }
  return [...groups].map(([name, xs]) => ({ name, rows: xs.map(reqRow), folded: folded(xs[0]) }))
}

export function groupsFor(r: JudgmentReport, tab: Tab, ratings: Record<string, QualitativeRating>): LogGroup[] {
  if (tab === 'conclusion') {
    // "전체" 줄은 판정 이유와 조건부일 때 할 일을 모두 보여 주므로, 어느 묶음에도 넣지 않고 맨 위에 따로 둔다.
    // 자동 판정 결과는 바로 위 판정 띠에 크게 있으므로 여기서는 무엇을 모아 보는 줄인지만 적는다
    const g = reasonGroups(r)
    const todo = g.conditions.length ? ` · 조건부일 때 할 일 ${g.conditions.length}개` : ''
    const summary: LogRow = { key: 'summary', number: '', text: '판정 요약 전체 보기', sub: `${g.title} ${g.reasons.length}개${todo}` }
    // 같은 요구가 판정 이유와 조건부일 때 할 일에 함께 나올 수 있으므로, 키는 요구 번호가 아니라 묶음과 순서로 붙인다
    const reasonRow = (item: ReasonItem, key: string): LogRow => {
      const t = reasonTarget(r, item)
      // 결론 탭에는 번호 칸이 없다(이유 대부분은 요구 번호가 없다). 요구에서 나온 이유만 그 요구 번호(백엔드 값)를 글자 안에 둔다
      const target = t.requirement ? `${t.requirement.number} ${t.requirement.text}` : t.explanation
      return { key, number: '', text: `${item.rule} · ${target}`, mark: t.mark, markLabel: t.label }
    }
    const reasons = g.reasons.map((item, i) => reasonRow(item, `${REASON_KEY}${i}`))
    const conditions = g.conditions.map((item, i) => reasonRow(item, `${CONDITION_KEY}${i}`))
    return [
      { name: '전체', rows: [summary], folded: false, bare: true },
      { name: g.title, rows: reasons, folded: false },
      ...(conditions.length ? [{ name: '조건부일 때 할 일', rows: conditions, folded: false }] : []),
    ]
  }
  if (tab === 'qualification') return byCategory(qualification(r), (x) => LOW_STATUS.has(x.status))
  if (tab === 'other') return byCategory(others(r), () => false)
  const order = ['정량', '정성', '가격', '기타', '안내']
  return order
    .map((type) => {
      const xs = evals(r).filter((x) => x.type === type)
      const sum = type === '정량' && r.quantitative_max ? ` · 예상 ${r.quantitative_expected ?? 0} / ${r.quantitative_max}점` : ''
      return { name: type + sum, rows: xs.map((x) => ({ key: x.number, number: x.number, text: evalTitle(x), side: evalSide(x, ratings[x.number]) })), folded: LOW_EVAL.has(type) }
    })
    .filter((g) => g.rows.length > 0)
}

const REASON_KEY = 'reason-'
const CONDITION_KEY = 'condition-'

/** 키로 오른쪽에 보일 것을 찾는다. 결론 탭의 이유 줄은 요구가 있으면 그 요구를, 없으면 그 이유 하나를 보인다 */
export function findSelected(r: JudgmentReport, key: string): Selected {
  const g = reasonGroups(r)
  for (const [prefix, group, items] of [
    [REASON_KEY, g.title, g.reasons],
    [CONDITION_KEY, '조건부일 때 할 일', g.conditions],
  ] as const) {
    if (!key.startsWith(prefix)) continue
    const n = Number(key.slice(prefix.length))
    const item = items[n]
    if (!item) return { kind: 'summary' }
    const requirement = reasonTarget(r, item).requirement
    return requirement ? { kind: 'requirement', item: requirement } : { kind: 'reason', item, group, n: n + 1 }
  }
  const req = r.requirements.find((x) => x.number === key)
  if (req) return { kind: 'requirement', item: req }
  const ev = evals(r).find((x) => x.number === key)
  if (ev) return { kind: 'evaluation', item: ev }
  return { kind: 'summary' }
}

/** 탭을 바꿨을 때 처음 고를 줄: 펼친 묶음의 첫 줄 */
export function firstKey(groups: LogGroup[]) {
  return groups.find((g) => !g.folded && g.rows.length > 0)?.rows[0]?.key ?? groups[0]?.rows[0]?.key ?? 'summary'
}
