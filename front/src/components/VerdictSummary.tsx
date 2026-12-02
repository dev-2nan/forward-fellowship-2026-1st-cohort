import { reasonGroups, reasonTarget, sourceRef } from '../app/judgment'
import type { JudgmentReport, ReasonItem } from '../data/back/types'
import { FieldLabel } from './ui/FieldLabel'
import { SourceChip } from './ui/SourceChip'
import { StatusBadge } from './ui/StatusBadge'

type Props = {
  report: JudgmentReport
  /** 한 출처 줄에 보일 칩 수. 4단계 근거 칸은 3, 보고서는 1 */
  maxSources?: number
}

/** 판정 요약: 자동 판정을 만든 이유들과, 조건부일 때 할 일. 이유마다 규칙 · 도장(요구 상태나 사업 영역) · 판정 주체 · 대상 · 설명,
 *  그리고 공고 원문 위치와 회사 근거 출처를 칩으로 붙인다. 4단계 결론 칸과 5단계 보고서 1절이 같이 쓴다. */
export function VerdictSummary({ report, maxSources = 3 }: Props) {
  // 백엔드가 두 칸에 같은 목록을 주면 한 묶음으로 합친다(app/judgment.ts reasonGroups)
  const { title, reasons, conditions, merged } = reasonGroups(report)
  return (
    <div className="flex flex-col print:block">
      <FieldLabel tone="dim" className="print:break-after-avoid">
        {title} {reasons.length}
      </FieldLabel>
      <ol className="mt-1">
        {reasons.map((item, i) => (
          <VerdictReason key={i} n={i + 1} report={report} item={item} maxSources={maxSources} />
        ))}
      </ol>
      {!merged && (
        <>
          <FieldLabel tone="dim" className="mt-3 print:break-after-avoid">
            조건부일 때 할 일 {conditions.length}
          </FieldLabel>
          {conditions.length > 0 ? (
            <ol className="mt-1">
              {conditions.map((item, i) => (
                <VerdictReason key={i} n={i + 1} report={report} item={item} maxSources={maxSources} />
              ))}
            </ol>
          ) : (
            <p className="mt-1 text-body-sm text-ink-3">없음 · 자동 판정이 {report.verdict}입니다.</p>
          )}
        </>
      )}
    </div>
  )
}

/** 판정 이유 하나: 규칙 · 도장 · 판정 주체 · 대상 · 설명 · 출처. 판정 요약 목록과 4단계의 이유 하나 칸(ReasonPanel)이 같이 쓴다 */
export function VerdictReason({ n, report, item, maxSources = 3 }: { n: number; report: JudgmentReport; item: ReasonItem; maxSources?: number }) {
  const t = reasonTarget(report, item)
  const notice = (item.notice_sources ?? []).slice(0, maxSources)
  const company = (item.company_sources ?? []).slice(0, maxSources)
  return (
    <li className="border-b border-rule py-2.5 last:border-b-0 print:break-inside-avoid">
      <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
        <span className="font-mono text-caption font-semibold text-ink-3">{n}</span>
        <span className="text-body font-semibold text-ink">{item.rule}</span>
        {t.mark && t.label && <StatusBadge tone={t.mark.tone} icon={t.mark.icon} label={t.label} size="sm" />}
        {t.decidedBy && <span className="ml-auto text-label text-ink-3">{t.decidedBy} 판정</span>}
      </div>
      {item.subject && <p className="mt-1 line-clamp-2 text-body-sm text-ink-2">{item.subject}</p>}
      {t.explanation && <p className="mt-1 text-body-sm leading-relaxed text-ink">{t.explanation}</p>}
      <Sources label="공고" refs={notice.map(sourceRef)} empty="원문 위치 없음" />
      <Sources label="회사" refs={company.map(sourceRef)} empty="회사 근거 없음" />
    </li>
  )
}

function Sources({ label, refs, empty }: { label: string; refs: ReturnType<typeof sourceRef>[]; empty: string }) {
  return (
    <div className="mt-2 min-w-0">
      <FieldLabel tone="dim" className="print:break-after-avoid">
        {label}
      </FieldLabel>
      <div className="mt-1 flex min-w-0 flex-wrap items-center gap-1.5">
        {refs.length > 0 ? refs.map((r, i) => <SourceChip key={i} source={r} inert />) : <SourceChip inert emptyLabel={empty} />}
      </div>
    </div>
  )
}
