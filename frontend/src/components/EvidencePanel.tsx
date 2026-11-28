import { FileText } from 'lucide-react'
import type { ReactNode } from 'react'
import { JUDGED_AT, type Evidence, type Requirement } from '../data/notice'
import { SourceChip } from './SourceChip'
import { StatusBadge } from './StatusBadge'

const EVIDENCE_TAG: Record<Evidence['state'], { label: string; className: string }> = {
  accepted: { label: '증빙 있음', className: 'text-ok' },
  conflict: { label: '값 충돌', className: 'text-check' },
  reference: { label: '참고용', className: 'text-ink-2' },
  none: { label: '자료 없음', className: 'text-missing' },
}

/** 날짜와 기간이 하이픈에서 줄바꿈되지 않게 묶는다. */
const DATE = /(\d{4}-\d{2}(?:-\d{2})?(?: ~ \d{4}-\d{2}(?:-\d{2})?)?)/g
function keepDates(text: string): ReactNode[] {
  return text.split(DATE).map((part, i) =>
    i % 2 === 1 ? (
      <span key={i} className="whitespace-nowrap">
        {part}
      </span>
    ) : (
      part
    ),
  )
}

function Label({ children }: { children: ReactNode }) {
  return <div className="text-[11px] font-medium text-ink-3">{children}</div>
}

type Props = { req: Requirement }

/** 에이전트 판정의 근거와 출처. 가운데 축을 기준으로 왼쪽엔 공고 요구·판정 이유·처리 이력, 오른쪽엔 회사 근거. */
export function EvidencePanel({ req }: Props) {
  return (
    <section aria-label={`${req.id} 근거`} className="flex min-h-0 flex-col border border-rule bg-sheet">
      <header className="flex items-start justify-between gap-3 border-b border-rule px-5 py-3">
        <h2 className="min-w-0 text-[17px] leading-snug font-bold text-balance text-ink">
          <span className="mr-2 font-mono text-[15px] font-semibold text-track-ink">{req.id}</span>
          {req.title}
        </h2>
        <StatusBadge verdict={req.verdict} />
      </header>

      <div className="grid min-h-0 flex-1 grid-cols-2 overflow-y-auto">
        {/* 왼쪽 칸: 공고 요구 → 판정 이유 → 처리 이력 */}
        <div className="flex min-w-0 flex-col border-r border-rule">
          <div className="border-b border-rule px-5 py-2.5">
            <Label>공고 요구</Label>
            <blockquote className="mt-1 text-sm leading-relaxed text-ink">“{req.quote}”</blockquote>
            <div className="mt-1.5">
              <SourceChip source={req.source} />
            </div>
          </div>
          <div className="border-b border-rule bg-field px-5 py-2">
            <Label>판정 이유</Label>
            <p className="mt-1 text-[13px] leading-relaxed text-ink">{keepDates(req.reason)}</p>
          </div>
          <div className="px-5 py-2">
            <Label>처리 이력 · <span className="font-mono">10-28</span></Label>
            <table className="mt-1 w-full table-fixed text-left text-xs">
              <colgroup>
                <col className="w-12" />
                <col />
              </colgroup>
              <thead className="sr-only">
                <tr>
                  <th>일시</th>
                  <th>처리</th>
                </tr>
              </thead>
              <tbody>
                {req.history.map((h, i) => (
                  <tr key={i} className="border-b border-rule last:border-b-0">
                    <td className="py-[3px] pr-2 align-baseline font-mono whitespace-nowrap text-ink-3">{h.time}</td>
                    <td className={`py-[3px] align-baseline leading-snug ${i === req.history.length - 1 ? 'font-semibold text-ink' : 'text-ink'}`}>
                      {h.action}
                      {h.where && <span className="ml-1.5 text-[11px] font-normal text-ink-3">{h.where}</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* 오른쪽 칸: 회사 근거 */}
        <div className="min-w-0 px-5 py-3.5">
          <Label>회사 근거</Label>
          <ul className="mt-1.5 flex flex-col gap-3">
            {req.evidence.map((ev) => {
              const tag = EVIDENCE_TAG[ev.state]
              return (
                <li key={ev.title} className="min-w-0 border-b border-rule pb-3 last:border-b-0 last:pb-0">
                  <div className="flex items-start justify-between gap-2">
                    <span className="text-[13px] leading-snug font-semibold text-ink">{ev.title}</span>
                    <span className={`shrink-0 text-xs font-semibold ${tag.className}`}>{tag.label}</span>
                  </div>
                  {ev.value && <div className="mt-0.5 font-mono text-[15px] font-semibold text-ink">{ev.value}</div>}
                  <p className="mt-0.5 text-[13px] leading-relaxed text-ink-2">{keepDates(ev.detail)}</p>
                  <div className="mt-1.5">
                    <SourceChip source={ev.source} />
                  </div>
                </li>
              )
            })}
          </ul>
        </div>
      </div>

      <footer className="flex items-center gap-3 border-t border-rule px-5 py-2.5">
        <button
          type="button"
          className="inline-flex h-9 items-center gap-1.5 rounded-sm border border-rule-strong bg-sheet px-3 text-sm font-semibold text-ink hover:bg-field"
        >
          <FileText aria-hidden size={16} />
          원문 열기
        </button>
        <span className="flex-1" />
        <span className="text-xs text-ink-3">
          에이전트 판정 <span className="font-mono">{JUDGED_AT}</span> · 근거 {req.evidence.length}건
        </span>
      </footer>
    </section>
  )
}
