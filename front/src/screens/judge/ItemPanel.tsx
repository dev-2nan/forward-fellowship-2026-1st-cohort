import { CircleAlert, CircleHelp, MessageSquareText, Minus, Plus, type LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { aiText } from '../../app/format'
import { cardDifferences, cardLabel, cardSources, decidedBy, evalFields, evalPoints, formatDifferences, isTopicReason, sourceRef, STATUS_MARK, TOPIC_MARK, VERDICT_MARK } from '../../app/judgment'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { NumText } from '../../components/ui/NumText'
import { SourceChip } from '../../components/ui/SourceChip'
import { StateText } from '../../components/ui/StateText'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { VerdictReason, VerdictSummary } from '../../components/VerdictSummary'
import type { EvaluationItem, Evidence, JudgmentReport, QualitativeRating, ReasonItem, RequirementResult, UsefulCard } from '../../data/back/types'
import { MyRating } from './MyRating'

/** 근거 칸 틀: 제목 줄 + 스크롤하는 몸 + (있으면) 아래 줄. DESIGN.md 근거 칸 */
function Panel({ label, title, right, children, foot }: { label: string; title: ReactNode; right?: ReactNode; children: ReactNode; foot?: ReactNode }) {
  return (
    <section aria-label={label} className="flex min-h-0 flex-col border border-rule bg-sheet">
      <header className="flex items-start justify-between gap-3 border-b border-rule px-5 py-3">
        <h2 className="min-w-0 text-headline leading-snug font-bold text-ink">{title}</h2>
        {right}
      </header>
      {/* relative: 안쪽 sr-only 요소가 스크롤 상자를 벗어나지 않게 */}
      <div className="relative min-h-0 flex-1 overflow-y-auto">{children}</div>
      {foot && <footer className="border-t border-rule px-5 py-2.5 text-caption text-ink-3">{foot}</footer>}
    </section>
  )
}

function Cell({ label, children, field = false }: { label: string; children: ReactNode; field?: boolean }) {
  return (
    <div className={`border-b border-rule px-5 py-2.5 last:border-b-0 ${field ? 'bg-field' : ''}`}>
      <FieldLabel tone="dim">{label}</FieldLabel>
      <div className="mt-1">{children}</div>
    </div>
  )
}

const Text = ({ children }: { children: string }) => (
  <p className="text-body-sm leading-relaxed text-ink">
    <NumText text={children} mono={false} />
  </p>
)

/** 판정 요약(결론 탭 맨 위 "판정 요약 전체 보기" 줄) */
export function SummaryPanel({ report }: { report: JudgmentReport }) {
  const v = VERDICT_MARK[report.verdict]
  const topicInReasons = report.verdict_reasons.some(isTopicReason)
  const fit = report.topic?.fit
  return (
    <Panel label="판정 요약" title="판정 요약" right={<StatusBadge tone={v.tone} icon={v.icon} label={report.verdict} />} foot="자동 판정은 참고 의견입니다. 최종 판정은 아래에서 사람이 고릅니다.">
      {!topicInReasons && fit && (
        <Cell label="사업 영역" field>
          <StatusBadge tone={TOPIC_MARK[fit].tone} icon={TOPIC_MARK[fit].icon} label={fit} size="sm" />
          {report.topic?.reason && <div className="mt-1"><Text>{aiText(report.topic.reason)}</Text></div>}
        </Cell>
      )}
      <div className="px-5 py-2.5">
        <VerdictSummary report={report} />
      </div>
      {report.judgment_memo && (
        <Cell label="판단 기준 메모 · 팀 설정" field>
          <Text>{report.judgment_memo}</Text>
          <p className="mt-1 text-caption text-ink-3">AI가 이 메모를 참고해 판정했어요.</p>
        </Cell>
      )}
    </Panel>
  )
}

/** 회사 근거 카드 하나. 보고서에 내용이 없으면 ID 와 그 사실만 */
/** 결론 탭에서 요구 번호가 없는 이유 줄(사업 영역 · 유사 실적 등)을 골랐을 때: 그 이유 하나 */
export function ReasonPanel({ report, item, group, n }: { report: JudgmentReport; item: ReasonItem; group: string; n: number }) {
  const v = VERDICT_MARK[report.verdict]
  return (
    <Panel label={`${group} ${n}`} title={item.rule} right={<StatusBadge tone={v.tone} icon={v.icon} label={report.verdict} />} foot={`자동 판정의 ${group} 가운데 ${n}번째입니다. 전체는 맨 위 "판정 요약 전체 보기"를 누르면 봅니다.`}>
      <div className="px-5 py-2.5">
        <FieldLabel tone="dim">{group}</FieldLabel>
        <ol className="mt-1">
          <VerdictReason n={n} report={report} item={item} />
        </ol>
      </div>
    </Panel>
  )
}

function Card({ id, card }: { id: string; card?: UsefulCard }) {
  if (!card)
    return (
      <li className="border-b border-rule py-2 last:border-b-0">
        <span className="font-mono text-caption text-ink-2">{id}</span>
        <span className="ml-2 text-caption text-ink-3">카드 상세 내용 없음</span>
      </li>
    )
  const diffs = cardDifferences(card)
  return (
    <li className="border-b border-rule py-2 last:border-b-0">
      <div className="flex items-start justify-between gap-2">
        <span className="text-body-sm leading-snug font-semibold text-ink">{cardLabel(card)}</span>
        <span className="shrink-0 text-caption text-ink-3">{card.origin || card.category}</span>
      </div>
      {diffs.length > 0 && (
        <p className="mt-1 flex flex-wrap items-center gap-1.5 text-caption leading-relaxed text-ink-2">
          <CircleAlert aria-hidden size={13} strokeWidth={2.25} className="shrink-0 text-check" />
          <StateText tone="check">다른 자료와 값 차이</StateText>
          <span>{formatDifferences(diffs)}</span>
        </p>
      )}
      <div className="mt-1.5 flex flex-wrap gap-1.5">
        {cardSources(card).slice(0, 2).map((s, i) => (
          <SourceChip key={i} source={sourceRef(s)} inert />
        ))}
      </div>
    </li>
  )
}

function Cards({ ids, cards }: { ids: string[]; cards: Map<string, UsefulCard> }) {
  if (ids.length === 0) return <p className="text-body-sm text-ink-3">근거로 이은 회사 카드가 없습니다.</p>
  return <ul>{ids.map((id) => <Card key={id} id={id} card={cards.get(id)} />)}</ul>
}

/** 공고 원문 위치: 항목 자체 notice_sources 를 우선 쓰고, 예전 보고서는 판정 이유에서 찾아 보완한다 */
function NoticeSources({ direct, report, number }: { direct?: Evidence[]; report?: JudgmentReport; number?: string }) {
  const fallback =
    report && number
      ? [...report.verdict_reasons, ...(report.conditions ?? [])].find((x) => x.subject?.startsWith(`${number} `))?.notice_sources ?? []
      : []
  const sources = (direct ?? []).length > 0 ? direct! : fallback
  return (
    <div className="mt-2 flex flex-wrap gap-1.5">
      {sources.length > 0 ? sources.map((s, i) => <SourceChip key={i} source={sourceRef(s)} inert />) : <SourceChip inert emptyLabel="원문 위치 없음" />}
    </div>
  )
}

export function RequirementPanel({ report, item, cards }: { report: JudgmentReport; item: RequirementResult; cards: Map<string, UsefulCard> }) {
  const m = STATUS_MARK[item.status]
  return (
    <Panel
      label={`${item.number} 근거`}
      title={
        <>
          <span className="mr-2 font-mono text-title font-semibold text-track-ink">{item.number}</span>
          {item.category}
        </>
      }
      right={<StatusBadge tone={m.tone} icon={m.icon} label={item.status} />}
    >
      {/* 한 줄로 쌓는다: 백엔드 파일 이름(공고명 포함)이 길어 두 칸으로 나누면 출처 칩이 칸을 넘는다(파일명은 자르지 않는다) */}
      <Cell label="공고 요구 (원문 전체)">
        <blockquote className="text-body leading-relaxed text-ink">“{item.text}”</blockquote>
        <NoticeSources direct={item.notice_sources} report={report} number={item.number} />
      </Cell>
      <Cell label={`판정 이유 · ${decidedBy(item.decided_by) || '코드'} 판정`} field>
        {item.reason ? <Text>{aiText(item.reason)}</Text> : <p className="text-body-sm text-ink-3">이유 없음 (코드가 해당 없음으로 정한 항목)</p>}
      </Cell>
      <Cell label={`회사 근거 ${(item.card_ids ?? []).length}`}>
        <Cards ids={item.card_ids ?? []} cards={cards} />
      </Cell>
    </Panel>
  )
}

function Lines({ label, icon: Icon, items }: { label: string; icon: LucideIcon; items?: string[] }) {
  const list = items ?? []
  if (list.length === 0)
    return (
      <div className="flex items-center justify-between border-b border-rule px-5 py-2 last:border-b-0">
        <div className="flex items-center gap-1.5">
          <Icon aria-hidden size={13} strokeWidth={2} className="shrink-0 text-ink-3" />
          <FieldLabel tone="dim" inline>
            {label} <span className="font-mono">0</span>
          </FieldLabel>
        </div>
        <span className="text-caption text-ink-3">없음</span>
      </div>
    )
  return (
    <div className="border-b border-rule px-5 py-3 last:border-b-0">
      <div className="flex items-center gap-1.5">
        <Icon aria-hidden size={13} strokeWidth={2.25} className="shrink-0 text-ink-3" />
        <FieldLabel tone="dim" inline>
          {label} <span className="font-mono">{list.length}</span>
        </FieldLabel>
      </div>
      <ul className="mt-2 flex flex-col gap-2">
        {list.map((x, i) => (
          <li key={i} className="grid grid-cols-[10px_minmax(0,1fr)] gap-x-2 text-body-sm leading-relaxed text-ink">
            <span aria-hidden className="select-none text-ink-3">
              ·
            </span>
            <span>
              <NumText text={x} mono={false} />
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}

export function EvaluationPanel({ item, cards, rating, onRating, saving }: { item: EvaluationItem; cards: Map<string, UsefulCard>; rating?: QualitativeRating; onRating: (r: QualitativeRating) => void; saving?: boolean }) {
  const points = evalPoints(item)
  const fields = evalFields(item.text)
  return (
    <Panel
      label={`${item.number} 근거`}
      title={
        <>
          <span className="mr-2 font-mono text-title font-semibold text-track-ink">{item.number}</span>
          {item.type} 평가
        </>
      }
      right={points && <span className="font-mono text-body font-semibold whitespace-nowrap text-ink-2">{points}</span>}
    >
      <Cell label="평가 기준 (원문)">
        {fields.length > 0 ? (
          <dl className="flex flex-col">
            {fields.map((f, i) => (
              <div key={i} className="grid grid-cols-[96px_minmax(0,1fr)] items-baseline gap-x-3 border-b border-rule py-1.5 first:pt-0 last:border-b-0 last:pb-0">
                <dt>
                  <FieldLabel tone="dim" inline>
                    {f.label}
                  </FieldLabel>
                </dt>
                <dd className={`min-w-0 text-body-sm leading-relaxed text-ink ${f.label.includes('평가항목') ? 'font-semibold' : ''}`}>
                  <NumText text={f.value} mono={false} />
                </dd>
              </div>
            ))}
          </dl>
        ) : (
          <blockquote className="text-body leading-relaxed text-ink">“{item.text}”</blockquote>
        )}
        <NoticeSources direct={item.notice_sources} />
      </Cell>
      <Cell label={`AI 의견 · 종류는 ${decidedBy(item.type_decided_by) || '코드'}가 정함`} field>
        {item.reason ? <Text>{aiText(item.reason)}</Text> : <p className="text-body-sm text-ink-3">의견 없음</p>}
      </Cell>
      {item.type === '정성' && (
        <div className="border-b border-rule">
          <Lines label="강점" icon={Plus} items={item.strengths} />
          <Lines label="부족한 점" icon={Minus} items={item.gaps} />
          <Lines label="확인할 질문" icon={CircleHelp} items={item.questions} />
          <Lines label="지난 평가의견" icon={MessageSquareText} items={item.past_opinions} />
        </div>
      )}
      <Cell label={`근거 카드 ${(item.card_ids ?? []).length}`}>
        <Cards ids={item.card_ids ?? []} cards={cards} />
      </Cell>
      {item.type === '정성' && (
        <Cell label="최종 판정과 함께 저장" field>
          <MyRating value={rating} onChange={onRating} disabled={saving} />
        </Cell>
      )}
    </Panel>
  )
}
