import { CircleAlert } from 'lucide-react'
import { type ReactNode, useState } from 'react'
import { aiText } from '../../app/format'
import { cardDifferences, cardLabel, cardSources, evalSide, evalTitle, formatDifferences, sourceRef, STATUS_MARK } from '../../app/judgment'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { NumText } from '../../components/ui/NumText'
import { SourceChip } from '../../components/ui/SourceChip'
import { StateText } from '../../components/ui/StateText'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { Tabs } from '../../components/ui/Tabs'
import type { EvaluationItem, JudgmentReport, QualitativeRating, RequirementResult, UsefulCard } from '../../data/back/types'

/** 보고서의 절 하나: 번호 · 제목 · 덧붙임 줄, 그 아래 본문. 화면과 인쇄가 같은 순서다 */
export function Section({ no, title, sub, children }: { no: number; title: string; sub?: ReactNode; children: ReactNode }) {
  return (
    <section aria-label={title} className="border border-rule bg-sheet">
      <header className="flex flex-wrap items-baseline gap-x-3 border-b border-rule px-5 py-3 print:break-after-avoid">
        <h2 className="text-headline font-bold text-ink">
          <span className="mr-2 font-mono text-title text-ink-3">{no}</span>
          {title}
        </h2>
        {sub && <span className="text-body-sm text-ink-3">{sub}</span>}
      </header>
      <div className="px-5 py-3">{children}</div>
    </section>
  )
}

const TH = 'border-b border-rule bg-field px-2 py-1.5 text-left text-caption font-medium text-ink-3'
const TD = 'border-b border-rule px-2 py-2 align-top text-body-sm leading-relaxed text-ink'

