/* 5단계 보고서 탭 안의 줄 부품. 이 화면에서만 쓰므로 screens/report 에 둔다. */
import { UserCheck } from 'lucide-react'
import type { ReactNode } from 'react'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { NumText } from '../../components/ui/NumText'
import { SourceChip } from '../../components/ui/SourceChip'
import { type StateTone, StateText } from '../../components/ui/StateText'
import {
  DOC_STATE_LABEL,
  type DocItem,
  type DocState,
  type PastItem,
  type SourceRef,
  type Todo,
  UNVERIFIED_LABEL,
  type Unverified,
  type ValueItem,
} from '../../data/types'
import { type Approvals, approvalOf } from './approval'

const UNVERIFIED_TONE: Record<Unverified, StateTone> = { missing: 'missing', conflict: 'check', 'no-proof': 'plain', mismatch: 'check' }
const DOC_TONE: Record<DocState, StateTone> = { form: 'plain', issue: 'check', missing: 'missing', write: 'dim' }

/* ── 줄의 조각 ───────────────────────────────────────────── */

function Sources({ sources }: { sources: SourceRef[] }) {
  return (
    <div className="mt-1.5 flex flex-wrap gap-1.5">
      {sources.length ? sources.map((s) => <SourceChip key={`${s.file}-${s.at}`} source={s} />) : <SourceChip />}
    </div>
  )
}

function Reqs({ ids }: { ids: string[] }) {
  if (!ids.length) return null
  return <span className="font-mono text-caption text-ink-3">{ids.join(' · ')}</span>
}

/** 할 일과 담당. 담당 근거가 없으면 점선 "담당 미정"으로 비워 둔다 */
function TodoLine({ todo }: { todo: Todo }) {
  return (
    <p className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-body-sm text-ink">
      <FieldLabel inline>할 일</FieldLabel>
      {todo.task}
      {todo.owner ? (
        <span className="text-caption text-ink-2">· {todo.owner}</span>
      ) : (
        <span className="inline-flex h-5 items-center rounded-xs border border-dashed border-missing bg-missing-soft px-1.5 text-caption font-medium text-missing">
          담당 미정
        </span>
      )}
    </p>
  )
}

/** 탭 안의 한 줄: 번호 | 내용(제목 · 값 · 설명 · 출처 · 할 일) | 상태 글자 + 관련 R번호 */
function Row({ id, children, side }: { id: string; children: ReactNode; side: ReactNode }) {
  return (
    <li className="grid grid-cols-[52px_minmax(0,1fr)_auto] gap-x-4 border-b border-rule px-5 py-3.5 last:border-b-0 break-inside-avoid">
      <span className="pt-0.5 font-mono text-body-sm font-semibold text-ink-2">{id}</span>
      <div className="min-w-0">{children}</div>
      <div className="flex flex-col items-end gap-1 pt-0.5">{side}</div>
    </li>
  )
}

/** 탭 하나의 흰 칸. 화면에서는 탭 이름이 제목을 대신하고, 인쇄(PDF)에서는 제목을 보이고 새 쪽에서 시작한다 */
export function Panel({ title, lead, children }: { title: string; lead: string; children: ReactNode }) {
  return (
    <section aria-label={title} className="border border-rule bg-sheet print:mt-6 print:break-before-page print:border-0">
      <header className="border-b border-rule px-5 py-3">
        <h2 className="hidden text-headline font-bold text-ink print:block">{title}</h2>
        <p className="text-body-sm text-ink-2">{lead}</p>
      </header>
      {children}
    </section>
  )
}

/* ── 탭별 줄 목록 ───────────────────────────────────────────── */

/** 검증 · 비검증 탭. 승인한 값 충돌은 승인 기록과 승인한 후보의 출처로 그린다 */
export function ValueRows({ items, approvals, onBack }: { items: ValueItem[]; approvals: Approvals; onBack?: () => void }) {
  return (
    <ul>
      {items.map((item) => {
        const approved = approvalOf(item, approvals)
        return (
          <Row
            key={item.id}
            id={item.id}
            side={
              <>
                {approved ? (
                  <StateText tone="plain">승인한 값</StateText>
                ) : item.unverified ? (
                  <StateText tone={UNVERIFIED_TONE[item.unverified]}>{UNVERIFIED_LABEL[item.unverified]}</StateText>
                ) : (
                  <StateText tone="ok">원본 확인</StateText>
                )}
                <Reqs ids={item.reqIds} />
              </>
            }
          >
            <p className="text-body font-semibold text-ink">{item.title}</p>
            {approved ? (
              <>
                <p className="mt-0.5 text-title font-semibold text-ink">
                  <NumText text={approved.approval.value} />
                </p>
                <p className="mt-0.5 flex flex-wrap items-center gap-x-1.5 text-caption text-ink-2">
                  <UserCheck aria-hidden size={13} />
                  {approved.approval.by} · <span className="font-mono">{approved.approval.at}</span> 승인
                  {approved.approval.reason && ` · 사유: ${approved.approval.reason}`}
                </p>
                <Sources sources={approved.source ? [approved.source] : []} />
              </>
            ) : (
              <>
                {item.value && (
                  <p className="mt-0.5 text-title font-semibold text-ink">
                    <NumText text={item.value} />
                  </p>
                )}
                <p className="mt-0.5 text-body-sm text-ink-2">{item.note}</p>
                <Sources sources={item.sources} />
                {item.todo && <TodoLine todo={item.todo} />}
                {item.conflict && onBack && (
                  <button type="button" onClick={onBack} className="mt-1.5 text-caption font-semibold text-ink underline underline-offset-2 print:hidden">
                    판정 화면에서 값 승인하기
                  </button>
                )}
              </>
            )}
          </Row>
        )
      })}
    </ul>
  )
}

/** 지난 제안서 탭. 다시 쓸 문장과, 그대로 쓰면 원본과 어긋나는 문장 */
export function PastRows({ items }: { items: PastItem[] }) {
  return (
    <ul>
      {items.map((p) => (
        <Row
          key={p.id}
          id={p.id}
          side={
            <>
              {p.use === 'reuse' ? <StateText tone="plain">다시 쓸 문장</StateText> : <StateText tone="check">쓰기 전 확인</StateText>}
              <Reqs ids={p.reqIds} />
            </>
          }
        >
          <blockquote className="border-l-2 border-rule pl-3 text-body text-ink">“{p.quote}”</blockquote>
          <p className="mt-1 text-body-sm text-ink-2">{p.note}</p>
          <Sources sources={p.sources} />
        </Row>
      ))}
    </ul>
  )
}

/** 필수서류 탭. 입찰공고문 4-1 제출서류와 실적증명서 */
export function DocRows({ items }: { items: DocItem[] }) {
  return (
    <ul>
      {items.map((d) => (
        <Row
          key={d.no}
          id={d.no}
          side={
            <>
              <StateText tone={DOC_TONE[d.state]}>{DOC_STATE_LABEL[d.state]}</StateText>
              <Reqs ids={d.reqIds} />
            </>
          }
        >
          <p className="text-body font-semibold text-ink">{d.title}</p>
          <p className="mt-0.5 text-body-sm text-ink-2">{d.note}</p>
          <Sources sources={d.sources} />
          {d.todo && <TodoLine todo={d.todo} />}
        </Row>
      ))}
    </ul>
  )
}
