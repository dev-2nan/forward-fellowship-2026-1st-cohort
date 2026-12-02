import { ChevronRight, LoaderCircle, TriangleAlert } from 'lucide-react'
import { dateTime, took } from '../../app/format'
import { VERDICT_MARK } from '../../app/judgment'
import { StatusBadge } from '../../components/ui/StatusBadge'
import type { RecordSummary } from '../../data/back/types'
import { closedNote, isFailed, openTarget, RUNNING } from './records'

type Props = {
  list: RecordSummary[]
  onOpen: (s: RecordSummary) => void
}

const COLS = 'grid grid-cols-[104px_minmax(0,1fr)_128px_128px_128px_88px_20px] items-center gap-x-4'

/** 분석 기록 목록. 판정 기록(JudgeLog) · 공고 목록(NoticeLog)과 같은 줄 문법: field 머리 줄 + rule 괘선 줄, 숫자 · 시각은 고정폭.
 *  줄 전체가 버튼이고 누르면 그 기록을 연다. 자동 · 최종 판정은 판정 도장, 상태는 글자(처리 진행만 주황 회전, 오류만 fail). */
export function RecordLog({ list, onOpen }: Props) {
  return (
    <section aria-label="분석 기록" className="w-full border border-rule bg-sheet">
      <div className={`${COLS} border-b border-rule bg-field px-4 py-2 text-label font-medium text-ink-3`}>
        <span>넣은 시각</span>
        <span>공고 · 파일</span>
        <span>상태</span>
        <span>자동 판정</span>
        <span>최종 판정</span>
        <span className="text-right">걸린 시간</span>
        <span />
      </div>
      <ol>
        {list.map((s) => {
          const target = openTarget(s)
          const auto = s.automatic_verdict
          const final = s.final_verdict
          return (
            <li key={s.record.record_id} className="border-b border-rule last:border-b-0">
              <button
                type="button"
                disabled={!target}
                onClick={() => onOpen(s)}
                // 줄마다 두 줄 칸(공고 · 최종 판정 검토자)이 있어 높이를 맞춘다
                className={`${COLS} min-h-16 w-full px-4 py-2 text-left hover:bg-field disabled:cursor-default disabled:hover:bg-transparent`}
              >
                <span className="font-mono text-caption text-ink-2">{dateTime(s.record.added_at).slice(5)}</span>
                <span className="min-w-0">
                  <span className="block truncate text-body font-semibold text-ink">{s.record.name}</span>
                  <span className="block truncate text-caption text-ink-3">
                    파일 <span className="font-mono">{s.record.files.length}</span>개 · {s.record.added_by || '작성자 없음'} ·{' '}
                    <span className="font-mono">{s.record.record_id}</span>
                  </span>
                </span>
                <span className="min-w-0">
                  <span
                    className={`inline-flex items-center gap-1 text-caption font-semibold ${
                      s.status === RUNNING ? 'text-track-ink' : isFailed(s) ? 'text-fail' : 'text-ink-2'
                    }`}
                  >
                    {s.status === RUNNING && <LoaderCircle aria-hidden size={13} strokeWidth={2.5} className="animate-spin" />}
                    {isFailed(s) && <TriangleAlert aria-hidden size={13} strokeWidth={2.5} />}
                    {s.status}
                  </span>
                  {!target && <span className="block text-caption text-ink-3">{closedNote(s)}</span>}
                </span>
                <span>{auto ? <StatusBadge size="sm" tone={VERDICT_MARK[auto].tone} icon={VERDICT_MARK[auto].icon} label={auto} /> : <span className="text-caption text-ink-3">없음</span>}</span>
                <span>
                  {final ? (
                    <StatusBadge size="sm" tone={VERDICT_MARK[final].tone} icon={VERDICT_MARK[final].icon} label={final} />
                  ) : (
                    <span className="text-caption text-ink-3">{auto ? '저장 전' : '없음'}</span>
                  )}
                  {final && s.reviewed_by && <span className="block text-caption text-ink-3">{s.reviewed_by}</span>}
                </span>
                <span className="text-right font-mono text-caption text-ink-2">{s.seconds != null ? took(s.seconds) : ''}</span>
                <span className="text-ink-3">{target && <ChevronRight aria-hidden size={16} />}</span>
              </button>
            </li>
          )
        })}
      </ol>
    </section>
  )
}
