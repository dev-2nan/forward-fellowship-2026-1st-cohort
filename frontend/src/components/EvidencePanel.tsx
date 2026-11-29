import { FileText } from 'lucide-react'
import type { ReactNode } from 'react'
import { JUDGED_AT, type Approval, type Evidence, type HistoryEvent, type Requirement } from '../data/notice'
import { Button } from './Button'
import { CandidatePicker } from './CandidatePicker'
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
  return <div className="text-label font-medium text-ink-3">{children}</div>
}

/** 시안에서 값을 승인하는 사람. 로그인이 붙으면 사용자 정보로 바뀐다. */
const APPROVER = '서하늘'

const conflictKey = (req: Requirement, ev: Evidence) => `${req.id}-${ev.conflict?.field ?? ev.title}`.replace(/\s+/g, '-')

type Props = {
  req: Requirement
  /** 값 충돌별 승인 기록. 요건을 바꿔도 남도록 화면이 들고 있는다 */
  approvals?: Record<string, Approval | undefined>
  onApprove?: (key: string, approval: Approval | undefined) => void
}

/** 에이전트 판정의 근거와 출처. 가운데 축을 기준으로 왼쪽엔 공고 요구·판정 이유·처리 이력, 오른쪽엔 회사 근거.
 *  자료끼리 값이 다르면 두 칸 아래에서 사람이 값을 고른다(판정은 에이전트가 다시 내린다). */
export function EvidencePanel({ req, approvals = {}, onApprove }: Props) {
  const conflicts = req.evidence.filter((ev) => ev.conflict)
  const approvedRows: HistoryEvent[] = conflicts.flatMap((ev) => {
    const a = approvals[conflictKey(req, ev)]
    if (!a) return []
    return [
      { time: a.at.slice(-5), action: `값 승인 · ${ev.conflict!.field}`, where: `${a.by} · ${a.at.slice(0, 5)}` },
      { time: '', action: '에이전트 재판정 대기', where: '' },
    ]
  })
  const history = [...req.history, ...approvedRows]
  return (
    <section aria-label={`${req.id} 근거`} className="flex min-h-0 flex-col border border-rule bg-sheet">
      <header className="flex items-start justify-between gap-3 border-b border-rule px-5 py-3">
        <h2 className="min-w-0 text-headline leading-snug font-bold text-balance text-ink">
          <span className="mr-2 font-mono text-title font-semibold text-track-ink">{req.id}</span>
          {req.title}
        </h2>
        <StatusBadge verdict={req.verdict} />
      </header>

      {/* relative: 안쪽 sr-only(절대 위치) 요소가 스크롤 상자를 벗어나 문서 높이를 늘리지 않게 가둔다 */}
      <div className="relative grid min-h-0 flex-1 grid-cols-2 overflow-y-auto">
        {/* 왼쪽 칸: 공고 요구 → 판정 이유 → 처리 이력 */}
        <div className="flex min-w-0 flex-col border-r border-rule">
          <div className="border-b border-rule px-5 py-2.5">
            <Label>공고 요구</Label>
            <blockquote className="mt-1 text-body leading-relaxed text-ink">“{req.quote}”</blockquote>
            <div className="mt-1.5">
              <SourceChip source={req.source} />
            </div>
          </div>
          <div className="border-b border-rule bg-field px-5 py-2">
            <Label>판정 이유</Label>
            <p className="mt-1 text-body-sm leading-relaxed text-ink">{keepDates(req.reason)}</p>
          </div>
          <div className="px-5 py-2">
            <Label>처리 이력 · <span className="font-mono">10-28</span></Label>
            <table className="mt-1 w-full table-fixed text-left text-caption">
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
                {history.map((h, i) => (
                  <tr key={i} className="border-b border-rule last:border-b-0">
                    <td className="py-[3px] pr-2 align-baseline font-mono whitespace-nowrap text-ink-3">{h.time}</td>
                    <td className={`py-[3px] align-baseline leading-snug ${i === history.length - 1 ? 'font-semibold text-ink' : 'text-ink'}`}>
                      {h.action}
                      {h.where && <span className="ml-1.5 text-label font-normal text-ink-3">{h.where}</span>}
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
                    <span className="text-body-sm leading-snug font-semibold text-ink">{ev.title}</span>
                    <span className={`shrink-0 text-caption font-semibold ${tag.className}`}>{tag.label}</span>
                  </div>
                  {ev.value && <div className="mt-0.5 font-mono text-title font-semibold text-ink">{ev.value}</div>}
                  <p className="mt-0.5 text-body-sm leading-relaxed text-ink-2">{keepDates(ev.detail)}</p>
                  <div className="mt-1.5">
                    <SourceChip source={ev.source} />
                  </div>
                  {ev.conflict && (
                    <p className="mt-1.5 text-caption text-ink-2">
                      <a href={`#${conflictKey(req, ev)}`} className="font-semibold text-ink underline underline-offset-2">
                        {approvals[conflictKey(req, ev)] ? '아래 승인 기록' : '아래 값 고르기'}
                      </a>
                    </p>
                  )}
                </li>
              )
            })}
          </ul>
        </div>

        {/* 값 충돌: 두 칸 아래 전체 폭. 사람이 값을 승인하는 유일한 자리 */}
        {conflicts.map((ev) => {
          const key = conflictKey(req, ev)
          return (
            <div key={key} id={key} className="col-span-2 scroll-mt-2 border-t border-rule px-5 py-3.5">
              <Label>값 충돌 · {ev.title}</Label>
              <div className="mt-1.5">
                <CandidatePicker
                  conflict={{ ...ev.conflict!, approval: approvals[key] }}
                  approver={APPROVER}
                  onApprove={(a) => onApprove?.(key, a)}
                />
              </div>
            </div>
          )
        })}
      </div>

      <footer className="flex items-center gap-3 border-t border-rule px-5 py-2.5">
        <Button icon={<FileText aria-hidden size={16} />}>원문 열기</Button>
        <span className="flex-1" />
        <span className="text-caption text-ink-3">
          에이전트 판정 <span className="font-mono">{JUDGED_AT}</span> · 근거 {req.evidence.length}건
        </span>
      </footer>
    </section>
  )
}