/** 2절: 자격 요구 중 걸린 것(미충족 · 확인 필요 · 충족·미증명) */
export function QualificationTable({ items }: { items: RequirementResult[] }) {
  if (items.length === 0) return <p className="text-body-sm text-ink-3">걸린 자격 요구가 없습니다.</p>
  return (
    <table className="w-full table-fixed border-collapse">
      <colgroup>
        <col className="w-14" />
        <col />
        <col className="w-28" />
        <col className="w-[38%]" />
      </colgroup>
      <thead>
        <tr>
          <th className={TH}>번호</th>
          <th className={TH}>요구</th>
          <th className={TH}>상태</th>
          <th className={TH}>이유</th>
        </tr>
      </thead>
      <tbody>
        {items.map((x) => (
          <tr key={x.number} className="print:break-inside-avoid">
            <td className={`${TD} font-mono font-semibold text-ink-2`}>{x.number}</td>
            <td className={TD}>{x.text}</td>
            <td className={TD}>
              <StatusBadge tone={STATUS_MARK[x.status].tone} icon={STATUS_MARK[x.status].icon} label={x.status} size="sm" />
            </td>
            <td className={TD}>{x.reason ? aiText(x.reason) : <span className="text-ink-3">이유 없음</span>}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

/** 3절: 정량은 표(예상 / 배점), 정성은 항목마다 강점 · 부족한 점 · 질문과 사람의 내 평가 */
export function EvaluationSection({ report, ratings }: { report: JudgmentReport; ratings: Record<string, QualitativeRating> }) {
  const evals = report.evaluations ?? []
  const quant = evals.filter((x) => x.type === '정량')
  const qual = evals.filter((x) => x.type === '정성')
  return (
    <>
      <FieldLabel tone="dim" className="print:break-after-avoid">정량 {quant.length}</FieldLabel>
      <table className="mt-1 w-full table-fixed border-collapse">
        <colgroup>
          <col className="w-14" />
          <col />
          <col className="w-28" />
          <col className="w-[44%]" />
        </colgroup>
        <thead>
          <tr>
            <th className={TH}>번호</th>
            <th className={TH}>항목</th>
            <th className={TH}>예상 / 배점</th>
            <th className={TH}>이유</th>
          </tr>
        </thead>
        <tbody>
          {quant.map((x) => (
            <tr key={x.number} className="print:break-inside-avoid">
              <td className={`${TD} font-mono font-semibold text-ink-2`}>{x.number}</td>
              <td className={TD}>{evalTitle(x)}</td>
              <td className={`${TD} font-semibold`}>
                <NumText text={evalSide(x)} mono={false} />
              </td>
              <td className={TD}>{x.reason ? aiText(x.reason) : ''}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <FieldLabel tone="dim" className="mt-4 print:break-after-avoid">
        정성 {qual.length}
      </FieldLabel>
      <ul className="mt-1">
        {qual.map((x) => (
          <Qualitative key={x.number} item={x} rating={ratings[x.number]} />
        ))}
      </ul>
    </>
  )
}

function Qualitative({ item, rating }: { item: EvaluationItem; rating?: QualitativeRating }) {
  const line = (label: string, xs?: string[]) =>
    (xs ?? []).length > 0 && (
      <p className="grid grid-cols-[72px_minmax(0,1fr)] text-body-sm leading-relaxed">
        <span className="text-ink-3">{label}</span>
        <span className="text-ink">{xs!.join(' / ')}</span>
      </p>
    )
  return (
    <li className="border-b border-rule py-2.5 last:border-b-0 print:break-inside-avoid">
      <div className="flex items-baseline gap-2">
        <span className="font-mono text-body-sm font-semibold text-ink-2">{item.number}</span>
        <span className="text-body font-semibold text-ink">{evalTitle(item)}</span>
        <span className="ml-auto text-caption whitespace-nowrap text-ink-2">
          내 평가 <span className="font-semibold text-ink">{rating?.rating ?? '내 평가 전'}</span>
        </span>
      </div>
      <div className="mt-1 flex flex-col gap-0.5">
        {line('강점', item.strengths)}
        {line('부족한 점', item.gaps)}
        {line('확인할 질문', item.questions)}
        {rating?.memo && line('내 메모', [rating.memo])}
      </div>
    </li>
  )
}

/** 4절: 제출 준비 체크리스트. 분류별로 묶고, 화면에서는 처음 몇 줄만(모두 보기), 인쇄에서는 전부 */
export function SubmitSection({ items }: { items: RequirementResult[] }) {
  const [all, setAll] = useState(false)
  const SHOW = 8
  const groups = [...new Set(items.map((x) => x.category))].map((c) => ({ c, xs: items.filter((x) => x.category === c) }))
  let shown = 0
  return (
    <>
      {groups.map(({ c, xs }) => (
        <div key={c} className="mb-3 last:mb-0">
          <FieldLabel tone="dim" className="print:break-after-avoid">
            {c} {xs.length}
          </FieldLabel>
          <ul className="mt-1">
            {xs.map((x) => {
              const hide = !all && shown++ >= SHOW
              return (
                <li key={x.number} className={`flex gap-2 border-b border-rule py-1.5 text-body-sm leading-relaxed text-ink last:border-b-0 print:break-inside-avoid ${hide ? 'hidden print:flex' : ''}`}>
                  <span aria-hidden className="mt-1 size-3 shrink-0 rounded-xs border border-control" />
                  <span className="font-mono font-semibold text-ink-2">{x.number}</span>
                  <span className="min-w-0">{x.text}</span>
                </li>
              )
            })}
          </ul>
        </div>
      ))}
      {items.length > SHOW && (
        <button type="button" onClick={() => setAll(!all)} className="mt-1 text-caption font-semibold text-ink-2 underline underline-offset-2 hover:text-ink print:hidden">
          {all ? `처음 ${SHOW}개만 보기` : `모두 보기 (${items.length - SHOW}개 더)`}
        </button>
      )}
    </>
  )
}

/** 5절: 활용 정보. 화면은 백엔드 5분류 탭, 인쇄는 다섯 분류를 차례로 */
export function UsefulSection({ useful }: { useful: Record<string, UsefulCard[]> }) {
  const keys = Object.keys(useful)
  const [tab, setTab] = useState(keys[0] ?? '')
  if (keys.length === 0) return <p className="text-body-sm text-ink-3">이 공고에 연결된 회사 근거 자료가 없습니다.</p>
  return (
    <>
      <Tabs label="활용 정보 분류" className="print:hidden" value={tab} onChange={setTab} items={keys.map((k) => ({ key: k, label: k, count: useful[k].length }))} />
      {keys.map((k) => (
        <div key={k} className={tab === k ? 'mt-2' : 'mt-2 hidden print:block'}>
          <FieldLabel tone="dim" className="hidden print:block print:break-after-avoid">
            {k} {useful[k].length}
          </FieldLabel>
          {useful[k].length === 0 ? (
            <p className="py-2 text-body-sm text-ink-3">없음</p>
          ) : (
            <ul>
              {useful[k].map((c) => {
                const diffs = cardDifferences(c)
                return (
                  <li key={c.card_id} className="border-b border-rule py-2.5 last:border-b-0 print:break-inside-avoid">
                    <div className="flex items-start justify-between gap-3">
                      <span className="text-body-sm leading-snug font-semibold text-ink">{cardLabel(c)}</span>
                      <span className="shrink-0 text-caption text-ink-3">{c.origin}</span>
                    </div>
                    {(c.reasons ?? []).length > 0 && (
                      <p className="mt-1 text-caption leading-relaxed text-ink-2">
                        <span className="text-ink-3">고른 이유: </span>
                        {aiText(c.reasons!.join(' · '))}
                      </p>
                    )}
                    {diffs.length > 0 && (
                      <p className="mt-1 flex flex-wrap items-center gap-1.5 text-caption leading-relaxed text-ink-2">
                        <CircleAlert aria-hidden size={13} strokeWidth={2.25} className="shrink-0 text-check" />
                        <StateText tone="check">다른 자료와 값 차이</StateText>
                        <span>
                          <NumText text={formatDifferences(c)} mono={false} />
                        </span>
                      </p>
                    )}
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      {cardSources(c).slice(0, 2).map((s, i) => (
                        <SourceChip key={i} source={sourceRef(s)} inert />
                      ))}
                    </div>
                  </li>
                )
              })}
            </ul>
          )}
        </div>
      ))}
    </>
  )
}
