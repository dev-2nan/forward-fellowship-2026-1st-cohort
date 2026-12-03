import { CircleMinus, FileText, LoaderCircle, Plus, TriangleAlert, X } from 'lucide-react'
import { type KeyboardEvent, useEffect, useRef, useState } from 'react'
import { useCurrent, type WorkspaceTabItem } from '../app/current'
import { VERDICT_MARK } from '../app/judgment'
import { Button } from './ui/Button'
import { Callout } from './ui/Callout'
import { Dialog } from './ui/Dialog'
import { StatusBadge } from './ui/StatusBadge'
import { WaybillHeader } from './WaybillHeader'

type Props = {
  /** PageFrame(시작 · 분석 기록) 위에서 보여 줄 때는 현재 페이지가 탭 자체가 아니므로 활성 강조를 빼고 클릭 시 해당 탭으로 돌아가게 한다 */
  detached?: boolean
}

const isLiveRunning = (item: WorkspaceTabItem) =>
  Boolean(item.status && (item.status.state === 'running' || item.status.state === 'waiting') && !item.status.cancelling)

function TabIcon({ item }: { item: WorkspaceTabItem }) {
  const st = item.status
  if (st?.cancelling) return <CircleMinus aria-hidden size={13} strokeWidth={2.25} className="shrink-0 text-missing" />
  if (st?.state === 'running' || st?.state === 'waiting')
    return <LoaderCircle aria-hidden size={13} strokeWidth={2.25} className="shrink-0 animate-spin text-track-ink" />
  if (st?.state === 'failed') return <TriangleAlert aria-hidden size={13} strokeWidth={2.25} className="shrink-0 text-fail" />
  if (st?.state === 'cancelled') return <CircleMinus aria-hidden size={13} strokeWidth={2.25} className="shrink-0 text-missing" />
  if (st?.state === 'done' && st.verdict) {
    const mark = VERDICT_MARK[st.verdict]
    return <StatusBadge size="sm" tone={mark.tone} icon={mark.icon} label={st.verdict} />
  }
  return <FileText aria-hidden size={13} strokeWidth={2} className="shrink-0 text-ink-3" />
}

/** 크롬 탭형 멀티 공고 바. 기존 공고명 1줄(WaybillHeader) 자리를 그대로 대체해 세로 높이를 늘리지 않는다.
 *  여러 공고를 병렬로 올려 두고 탭을 오가며 진행 상태(6/9 · 대기 · 취소 중) · 완료 판정 도장을 실시간으로 확인한다.
 *  스토리북처럼 workspace 상태가 없을 때는 기존 WaybillHeader 로 안전하게 폴백한다. */
