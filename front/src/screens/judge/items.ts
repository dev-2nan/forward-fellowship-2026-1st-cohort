/* 4단계 왼쪽 판정 기록의 탭 · 묶음 · 줄. 판정 보고서(JudgmentReport)에서 화면 목록을 만든다.
   꼭 볼 것은 펼쳐 두고, 덜 중요한 것(제출 준비 · 해당 없음 · 가격 · 기타 · 안내)은 접어 둔다(개수는 묶음 머리에 보인다). */
import { type Mark, reasonTarget, STATUS_MARK } from '../../app/judgment'
import type { EvaluationItem, JudgmentReport, QualitativeRating, RequirementResult } from '../../data/back/types'

export type Tab = 'conclusion' | 'qualification' | 'evaluation' | 'other'

/** 오른쪽 근거 칸에 무엇을 보일지: 판정 요약, 요구 하나, 평가 항목 하나 */
export type Selected = { kind: 'summary' } | { kind: 'requirement'; item: RequirementResult } | { kind: 'evaluation'; item: EvaluationItem }

export type LogRow = {
  /** 고를 때 쓰는 키: 'summary' 또는 R번호 · E번호 */
  key: string
  number: string
  text: string
  sub?: string
  mark?: Mark
  markLabel?: string
  /** 도장 대신 오른쪽에 찍는 글자(평가 점수 등) */
  side?: string
}
export type LogGroup = { name: string; rows: LogRow[]; folded: boolean }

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
    { key: 'qualification' as Tab, label: `자격 요구 ${q.filter((x) => !LOW_STATUS.has(x.status)).length} /`, count: q.length },
    { key: 'evaluation' as Tab, label: `평가 항목 ${e.filter((x) => !LOW_EVAL.has(x.type)).length} /`, count: e.length },
    { key: 'other' as Tab, label: '기타 요구', count: others(r).length },
  ]
}

const reqRow = (x: RequirementResult): LogRow => ({ key: x.number, number: x.number, text: x.text, mark: STATUS_MARK[x.status], markLabel: x.status })

/** 정량은 예상 / 배점, 정성은 사람이 매긴 내 평가, 그 밖은 종류 */
export function evalSide(x: EvaluationItem, rating?: QualitativeRating) {
  if (x.type === '정량' && x.max_points != null) return `${x.expected_points ?? '-'} / ${x.max_points}점`
  if (x.type === '정성') return rating?.rating ? `내 평가 ${rating.rating}` : '내 평가 전'
  return x.type
}
/** 평가 기준 원문에서 "평가항목:" 부분만 줄 제목으로 */
export const evalTitle = (x: EvaluationItem) => x.text.split('평가항목: ')[1]?.split(' | ')[0] ?? x.text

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
    const rows: LogRow[] = [{ key: 'summary', number: '판정', text: `자동 판정 ${r.verdict} · 이유 ${r.verdict_reasons.length}개`, sub: r.topic?.fit ? `사업 영역 ${r.topic.fit}` : undefined }]
    for (const item of r.verdict_reasons) {
      const t = reasonTarget(r, item)
      rows.push({ key: t.requirement?.number ?? 'summary', number: t.requirement?.number ?? '영역', text: `${item.rule} · ${t.requirement?.text ?? t.explanation}`, mark: t.mark, markLabel: t.label })
    }
    const conditions = (r.conditions ?? []).map((item) => {
      const t = reasonTarget(r, item)
      return { key: t.requirement?.number ?? 'summary', number: t.requirement?.number ?? '영역', text: `${item.rule} · ${t.requirement?.text ?? t.explanation}`, mark: t.mark, markLabel: t.label }
    })
    return [{ name: '판정 이유', rows, folded: false }, ...(conditions.length ? [{ name: '조건부일 때 할 일', rows: conditions, folded: false }] : [])]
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

/** 키로 오른쪽에 보일 것을 찾는다 */
export function findSelected(r: JudgmentReport, key: string): Selected {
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
