import { CircleMinus, FileText, LoaderCircle, Plus, TriangleAlert, X } from 'lucide-react'
import { useCurrent, type WorkspaceTabItem } from '../app/current'
import { VERDICT_MARK } from '../app/judgment'
import { StatusBadge } from './ui/StatusBadge'
import { WaybillHeader } from './WaybillHeader'

type Props = {
  /** PageFrame(시작 · 분석 기록) 위에서 보여 줄 때는 현재 페이지가 탭 자체가 아니므로 활성 강조를 빼고 클릭 시 해당 탭으로 돌아가게 한다 */
  detached?: boolean
}

function TabIcon({ item }: { item: WorkspaceTabItem }) {
  const st = item.status
  if (st?.state === 'running') return <LoaderCircle aria-hidden size={13} strokeWidth={2.25} className="shrink-0 animate-spin text-track-ink" />
  if (st?.state === 'failed') return <TriangleAlert aria-hidden size={13} strokeWidth={2.25} className="shrink-0 text-fail" />
  if (st?.state === 'cancelled') return <CircleMinus aria-hidden size={13} strokeWidth={2.25} className="shrink-0 text-missing" />
  if (st?.state === 'done' && st.verdict) {
    const mark = VERDICT_MARK[st.verdict]
    return <StatusBadge size="sm" tone={mark.tone} icon={mark.icon} label={st.verdict} />
  }
  return <FileText aria-hidden size={13} strokeWidth={2} className="shrink-0 text-ink-3" />
}

/** 크롬 탭형 멀티 공고 바. 기존 공고명 1줄(WaybillHeader) 자리를 그대로 대체해 세로 높이를 늘리지 않는다.
 *  여러 공고를 병렬로 올려 두고 탭을 오가며 진행 상태(6/9) · 완료 판정 도장을 실시간으로 확인한다.
 *  스토리북처럼 workspace 상태가 없을 때는 기존 WaybillHeader 로 안전하게 폴백한다. */
export function NoticeTabBar({ detached = false }: Props) {
  const { workspace } = useCurrent()
  if (!workspace) return <WaybillHeader />

  const { items, onSelect, onClose, onNew } = workspace
  const runningCount = items.filter((t) => t.status?.state === 'running').length
  const single = items.length === 1

  return (
    <div
      role="tablist"
      aria-label="열린 공고 탭"
      className="flex items-end justify-between gap-2 border-b border-ink/20 bg-field px-4 pt-1"
    >
      <div className="flex min-w-0 flex-1 items-end gap-1 overflow-x-auto">
        {items.map((item) => {
          const isCurrent = !detached && item.active
          const showClose = items.length > 1 || !item.empty
          const widthCls = single ? 'max-w-[680px] min-w-[180px]' : 'min-w-[140px] max-w-[260px] flex-1'
          return (
            <div
              key={item.id}
              className={`flex h-8 shrink-0 items-center border-x border-t transition-colors ${widthCls} ${
                isCurrent
                  ? '-mb-px border-x-ink/20 border-t-2 border-t-track bg-head text-ink'
                  : 'border-rule bg-ground text-ink-2 hover:bg-sheet hover:text-ink'
              }`}
            >
              <button
                type="button"
                role="tab"
                aria-selected={isCurrent}
                title={item.title}
                onClick={() => onSelect(item.id)}
                className="flex h-full min-w-0 flex-1 items-center gap-1.5 px-2.5 text-left focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-track"
              >
                <TabIcon item={item} />
                <span className={`min-w-0 flex-1 truncate text-body-sm ${isCurrent ? 'font-bold text-ink' : 'font-medium'}`}>
                  {item.title}
                </span>
                {item.status?.state === 'running' && item.status.progress && (
                  <span className="shrink-0 font-mono text-label font-semibold text-track-ink">{item.status.progress}</span>
                )}
              </button>
              {showClose && (
                <button
                  type="button"
                  aria-label={`${item.title} 탭 닫기`}
                  title="탭 닫기"
                  onClick={() => onClose(item.id)}
                  className="mr-1 grid size-5 shrink-0 place-items-center rounded-xs text-ink-3 hover:bg-ink/10 hover:text-ink focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-ink"
                >
                  <X aria-hidden size={12} strokeWidth={2.25} />
                </button>
              )}
            </div>
          )
        })}
        <button
          type="button"
          onClick={onNew}
          title="새 공고 탭 열기 (병렬 분석)"
          className="mb-1 ml-0.5 inline-flex h-7 shrink-0 items-center gap-1 rounded-xs border border-control bg-sheet px-2 text-caption font-semibold text-ink-2 transition-colors hover:bg-ground hover:text-ink focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-track"
        >
          <Plus aria-hidden size={13} strokeWidth={2.25} />새 공고
        </button>
      </div>
      {runningCount > 0 && (
        <span className="mb-1.5 hidden shrink-0 items-center gap-1 font-mono text-label font-semibold text-track-ink sm:inline-flex">
          <LoaderCircle aria-hidden size={12} strokeWidth={2.25} className="animate-spin" />
          {runningCount}건 분석 중
        </span>
      )}
    </div>
  )
}
