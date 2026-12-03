import { Check, ChevronRight, LoaderCircle, Minus, Play, RefreshCw, Trash2, TriangleAlert } from 'lucide-react'
import { aiText, dateTime, took } from '../../app/format'
import { VERDICT_MARK } from '../../app/judgment'
import { Button } from '../../components/ui/Button'
import { StatusBadge } from '../../components/ui/StatusBadge'
import type { RecordSummary } from '../../data/back/types'
import { canDelete, closedNote, isFailed, isOldFormat, isWaiting, openTarget, RUNNING } from './records'

type Props = {
  list: RecordSummary[]
  onOpen: (s: RecordSummary) => void
  /** 대기 상태 기록을 바로 분석 시작 */
  onStartRecord?: (s: RecordSummary) => void
  /** 예전 형식 기록을 같은 파일로 다시 분석 */
  onReanalyze?: (s: RecordSummary) => void
  /** 분석 시작 · 다시 분석 처리 중인 기록 ID */
  actingId?: string
  /** 선택된 기록 ID 목록(다중 삭제용) */
  selected?: string[]
  /** 기록 한 건 선택 토글 */
  onToggle?: (recordId: string) => void
  /** 삭제 가능한 기록 전체 선택/해제 */
  onToggleAll?: () => void
  /** 기록 한 건 삭제 요청(실행 중 기록은 강제 삭제 확인) */
  onDelete?: (s: RecordSummary) => void
  /** 현재 삭제 중인 기록 ID 목록 */
  deletingIds?: string[]
}

const COLS = 'grid grid-cols-[104px_minmax(0,1fr)_128px_128px_128px_88px_20px] items-center gap-x-4'

/** 분석 기록 목록. 판정 기록(JudgeLog) · 공고 목록(NoticeLog)과 같은 줄 문법: field 머리 줄 + rule 괘선 줄, 숫자 · 시각은 고정폭.
 *  줄 가운데를 누르면 기록을 열고, 대기/예전 형식은 복구 버튼으로 바로 실행할 수 있다. */