export function NoticeTabBar({ detached = false }: Props) {
  const { workspace } = useCurrent()
  const [closingId, setClosingId] = useState<string | null>(null)
  const [cancellingClose, setCancellingClose] = useState(false)
  const [closeError, setCloseError] = useState<string>()
  const stripRef = useRef<HTMLDivElement | null>(null)
  const tabEls = useRef<Record<string, HTMLDivElement | null>>({})
  const tabBtnEls = useRef<Record<string, HTMLButtonElement | null>>({})

  // scrollIntoView 는 창 전체를 움직여 상단 앱 바를 자르므로(AGENTS.md 함정), 탭 줄의 scrollLeft 만 직접 옮긴다
  const activeId = workspace?.items.find((t) => t.active)?.id
  useEffect(() => {
    if (!activeId) return
    const strip = stripRef.current
    const el = tabEls.current[activeId]
    if (!strip || !el) return
    const left = el.offsetLeft
    const right = left + el.offsetWidth
    if (left < strip.scrollLeft) strip.scrollLeft = left
    else if (right > strip.scrollLeft + strip.clientWidth) strip.scrollLeft = right - strip.clientWidth
  }, [activeId])

  // 탭이 많아 가로로 넘칠 때는 네이티브 스크롤바 대신 마우스 휠로 좌우 이동한다
  const hasWorkspace = Boolean(workspace)
  useEffect(() => {
    if (!hasWorkspace) return
    const strip = stripRef.current
    if (!strip) return
    const onWheel = (e: globalThis.WheelEvent) => {
      if (strip.scrollWidth <= strip.clientWidth || e.deltaY === 0) return
      e.preventDefault()
      strip.scrollLeft += e.deltaY
    }
    strip.addEventListener('wheel', onWheel, { passive: false })
    return () => strip.removeEventListener('wheel', onWheel)
  }, [hasWorkspace])

  if (!workspace) return <WaybillHeader />

  const { items, onSelect, onClose, onCancelAndClose, onNew } = workspace
  const runningCount = items.filter(isLiveRunning).length
  const single = items.length === 1
  const closingItem = closingId ? items.find((t) => t.id === closingId) : undefined

  const onTabKeyDown = (e: KeyboardEvent<HTMLButtonElement>, index: number) => {
    let nextIndex = -1
    if (e.key === 'ArrowRight') nextIndex = (index + 1) % items.length
    else if (e.key === 'ArrowLeft') nextIndex = (index - 1 + items.length) % items.length
    else if (e.key === 'Home') nextIndex = 0
    else if (e.key === 'End') nextIndex = items.length - 1
    if (nextIndex < 0) return
    e.preventDefault()
    const target = items[nextIndex]
    if (!target) return
    onSelect(target.id)
    tabBtnEls.current[target.id]?.focus()
  }

  const requestClose = (item: WorkspaceTabItem) => {
    if (isLiveRunning(item)) {
      setCloseError(undefined)
      setClosingId(item.id)
      return
    }
    onClose(item.id)
  }

  const dismissDialog = () => {
    if (cancellingClose) return
    setClosingId(null)
    setCloseError(undefined)
  }

  const keepRunningAndClose = () => {
    if (!closingItem || cancellingClose) return
    const id = closingItem.id
    setClosingId(null)
    setCloseError(undefined)
    onClose(id)
  }

  const cancelAndClose = async () => {
    if (!closingItem || !onCancelAndClose) return
    setCancellingClose(true)
    setCloseError(undefined)
    try {
      await onCancelAndClose(closingItem.id)
      setClosingId(null)
    } catch (e) {
      setCloseError(e instanceof Error ? e.message : String(e))
    } finally {
      setCancellingClose(false)
    }
  }

  return (
    <>
      <div
        role="tablist"
        aria-label="열린 공고 탭"
        className="flex items-end justify-between gap-2 border-b border-ink/20 bg-field px-4 pt-1"
      >
        <div
          ref={stripRef}
          className="relative -mb-px flex min-w-0 flex-1 items-end gap-1 overflow-x-auto overflow-y-hidden [scrollbar-width:none] [&::-webkit-scrollbar]:hidden"
        >
          {items.map((item, i) => {
            const isCurrent = !detached && item.active
            const showClose = items.length > 1 || !item.empty
            const widthCls = single ? 'max-w-[680px] min-w-[180px]' : 'min-w-[140px] max-w-[260px] flex-1'
            const progressLabel = item.status?.cancelling
              ? '취소 중'
              : item.status?.state === 'running'
                ? item.status.progress
                : item.status?.state === 'waiting'
                  ? '대기'
                  : undefined
            return (
              <div
                key={item.id}
                ref={(el) => {
                  tabEls.current[item.id] = el
                }}
                onMouseDown={(e) => {
                  // 휠 클릭 시 브라우저 기본 자동 스크롤 커서가 뜨는 것을 막는다
                  if (showClose && e.button === 1) e.preventDefault()
                }}
                onAuxClick={(e) => {
                  if (!showClose || e.button !== 1) return
                  e.preventDefault()
                  requestClose(item)
                }}
                className={`flex shrink-0 items-center border-x border-t transition-colors ${widthCls} ${
                  isCurrent
                    ? 'h-[33px] border-x-ink/20 border-t-2 border-t-track bg-head pb-px text-ink'
                    : 'mb-px h-8 border-rule bg-ground text-ink-2 hover:bg-sheet hover:text-ink'
                }`}
              >
                <button
                  ref={(el) => {
                    tabBtnEls.current[item.id] = el
                  }}
                  type="button"
                  role="tab"
                  aria-selected={isCurrent}
                  tabIndex={isCurrent || (detached && i === 0) ? 0 : -1}
                  title={item.title}
                  onClick={() => onSelect(item.id)}
                  onKeyDown={(e) => onTabKeyDown(e, i)}
                  className="flex h-full min-w-0 flex-1 items-center gap-1.5 px-2.5 text-left focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-track"
                >
                  <TabIcon item={item} />
                  <span className={`min-w-0 flex-1 truncate text-body-sm ${isCurrent ? 'font-bold text-ink' : 'font-medium'}`}>
                    {item.title}
                  </span>
                  {progressLabel && (
                    <span
                      className={`shrink-0 font-mono text-label font-semibold ${
                        item.status?.cancelling ? 'text-missing' : 'text-track-ink'
                      }`}
                    >
                      {progressLabel}
                    </span>
                  )}
                </button>
                {showClose && (
                  <button
                    type="button"
                    aria-label={`${item.title} 탭 닫기`}
                    title={isLiveRunning(item) ? '탭 닫기 또는 분석 취소' : '탭 닫기'}
                    onClick={() => requestClose(item)}
                    className="mr-1 grid size-5 shrink-0 place-items-center rounded-xs text-ink-3 hover:bg-ink/10 hover:text-ink focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-ink"
                  >
                    <X aria-hidden size={12} strokeWidth={2.25} />
                  </button>
                )}
              </div>
            )
          })}
        </div>
        <div className="mb-1 flex shrink-0 items-center gap-2 border-l border-rule pl-2">
          <Button size="sm" onClick={onNew} title="새 공고 탭 열기 (병렬 분석)" icon={<Plus aria-hidden size={13} strokeWidth={2.25} />}>
            새 공고
          </Button>
          {runningCount > 0 && (
            <span className="hidden shrink-0 items-center gap-1 font-mono text-label font-semibold text-track-ink sm:inline-flex">
              <LoaderCircle aria-hidden size={12} strokeWidth={2.25} className="animate-spin" />
              {runningCount}건 분석 중
            </span>
          )}
        </div>
      </div>

      <Dialog
        open={Boolean(closingItem)}
        onClose={dismissDialog}
        size="compact"
        title="분석 중인 탭을 닫으시겠습니까?"
        description="탭만 닫아도 분석은 뒤에서 계속 진행되며 분석 기록에서 언제든 다시 열 수 있습니다."
        footer={
          <footer className="flex min-h-[48px] flex-wrap items-center gap-4 border-t border-rule bg-sheet px-5 py-1.5">
            <p role="status" className="min-w-0 text-caption text-ink-2">
              {cancellingClose ? '분석 취소를 요청하는 중입니다' : '실행 중 · 분석 기록에서 다시 열 수 있습니다'}
            </p>
            <span className="flex-1" />
            <div className="flex shrink-0 items-center gap-2">
              <Button size="sm" onClick={dismissDialog} disabled={cancellingClose}>
                그대로 두기
              </Button>
              {onCancelAndClose && closingItem?.recordId && (
                <Button
                  size="sm"
                  onClick={() => void cancelAndClose()}
                  disabled={cancellingClose}
                  icon={cancellingClose ? <LoaderCircle aria-hidden size={14} className="animate-spin" /> : <X aria-hidden size={14} />}
                >
                  {cancellingClose ? '취소 요청 중' : '취소하고 닫기'}
                </Button>
              )}
              <Button size="sm" variant="primary" onClick={keepRunningAndClose} disabled={cancellingClose}>
                탭만 닫기
              </Button>
            </div>
          </footer>
        }
      >
        <div className="flex flex-col gap-3 p-5">
          {closeError && (
            <Callout kind="error" title="분석을 취소하지 못했습니다">
              {closeError}
            </Callout>
          )}
          {closingItem && (
            <div className="border border-rule bg-sheet px-4 py-3">
              <p className="truncate text-body font-semibold text-ink">{closingItem.title}</p>
              <p className="mt-1 text-body-sm text-ink-2">
                분석을 계속 진행하려면 <strong className="font-semibold text-ink">탭만 닫기</strong>를, 분석 자체를 멈추려면{' '}
                <strong className="font-semibold text-ink">취소하고 닫기</strong>를 고르세요.
              </p>
            </div>
          )}
        </div>
      </Dialog>
    </>
  )
}
