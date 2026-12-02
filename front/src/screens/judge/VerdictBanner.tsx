import { ChevronDown, ChevronUp, CircleMinus } from 'lucide-react'
import { type ReactNode, useState } from 'react'
import { aiText, took } from '../../app/format'
import { VERDICT_MARK } from '../../app/judgment'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { StatusBadge } from '../../components/ui/StatusBadge'
import type { JudgmentReport, Review } from '../../data/back/types'

type Props = {
  report: JudgmentReport
  /** 이미 저장한 최종 판정(마지막 검토). 없으면 "최종 판정 전" */
  last?: Review
  /** 걸린 시간 옆의 "다시 분석" 버튼(실제 기록일 때만) */
  again?: ReactNode
}

/** 4단계 맨 위 판정 띠. 아래 판정 기록·근거 칸이 넓게 보이도록 자동 판정, 판정 이유, 사람의 최종 판정, 걸린 시간과 다시 분석 버튼을
 *  운송장 칸 문법(라벨 붙은 칸 + 세로 괘선)의 얇은 한 줄로 압축해 둔다. 이유마다의 설명과 근거 출처는 아래 결론 탭에서 본다.
 *  걸린 시간은 백엔드 report.timing(단계별 시각으로 잰 값)을 그대로 쓰고, "단계별"을 펼치면 단계마다 걸린 시간을 보인다. */
export function VerdictBanner({ report, last, again }: Props) {
  const [open, setOpen] = useState(false)
  const timing = report.timing
  const stages = timing?.stages ?? []
  const mark = VERDICT_MARK[report.verdict]
  const rules = report.verdict_reasons.map((r) => r.rule)

  return (
    <section aria-label="판정 요약" className="col-span-2 border border-rule bg-sheet">
      <div className="grid grid-cols-[auto_minmax(0,1fr)_auto_auto] divide-x divide-rule">
        <div className="flex items-center gap-2.5 px-4 py-2">
          <FieldLabel inline className="whitespace-nowrap">
            자동 판정 · 참고 의견
          </FieldLabel>
          <StatusBadge size="md" tone={mark.tone} icon={mark.icon} label={report.verdict} />
        </div>
        <div className="flex min-w-0 items-center gap-2.5 px-4 py-2">
          <FieldLabel inline className="shrink-0 whitespace-nowrap">
            판정 이유 {rules.length}
          </FieldLabel>
          {rules.length > 0 ? (
            <ol className="flex min-w-0 flex-wrap items-center gap-x-3 gap-y-0.5">
              {rules.map((rule, i) => (
                <li key={i} className="text-body-sm font-semibold text-ink">
                  <span className="mr-1 font-mono text-caption text-ink-3">{i + 1}</span>
                  {rule}
                </li>
              ))}
            </ol>
          ) : (
            <p className="truncate text-body-sm text-ink-3">이유 없음 · 걸린 요구가 없어 {report.verdict}입니다.</p>
          )}
        </div>
        <div className="flex items-center gap-2 px-4 py-2">
          <FieldLabel inline className="whitespace-nowrap">
            최종 판정 · 사람
          </FieldLabel>
          {last ? (
            <>
              <StatusBadge size="sm" tone={VERDICT_MARK[last.final_verdict].tone} icon={VERDICT_MARK[last.final_verdict].icon} label={last.final_verdict} />
              <span className="whitespace-nowrap text-caption text-ink-2">
                {last.reviewer} · <span className="font-mono">{last.saved_at.slice(5, 16).replace('T', ' ')}</span>
              </span>
            </>
          ) : (
            <StatusBadge size="sm" tone="missing" icon={CircleMinus} label="최종 판정 전" />
          )}
        </div>
        <div className="flex items-center gap-2.5 px-4 py-2">
          <FieldLabel inline className="whitespace-nowrap">
            분석 시간
          </FieldLabel>
          {timing ? (
            <div className="flex items-center gap-1.5">
              <span className="whitespace-nowrap font-mono text-body font-semibold text-ink">{took(timing.seconds)}</span>
              {stages.length > 0 && (
                <button
                  type="button"
                  aria-expanded={open}
                  aria-controls="stage-times"
                  onClick={() => setOpen(!open)}
                  className="inline-flex items-center gap-0.5 whitespace-nowrap rounded-xs px-1 text-caption font-semibold text-ink-2 hover:bg-field hover:text-ink"
                >
                  단계별
                  {open ? <ChevronUp aria-hidden size={14} /> : <ChevronDown aria-hidden size={14} />}
                </button>
              )}
            </div>
          ) : (
            <span className="whitespace-nowrap text-body-sm text-ink-3">기록 없음</span>
          )}
          {again}
        </div>
      </div>
      {open && (
        <ol id="stage-times" aria-label="단계별 걸린 시간" className="flex flex-wrap gap-x-5 gap-y-1 border-t border-rule bg-field px-4 py-1.5">
          {stages.map((s, i) => (
            <li key={s.stage} className="text-caption text-ink-2">
              <span className="mr-1 font-mono text-ink-3">{i + 1}</span>
              {aiText(s.stage_name)} <span className="font-mono font-semibold text-ink">{took(s.seconds)}</span>
              {s.reused && <span className="ml-1 text-ink-3">저장된 결과</span>}
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}