export function RecordLog({
  list,
  onOpen,
  onStartRecord,
  onReanalyze,
  actingId,
  selected = [],
  onToggle,
  onToggleAll,
  onDelete,
  deletingIds = [],
}: Props) {
  const selectable = list.filter(canDelete)
  const selectedSet = new Set(selected)
  const allSelected = selectable.length > 0 && selectable.every((s) => selectedSet.has(s.record.record_id))
  const someSelected = !allSelected && selectable.some((s) => selectedSet.has(s.record.record_id))

  return (
    <section aria-label="분석 기록" className="w-full border border-rule bg-sheet">
      <div className="flex items-center border-b border-rule bg-field text-caption font-medium text-ink-3">
        {onToggle && (
          <div className="flex w-11 shrink-0 items-center justify-center py-2">
            <button
              type="button"
              role="checkbox"
              aria-checked={allSelected ? true : someSelected ? 'mixed' : false}
              aria-label="삭제 가능한 기록 전체 선택"
              disabled={selectable.length === 0}
              onClick={() => onToggleAll?.()}
              className="grid size-6 place-items-center rounded-sm focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-track disabled:cursor-not-allowed disabled:opacity-45"
            >
              <CheckBox checked={allSelected} mixed={someSelected} />
            </button>
          </div>
        )}
        <div className={`${COLS} min-w-0 flex-1 ${onToggle ? 'pl-1' : 'pl-4'} ${onDelete ? 'pr-2' : 'pr-4'} py-2`}>
          <span>넣은 시각</span>
          <span>공고 · 파일</span>
          <span>상태</span>
          <span>자동 판정</span>
          <span>최종 판정</span>
          <span className="text-right">걸린 시간</span>
          <span />
        </div>
        {onDelete && <span className="w-12 shrink-0 py-2 text-center">삭제</span>}
      </div>
      <ol>
        {list.map((s) => {
          const id = s.record.record_id
          const target = openTarget(s)
          const auto = s.automatic_verdict
          const final = s.final_verdict
          const deletable = canDelete(s)
          const checked = deletable && selectedSet.has(id)
          const busy = deletingIds.includes(id)
          const acting = actingId === id
          const waiting = isWaiting(s)
          const oldFormat = isOldFormat(s)
          const running = s.status === RUNNING
          return (
            <li
              key={id}
              className={`flex items-stretch border-b border-rule last:border-b-0 transition-colors ${
                checked ? 'bg-track-soft ring-1 ring-inset ring-track' : 'hover:bg-field'
              }`}
            >
              {onToggle && (
                <div className="flex w-11 shrink-0 items-center justify-center">
                  <button
                    type="button"
                    role="checkbox"
                    aria-checked={checked}
                    aria-label={`${s.record.name} 선택`}
                    title={deletable ? '삭제할 기록 선택' : '실행 중인 기록은 다중 선택할 수 없습니다'}
                    disabled={!deletable || busy}
                    onClick={() => onToggle(id)}
                    className="grid size-7 place-items-center rounded-sm focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-track disabled:cursor-not-allowed disabled:opacity-45"
                  >
                    <CheckBox checked={checked} />
                  </button>
                </div>
              )}
              <button
                type="button"
                disabled={!target || busy || acting}
                onClick={() => onOpen(s)}
                // 줄마다 두 줄 칸(공고 · 최종 판정 검토자)이 있어 높이를 맞춘다
                className={`${COLS} min-h-16 min-w-0 flex-1 ${onToggle ? 'pl-1' : 'pl-4'} ${onDelete ? 'pr-2' : 'pr-4'} py-2 text-left focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-ink disabled:cursor-default`}
              >
                <span className="font-mono text-caption text-ink-2">{dateTime(s.record.added_at).slice(5)}</span>
                <span className="min-w-0">
                  <span className="block truncate text-body font-semibold text-ink">{s.record.name}</span>
                  <span className="block truncate text-caption text-ink-3">
                    파일 <span className="font-mono">{s.record.files.length}</span>개 · {s.record.added_by || '작성자 없음'} ·{' '}
                    <span className="font-mono">{id}</span>
                  </span>
                </span>
                <span className="min-w-0">
                  <span
                    className={`inline-flex items-center gap-1 text-caption font-semibold ${
                      running ? 'text-track-ink' : isFailed(s) || oldFormat ? 'text-fail' : 'text-ink-2'
                    }`}
                  >
                    {running && <LoaderCircle aria-hidden size={13} strokeWidth={2.5} className="animate-spin text-track" />}
                    {(isFailed(s) || oldFormat) && <TriangleAlert aria-hidden size={13} strokeWidth={2.5} />}
                    {oldFormat ? '예전 형식' : aiText(s.status)}
                  </span>
                  {!target && <span className="block text-caption text-ink-3">{aiText(closedNote(s))}</span>}
                </span>
                <span>{auto ? <StatusBadge size="sm" tone={VERDICT_MARK[auto].tone} icon={VERDICT_MARK[auto].icon} label={auto} /> : <span className="text-caption text-ink-3">없음</span>}</span>
                <span>
                  {final ? (
                    <StatusBadge size="sm" tone={VERDICT_MARK[final].tone} icon={VERDICT_MARK[final].icon} label={final} />
                  ) : (
                    <span className="text-caption text-ink-3">{auto ? '최종 판정 전' : '없음'}</span>
                  )}
                  {final && s.reviewed_by && <span className="block text-caption text-ink-3">{s.reviewed_by}</span>}
                </span>
                <span className="text-right font-mono text-caption text-ink-2">{s.seconds != null ? took(s.seconds) : ''}</span>
                <span className="text-ink-3">{target && <ChevronRight aria-hidden size={16} />}</span>
              </button>
              {waiting && onStartRecord && (
                <div className="flex shrink-0 items-center pr-2">
                  <Button
                    size="sm"
                    disabled={busy || Boolean(actingId)}
                    onClick={() => onStartRecord(s)}
                    icon={acting ? <LoaderCircle aria-hidden size={13} className="animate-spin" /> : <Play aria-hidden size={13} />}
                  >
                    {acting ? '시작 중' : '분석 시작'}
                  </Button>
                </div>
              )}
              {oldFormat && onReanalyze && (
                <div className="flex shrink-0 items-center pr-2">
                  <Button
                    size="sm"
                    disabled={busy || Boolean(actingId)}
                    onClick={() => onReanalyze(s)}
                    icon={acting ? <LoaderCircle aria-hidden size={13} className="animate-spin" /> : <RefreshCw aria-hidden size={13} />}
                  >
                    {acting ? '시작 중' : '다시 분석'}
                  </Button>
                </div>
              )}
              {onDelete && (
                <div className="flex w-12 shrink-0 items-center justify-center border-l border-rule">
                  <button
                    type="button"
                    disabled={busy || acting}
                    onClick={() => onDelete(s)}
                    aria-label={running ? `${s.record.name} 강제 삭제` : `${s.record.name} 삭제`}
                    title={running ? '실행이 멈춘 기록 강제 삭제' : '이 기록 삭제'}
                    className={`grid size-8 place-items-center rounded-sm transition-colors hover:bg-sheet focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-track disabled:cursor-not-allowed disabled:opacity-45 ${
                      running ? 'text-fail hover:text-fail' : 'text-ink-3 hover:text-ink'
                    }`}
                  >
                    {busy ? <LoaderCircle aria-hidden size={15} className="animate-spin text-track" /> : <Trash2 aria-hidden size={15} strokeWidth={2} />}
                  </button>
                </div>
              )}
            </li>
          )
        })}
      </ol>
    </section>
  )
}

/** 체크 칸. 고르면 주황으로 채운다(NoticeLog 와 같은 선택 문법) */
function CheckBox({ checked, mixed = false }: { checked: boolean; mixed?: boolean }) {
  const on = checked || mixed
  return (
    <span aria-hidden className={`grid size-4 place-items-center rounded-xs border ${on ? 'border-track bg-track text-sheet' : 'border-control bg-sheet'}`}>
      {checked && <Check size={12} strokeWidth={3} />}
      {!checked && mixed && <Minus size={12} strokeWidth={3} />}
    </span>
  )
}
