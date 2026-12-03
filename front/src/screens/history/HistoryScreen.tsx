import { ArrowRight, RotateCw, Trash2 } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { analyzeAgain } from '../../app/again'
import { ensureReady, NotReady } from '../../app/ready'
import { removeRecordStamps } from '../../app/recordStamps'
import { useSettingsModal } from '../../app/settingsModal'
import { PageFrame } from '../../components/PageFrame'
import { BarNum, BarSep, StepBar, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { deleteRecord, records, startRecords } from '../../data/back/api'
import type { RecordSummary } from '../../data/back/types'
import { startError } from '../upload/start'
import { DeleteConfirmDialog } from './DeleteConfirmDialog'
import { canDelete, countNeedsReview, deleteError, newestFirst, readError, RUNNING } from './records'
import { RecordLog } from './RecordLog'

/** 도는 기록이 있을 때 목록을 다시 읽는 간격 */
const POLL_MS = 3000

type Props = {
  /** 기록을 열 때(판정 근거 또는 처리 중 화면으로) */
  onOpen: (s: RecordSummary) => void
  /** 새 공고 분석 시작 */
  onSearch: () => void
  /** 기록을 삭제했을 때(현재 열려 있던 기록이면 흐름에서 비운다) */
  onDeleted?: (recordIds: string[]) => void
}

/** 분석 기록(GET /records). 작업 폴더의 history/ 에 쌓인 기록을 최근 것부터 보여 준다(팀이 같은 작업 폴더를 쓰면 팀의 기록).
 *  기록마다 상태, 자동 판정, 사람의 최종 판정, 분석에 걸린 시간. 누르면 판정 근거를 열고, 단건 · 다중 선택으로 삭제할 수 있다. */
export function HistoryScreen({ onOpen, onSearch, onDeleted }: Props) {
  const { openSettings } = useSettingsModal()
  const [list, setList] = useState<RecordSummary[]>()
  const [error, setError] = useState<string>()
  const [notReady, setNotReady] = useState(false)
  const [actingId, setActingId] = useState<string>()
  const [selected, setSelected] = useState<string[]>([])
  const [confirmTargets, setConfirmTargets] = useState<RecordSummary[]>([])
  const [deleting, setDeleting] = useState(false)
  const [deleteErr, setDeleteErr] = useState<string>()

  const load = useCallback(async () => {
    try {
      setList(newestFirst(await records()))
      setError(undefined)
      setNotReady(false)
    } catch (e) {
      setError(readError(e))
    }
  }, [])

  useEffect(() => {
    let stop = false
    records()
      .then((r) => !stop && setList(newestFirst(r)))
      .catch((e: unknown) => !stop && setError(readError(e)))
    return () => {
      stop = true
    }
  }, [])

  // 도는 기록이 있으면 끝날 때까지 몇 초마다 다시 읽는다
  const running = list?.some((s) => s.status === RUNNING) ?? false
  useEffect(() => {
    if (!running) return
    const timer = window.setInterval(() => void load(), POLL_MS)
    return () => window.clearInterval(timer)
  }, [running, load])

  const deletableIds = new Set((list ?? []).filter(canDelete).map((s) => s.record.record_id))
  const validSelected = selected.filter((id) => deletableIds.has(id))
  const selectedRecords = (list ?? []).filter((s) => validSelected.includes(s.record.record_id))

  const toggle = (id: string) =>
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]))

  const toggleAll = () => {
    const all = [...deletableIds]
    setSelected(all.length > 0 && validSelected.length === all.length ? [] : all)
  }

  const requestDelete = (targets: RecordSummary[]) => {
    if (targets.length === 0) return
    setDeleteErr(undefined)
    setConfirmTargets(targets)
  }

  const startWaiting = async (s: RecordSummary) => {
    setActingId(s.record.record_id)
    setError(undefined)
    setNotReady(false)
    try {
      await ensureReady()
      await startRecords({ record_ids: [s.record.record_id] })
      onOpen({ ...s, status: RUNNING })
    } catch (e) {
      setError(startError(e))
      setNotReady(e instanceof NotReady)
    } finally {
      setActingId(undefined)
    }
  }

  const reanalyzeOld = async (s: RecordSummary) => {
    setActingId(s.record.record_id)
    setError(undefined)
    setNotReady(false)
    try {
      const nextId = await analyzeAgain(s.record.record_id)
      onOpen({
        ...s,
        record: { ...s.record, record_id: nextId },
        status: RUNNING,
        automatic_verdict: null,
        final_verdict: null,
        reviewed_by: '',
        seconds: null,
      })
    } catch (e) {
      setError(startError(e))
      setNotReady(e instanceof NotReady)
    } finally {
      setActingId(undefined)
    }
  }

  const confirmDelete = async () => {
    if (confirmTargets.length === 0) return
    setDeleting(true)
    setDeleteErr(undefined)
    const removed: string[] = []
    const remaining: RecordSummary[] = []
    let firstError: string | undefined
    for (const s of confirmTargets) {
      const id = s.record.record_id
      try {
        await deleteRecord(id, s.status === RUNNING)
        removeRecordStamps(id)
        removed.push(id)
      } catch (e) {
        remaining.push(s)
        if (!firstError) firstError = deleteError(e)
      }
    }
    if (removed.length > 0) {
      const removedSet = new Set(removed)
      setList((prev) => prev?.filter((s) => !removedSet.has(s.record.record_id)))
      setSelected((prev) => prev.filter((id) => !removedSet.has(id)))
      onDeleted?.(removed)
    }
    setDeleting(false)
    if (remaining.length === 0) {
      setConfirmTargets([])
    } else {
      setConfirmTargets(remaining)
      setDeleteErr(firstError)
    }
  }

  const count = list?.length ?? 0
  return (
    <PageFrame
      title="분석 기록"
      description="지금까지 분석한 공고입니다. 작업 폴더를 팀이 같이 쓰면 팀원의 기록도 함께 보입니다. 누르면 판정 근거를 열고, 불필요한 기록은 삭제할 수 있습니다."
      figure={list && { label: '기록', value: <span className="font-mono">{count}</span> }}
      tabBar="detached"
      footer={
        <StepBar
          summary={
            <p role="status">
              {!list ? (
                error ? '기록을 읽지 못했습니다' : '기록을 불러오는 중'
              ) : (
                <>
                  기록 <BarNum>{count}</BarNum>건
                  <BarSep />
                  최종 판정 대기 <BarNum>{countNeedsReview(list)}</BarNum>건
                  {validSelected.length > 0 && (
                    <>
                      <BarSep />
                      선택 <BarNum>{validSelected.length}</BarNum>건{' '}
                      <button
                        type="button"
                        onClick={() => setSelected([])}
                        className="ml-1 text-caption font-semibold text-ink-2 underline underline-offset-2 hover:text-ink"
                      >
                        선택 해제
                      </button>
                    </>
                  )}
                </>
              )}
            </p>
          }
          actions={
            <>
              {validSelected.length > 0 && (
                <Button onClick={() => requestDelete(selectedRecords)} icon={<Trash2 aria-hidden size={15} />}>
                  선택 삭제 ({validSelected.length})
                </Button>
              )}
              <Button onClick={() => void load()} icon={<RotateCw aria-hidden size={15} />}>
                새로고침
              </Button>
              <Button variant="primary" onClick={onSearch} trailingIcon={<ArrowRight aria-hidden size={17} />}>
                새 공고 분석
              </Button>
            </>
          }
        />
      }
    >
      <WorkArea layout="page">
        <div className="flex w-full max-w-[1200px] flex-col gap-3">
          {error && (
            <Callout
              kind="error"
              title="작업을 처리하지 못했습니다"
              action={notReady ? <Button onClick={() => openSettings('setup')}>설정에서 확인</Button> : <Button onClick={() => void load()}>다시 시도</Button>}
            >
              {error}
            </Callout>
          )}
          {list && count === 0 && (
            <Callout kind="empty" title="아직 분석한 기록이 없습니다" action={<Button onClick={onSearch}>새 공고 분석</Button>}>
              1단계에서 공고를 찾거나 3단계에서 공고 파일을 직접 올려 분석하면 여기에 쌓입니다.
            </Callout>
          )}
          {list && count > 0 && (
            <RecordLog
              list={list}
              onOpen={onOpen}
              onStartRecord={(s) => void startWaiting(s)}
              onReanalyze={(s) => void reanalyzeOld(s)}
              actingId={actingId}
              selected={validSelected}
              onToggle={toggle}
              onToggleAll={toggleAll}
              onDelete={(s) => requestDelete([s])}
              deletingIds={deleting ? confirmTargets.map((s) => s.record.record_id) : []}
            />
          )}
        </div>
      </WorkArea>
      <DeleteConfirmDialog
        targets={confirmTargets}
        busy={deleting}
        error={deleteErr}
        onClose={() => {
          setConfirmTargets([])
          setDeleteErr(undefined)
        }}
        onConfirm={() => void confirmDelete()}
      />
    </PageFrame>
  )
}
