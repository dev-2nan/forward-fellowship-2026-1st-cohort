import { ArrowLeft, Plus, RotateCw, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { analyzeAgain } from '../../app/again'
import { AgentProgress } from '../../components/AgentProgress'
import { BarNum, StepBar, StepFrame, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { MovingOn } from './MovingOn'
import { BackOffline, cancelRecord, recordProgress } from '../../data/back/api'
import type { ProgressEvent } from '../../data/back/types'
import { progressView } from '../../app/progress'

/** 진행 알림을 다시 읽는 간격. 분석 하나는 보통 몇십 초~4분이다(back/handover/README.md 4절) */
const POLL_MS = 2000

/** 분석 단계 수(back/README.md "분석 9단계"). 첫 진행 알림이 오기 전에도 이만큼 줄을 그려 두어 칸 높이가 늘어나지 않게 한다 */
const EXPECTED_STAGES = 9

/** 분석이 끝난 뒤 완료 안내(MovingOn)를 보여 주고 판정 근거 화면으로 넘어가기까지 기다리는 시간. 제목 한 줄을 읽을 만큼 */
const MOVE_DELAY_MS = 1500

type Props = {
  /** 3단계에서 분석을 시작한 기록 */
  recordId?: string
  onNext?: () => void
  onBack?: () => void
  /** 실패한 기록을 같은 파일로 다시 분석했을 때(새 기록 번호) */
  onAgain?: (recordId: string) => void
  /** 현재 분석을 백그라운드로 두고 새 탭에서 다른 공고를 병렬 분석한다 */
  onNewTab?: () => void
  /** 다른 탭을 오가도 유지되는 취소 요청 여부 */
  cancelling?: boolean
  onCancelRequested?: (recordId: string) => void
  onCancelFailed?: (recordId: string) => void
  /** 다른 탭에서 동시에 분석 중인 공고 수(동시 분석 수 대기열 안내에 사용) */
  otherRunningCount?: number
}

/** 4단계 처리 중. 분석 백엔드의 진행 알림을 몇 초마다 읽어 9단계를 보여 주고, 끝나면 완료 안내를 MOVE_DELAY_MS 보여 준 뒤 판정 근거 화면으로 넘어간다
 *  (사용자 결정 2026-11-29: 요약 칸과 버튼 없음). 실패하면 백엔드가 준 이유를 보여 준다. */
export function JudgingScreen({
  recordId,
  onNext,
  onBack,
  onAgain,
  onNewTab,
  cancelling: persistedCancelling = false,
  onCancelRequested,
  onCancelFailed,
  otherRunningCount = 0,
}: Props) {
  const [events, setEvents] = useState<ProgressEvent[]>([])
  const [error, setError] = useState<string>()
  // 다시 분석을 한 번만 보낸다(누를 때마다 새 기록이 생기고 LLM 사용량이 나간다)
  const [againing, setAgaining] = useState(false)
  const [requestingCancel, setRequestingCancel] = useState(false)

  useEffect(() => {
    if (!recordId) return
    let stop = false
    let timer: number | undefined
    const read = async () => {
      try {
        const next = await recordProgress(recordId)
        if (stop) return
        setEvents(next)
        setError(undefined)
        if (progressView(next).done) return // 끝났으면 더 읽지 않는다
      } catch (e) {
        if (stop) return
        setError(e instanceof BackOffline ? '분석기에 연결하지 못했습니다. 다시 연결되면 이어서 보여 줍니다.' : e instanceof Error ? e.message : String(e))
      }
      timer = window.setTimeout(read, POLL_MS)
    }
    void read()
    return () => {
      stop = true
      window.clearTimeout(timer)
    }
  }, [recordId])

  const view = progressView(events)

  // onNext가 렌더마다 새 함수여도 이동이 한 번만 일어나게 ref로 잡아 둔다
  const next = useRef(onNext)
  useEffect(() => {
    next.current = onNext
  }, [onNext])
  const succeeded = view.done && !view.failed && !view.cancelled
  // 끝나자마자 넘기면 분석이 짧을 때 중간 단계에서 화면이 갑자기 바뀐 것처럼 보인다. 완료 문구를 잠깐 보여 준 뒤 넘긴다
  useEffect(() => {
    if (!succeeded) return
    const timer = window.setTimeout(() => next.current?.(), MOVE_DELAY_MS)
    return () => window.clearTimeout(timer)
  }, [succeeded])

  const again =
    recordId && onAgain
      ? async () => {
          setAgaining(true)
          try {
            onAgain(await analyzeAgain(recordId))
          } catch (e) {
            setError(e instanceof Error ? e.message : String(e))
          } finally {
            setAgaining(false)
          }
        }
      : undefined

  const isCancelling = requestingCancel || persistedCancelling

  const cancel =
    recordId && !view.done && !view.failed && !view.cancelled
      ? async () => {
          setRequestingCancel(true)
          onCancelRequested?.(recordId)
          setError(undefined)
          try {
            await cancelRecord(recordId)
          } catch (e) {
            setError(e instanceof Error ? e.message : String(e))
            setRequestingCancel(false)
            onCancelFailed?.(recordId)
          }
        }
      : undefined

  return (
    <JudgingView
      recordId={recordId}
      events={events}
      error={error}
      onBack={onBack}
      onAgain={again && (() => void again())}
      againing={againing}
      onCancel={cancel && (() => void cancel())}
      cancelling={isCancelling}
      otherRunningCount={otherRunningCount}
      onNow={() => next.current?.()}
      onNewTab={onNewTab}
    />
  )
}

type ViewProps = {
  recordId?: string
  events: ProgressEvent[]
  /** 진행 알림을 읽지 못한 이유(백엔드 꺼짐 등) */
  error?: string
  onBack?: () => void
  onAgain?: () => void
  /** 다시 분석을 보내는 중이면 버튼을 잠근다 */
  againing?: boolean
  /** 진행 중인 분석 취소 요청 */
  onCancel?: () => void
  cancelling?: boolean
  /** 다른 탭에서 분석 중인 공고 수 */
  otherRunningCount?: number
  /** 끝난 뒤 기다리지 않고 바로 판정 근거 화면으로 */
  onNow?: () => void
  /** 새 공고 탭 열어 병렬 분석 */
  onNewTab?: () => void
}

/** 처리 중 화면의 모양. 진행 알림 목록만 받아 그린다(스토리가 예시 알림으로 쓴다) */
export function JudgingView({
  recordId,
  events,
  error,
  onBack,
  onAgain,
  againing = false,
  onCancel,
  cancelling = false,
  otherRunningCount = 0,
  onNow,
  onNewTab,
}: ViewProps) {
  const view = progressView(events)
  const doneCount = view.steps.filter((s) => s.state === 'done').length
  const hasCurrent = view.steps.some((s) => s.state === 'current')
  // 동시 분석 수(기본 2건)를 넘겨 시작한 기록은 1단계(근거 준비) 직후 스레드풀 대기열에 머문다
  const queued = Boolean(recordId && !view.done && !view.failed && !view.cancelled && otherRunningCount > 0 && doneCount === 1 && !hasCurrent)
  const back = onBack && (
    <Button onClick={onBack} icon={<ArrowLeft aria-hidden size={16} />}>
      3단계로
    </Button>
  )

  return (
    <StepFrame
      step="judge"
      note="처리 중"
      footer={
        <StepBar
          summary={
            <p role="status">
              {!recordId ? (
                '분석을 시작한 기록이 없습니다'
              ) : view.cancelled ? (
                '분석이 취소되었습니다'
              ) : view.failed ? (
                '분석이 실패했습니다'
              ) : view.done ? (
                '분석을 마쳤습니다 · 잠시 후 판정 근거 화면으로 이동합니다'
              ) : cancelling ? (
                '분석 취소를 요청했습니다 · 중단 대기 중'
              ) : queued ? (
                `앞선 분석 ${otherRunningCount}건이 끝나면 차례대로 시작됩니다`
              ) : view.steps.length === 0 ? (
                '분석을 준비하는 중'
              ) : (
                <>
                  분석 중 · 단계 <BarNum>{doneCount}</BarNum>
                  <span className="font-mono text-ink-3"> / {view.steps.length}</span> · 끝나면 판정 근거 화면으로 넘어갑니다
                </>
              )}
            </p>
          }
          actions={
            recordId && !view.done && !view.failed && !view.cancelled && (onCancel || onNewTab) ? (
              <>
                {onCancel && (
                  <Button onClick={onCancel} disabled={cancelling} icon={<X aria-hidden size={15} />}>
                    {cancelling ? '취소 요청됨' : '분석 취소'}
                  </Button>
                )}
                {onNewTab && (
                  <Button onClick={onNewTab} icon={<Plus aria-hidden size={15} />}>
                    다른 공고 병렬 분석
                  </Button>
                )}
              </>
            ) : undefined
          }
        />
      }
    >
      {/* 3단계의 두 칸을 합친 폭으로 위에서부터 그린다. 가운데 좁은 상자로 줄어들면 3단계에서 넘어올 때 화면이 갑자기 작아 보인다 */}
      <WorkArea layout="page">
        <div className="flex w-full min-w-0 flex-col gap-3">
          {!recordId && (
            <Callout kind="empty" title="분석을 시작한 기록이 없습니다" action={back}>
              3단계에서 공고 파일을 올리고 "적합 판정 시작"을 누르면 여기에서 진행이 보입니다.
            </Callout>
          )}
          {view.cancelled && (
            <Callout
              kind="note"
              title="분석이 취소되었습니다"
              action={
                onAgain || back ? (
                  <div className="flex flex-wrap items-center gap-2">
                    {onAgain && (
                      <Button onClick={onAgain} disabled={againing} icon={<RotateCw aria-hidden size={15} />}>
                        {againing ? '다시 분석을 시작하는 중' : '같은 파일로 다시 분석'}
                      </Button>
                    )}
                    {back}
                  </div>
                ) : undefined
              }
            >
              진행 중이던 분석을 멈췄습니다. 같은 파일로 다시 분석하거나 3단계로 돌아갈 수 있습니다.
            </Callout>
          )}
          {view.failed && (
            <Callout
              kind="error"
              title="분석이 실패했습니다"
              action={
                onAgain || back ? (
                  <div className="flex flex-wrap items-center gap-2">
                    {onAgain && (
                      <Button onClick={onAgain} disabled={againing} icon={<RotateCw aria-hidden size={15} />}>
                        {againing ? '다시 분석을 시작하는 중' : '같은 파일로 다시 분석'}
                      </Button>
                    )}
                    {back}
                  </div>
                ) : undefined
              }
            >
              {view.failed}
            </Callout>
          )}
          {error && (
            <Callout kind="error" title="진행을 읽지 못했습니다">
              {error}
            </Callout>
          )}
          {recordId && cancelling && !view.done && !view.failed && !view.cancelled && (
            <Callout kind="note" title={queued ? '취소를 요청했습니다 · 차례가 오면 바로 중단됩니다' : '분석 취소를 요청했습니다'}>
              {queued
                ? `다른 공고 ${otherRunningCount}건이 먼저 분석 중이라 대기열에 있습니다. 앞선 분석이 끝나면 실행하지 않고 바로 취소 처리되며, 다른 탭으로 이동해도 취소 요청은 유지됩니다.`
                : '진행 중이던 AI 요청을 멈추는 중입니다. 잠시 후 취소 상태로 바뀌며 다른 탭으로 이동해도 취소 요청은 유지됩니다.'}
            </Callout>
          )}
          {queued && !cancelling && (
            <Callout kind="note" title="앞선 분석이 끝나면 차례대로 시작됩니다">
              다른 공고 {otherRunningCount}건이 먼저 분석 중입니다. 내 컴퓨터 설정의 동시 분석 수에 맞춰 빈 자리가 생기면 이 공고도 자동으로 이어서 분석합니다.
            </Callout>
          )}
          {recordId && view.done && !view.failed && !view.cancelled && <MovingOn delayMs={MOVE_DELAY_MS} onNow={onNow} />}
          {recordId && (
            <AgentProgress
              title={
                view.cancelled
                  ? '분석을 취소했습니다'
                  : view.failed
                    ? '분석을 멈췄습니다'
                    : cancelling && !view.done
                      ? '취소 대기 중'
                      : view.done
                        ? '분석 과정'
                        : 'AI가 공고를 분석하는 중'
              }
              progress={view.bar}
              steps={view.steps.length > 0 ? view.steps : placeholderSteps}
              finished={view.done}
              total={view.total}
            />
          )}
          {recordId && <p className="text-caption text-ink-3">기록 {recordId} · 분석 하나는 보통 몇십 초에서 4분 걸립니다.</p>}
        </div>
      </WorkArea>
    </StepFrame>
  )
}

/** 첫 진행 알림이 오기 전의 줄. 단계 이름은 백엔드가 알려 주므로 번호만 둔다(progress.ts 와 같은 규칙) */
const placeholderSteps = Array.from({ length: EXPECTED_STAGES }, (_, i) =>
  i === 0 ? { label: '분석 준비', state: 'current' as const } : { label: `${i + 1}단계`, state: 'waiting' as const },
)
