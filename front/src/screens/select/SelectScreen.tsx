import { ArrowLeft, ArrowRight, Check, Download, FileText, LoaderCircle, TriangleAlert } from 'lucide-react'
import { useMemo, useState } from 'react'
import { ensureReady, NotReady } from '../../app/ready'
import { useSettingsModal } from '../../app/settingsModal'
import { NoticeLog } from '../../components/NoticeLog'
import { BarNum, BarSep, StepBar, StepFrame, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { StateText } from '../../components/ui/StateText'
import { downloadNotice } from '../../data/api'
import { startRecords } from '../../data/back/api'
import { sampleReceived } from '../../data/mock/search'
import type { DownloadResult, FoundNotice } from '../../data/types'
import { startError } from '../upload/start'
import {
  checkDisabledReason,
  DOWNLOAD_CONCURRENCY,
  downloadErrorMessage,
  isDefaultCandidate,
  type OpenNoticeState,
  readableFiles,
  runWithConcurrency,
  type SelectBatchItem,
  uploadSelectBatch,
} from './batch'
import { NoticeDetail } from './NoticeDetail'

type Props = {
  shortlist: FoundNotice[]
  picked?: FoundNotice
  onPick?: (noticeId: string) => void
  downloads?: Record<string, DownloadResult>
  onDownloaded?: (noticeId: string, d: DownloadResult) => void
  /** 이미 다른 탭에 열려 있거나 분석 중인 공고 상태(noticeId → 상태) */
  openNotices?: Record<string, OpenNoticeState>
  onBack?: () => void
  onNext?: (n: FoundNotice) => void
  /** 2단계에서 여러 공고를 병렬 분석으로 시작했을 때(공고마다 크롬 탭 생성 후 4단계로 전환) */
  onBatchStarted?: (items: SelectBatchItem[]) => void
}

type BatchPhase = 'downloading' | 'uploading' | 'starting'

/** 2단계 공고 선택. 1단계에서 체크한 공고의 원문과 첨부를 확인하고,
 *  단건은 3단계(파일 업로드)로, 2건 이상 체크 시에는 자동 병렬 다운로드 후 바로 4단계 병렬 분석으로 넘긴다.
 *  파일은 수집기(collector/)가 '공고명_마감일' 폴더에 받는다. */
export function SelectScreen({
  shortlist,
  picked,
  onPick,
  downloads = {},
  onDownloaded,
  openNotices = {},
  onBack,
  onNext,
  onBatchStarted,
}: Props) {
  const { openSettings } = useSettingsModal()
  const [busyIds, setBusyIds] = useState<string[]>([])
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [checkedIds, setCheckedIds] = useState<string[]>([])
  const [batchPhase, setBatchPhase] = useState<BatchPhase>()
  const [batchProgress, setBatchProgress] = useState<{ done: number; total: number }>()
  const [batchError, setBatchError] = useState<string>()
  const [notReady, setNotReady] = useState(false)
  // 백엔드 등록(POST /records)은 끝났는데 시작(POST /records/start)이 실패했을 때 재시도하면 같은 기록으로 시작만 한다
  const [createdBatch, setCreatedBatch] = useState<{ key: string; items: SelectBatchItem[] }>()

  const markBusy = (noticeId: string, on: boolean) => {
    setBusyIds((prev) => (on ? (prev.includes(noticeId) ? prev : [...prev, noticeId]) : prev.filter((id) => id !== noticeId)))
  }

  const downloadOne = async (n: FoundNotice): Promise<DownloadResult> => {
    markBusy(n.noticeId, true)
    setErrors((prev) => ({ ...prev, [n.noticeId]: '' }))
    try {
      const res: DownloadResult = n.sample
        ? // 예시 결과: 수집기가 없어 받지 않고, 예시 공고를 찾은 날(sampleCapturedAt) 받아 둔 파일 목록을 보여 준다
          { folder: '', saved: [], skipped: [], failed: [], files: sampleReceived[n.noticeId] ?? [] }
        : await downloadNotice(n)
      onDownloaded?.(n.noticeId, res)
      return res
    } catch (e) {
      const msg = downloadErrorMessage(e)
      setErrors((prev) => ({ ...prev, [n.noticeId]: msg }))
      throw new Error(`${n.title}: ${msg}`)
    } finally {
      markBusy(n.noticeId, false)
    }
  }

  const downloadMany = async (targets: FoundNotice[]) => {
    const latest = new Map<string, DownloadResult>()
    const failed: string[] = []
    let done = 0
    setBatchProgress({ done: 0, total: targets.length })
    await runWithConcurrency(targets, DOWNLOAD_CONCURRENCY, async (n) => {
      try {
        const res = await downloadOne(n)
        latest.set(n.noticeId, res)
      } catch (e) {
        failed.push(e instanceof Error ? e.message : String(e))
      } finally {
        done += 1
        setBatchProgress({ done, total: targets.length })
      }
    })
    return { latest, failed }
  }

  // shortlist 에 없거나 체크 불가 상태로 바뀐 공고는 유효 선택에서 자동으로 제외한다
  const validCheckedIds = useMemo(
    () =>
      checkedIds.filter((id) => {
        const n = shortlist.find((x) => x.noticeId === id)
        return Boolean(n && !checkDisabledReason(n, downloads[id], openNotices[id]))
      }),
    [checkedIds, downloads, openNotices, shortlist],
  )

  const checkedNotices = useMemo(
    () => shortlist.filter((n) => validCheckedIds.includes(n.noticeId)),
    [shortlist, validCheckedIds],
  )

  const defaultCandidates = useMemo(
    () => shortlist.filter((n) => isDefaultCandidate(n, downloads[n.noticeId], openNotices[n.noticeId])),
    [downloads, openNotices, shortlist],
  )

  const allDefaultChecked =
    defaultCandidates.length > 0 && defaultCandidates.every((n) => validCheckedIds.includes(n.noticeId))

  const toggleCheck = (n: FoundNotice) => {
    if (checkDisabledReason(n, downloads[n.noticeId], openNotices[n.noticeId])) return
    setBatchError(undefined)
    setNotReady(false)
    setCheckedIds((prev) => (prev.includes(n.noticeId) ? prev.filter((id) => id !== n.noticeId) : [...prev, n.noticeId]))
  }

  const toggleAll = () => {
    setBatchError(undefined)
    setNotReady(false)
    setCheckedIds(allDefaultChecked ? [] : defaultCandidates.map((n) => n.noticeId))
  }

  const received = (n: FoundNotice) => downloads[n.noticeId]?.files.length ?? 0
  const readableReceived = (n: FoundNotice) => readableFiles(downloads[n.noticeId]).length
  const doneCount = shortlist.filter((n) => received(n) > 0).length

  const pendingDownloads = checkedNotices.filter((n) => received(n) === 0)
  const batchBusy = batchPhase !== undefined
  const anyBusy = batchBusy || busyIds.length > 0
  const batchMode = checkedNotices.length >= 2

  // 단건 모드 대상: 체크 1건이면 그 공고, 체크 0건이면 오른쪽에 열어 둔 공고(picked)
  const singleTarget = checkedNotices.length === 1 ? checkedNotices[0] : picked
  const singleReady = Boolean(singleTarget && readableReceived(singleTarget) > 0)

  const runToolbarBatchDownload = async () => {
    if (pendingDownloads.length === 0 || anyBusy) return
    setBatchError(undefined)
    setNotReady(false)
    setBatchPhase('downloading')
    try {
      const { failed } = await downloadMany(pendingDownloads)
      if (failed.length > 0) {
        setBatchError(`일부 공고의 첨부파일을 받지 못했습니다: ${failed.join(' · ')}`)
      }
    } finally {
      setBatchPhase(undefined)
      setBatchProgress(undefined)
    }
  }

  const runBatchAnalysis = async () => {
    if (checkedNotices.length < 2 || anyBusy) return
    setBatchError(undefined)
    setNotReady(false)
    try {
      // 회사 자료 기초 정리·로그인·자료 폴더가 준비되지 않았으면 다운로드 전에 바로 막는다
      setBatchPhase('starting')
      setBatchProgress(undefined)
      await ensureReady()

      // 1) 아직 첨부파일을 안 받은 공고가 섞여 있으면 먼저 병렬로 내려받는다
      const downloadMap: Record<string, DownloadResult> = { ...downloads }
      const toDownload = checkedNotices.filter((n) => (downloadMap[n.noticeId]?.files.length ?? 0) === 0)
      if (toDownload.length > 0) {
        setBatchPhase('downloading')
        const { latest, failed } = await downloadMany(toDownload)
        for (const [id, res] of latest.entries()) downloadMap[id] = res
        if (failed.length > 0) {
          setBatchError(`첨부파일을 받지 못한 공고가 있어 분석을 시작하지 않았습니다. 해당 공고를 체크 해제하거나 다시 시도해 주세요. (${failed.join(' · ')})`)
          return
        }
      }

      // 2) 받은 파일 중 분석 가능 파일이 0개인 공고가 있으면 안전하게 중단한다
      const unreadable = checkedNotices.filter((n) => readableFiles(downloadMap[n.noticeId]).length === 0)
      if (unreadable.length > 0) {
        const names = unreadable.map((n) => n.title).join(', ')
        setBatchError(`분석할 수 있는 파일(HWP·HWPX·PDF·DOCX·XLSX·XLSM·TXT)이 없는 공고가 있어 시작하지 않았습니다: ${names}`)
        return
      }

      // 3) 공고별 파일 등록(POST /records) — 직전 등록이 같은 묶음이면 재사용
      const uploadTargets = checkedNotices.map((notice) => ({ notice, files: readableFiles(downloadMap[notice.noticeId]) }))
      const batchKey = uploadTargets
        .map(({ notice, files }) => `${notice.noticeId}:${files.map((f) => `${f.name}@${f.size}`).join(',')}`)
        .join('\n')

      let created = createdBatch?.key === batchKey ? createdBatch.items : undefined
      if (!created) {
        setBatchPhase('uploading')
        created = await uploadSelectBatch(uploadTargets, (done, total) => setBatchProgress({ done, total }))
        setCreatedBatch({ key: batchKey, items: created })
      }

      // 4) 백엔드 병렬 분석 시작(POST /records/start)
      setBatchPhase('starting')
      setBatchProgress(undefined)
      await startRecords({ record_ids: created.map((item) => item.record.record_id) })
      setCreatedBatch(undefined)
      setCheckedIds([])
      onBatchStarted?.(created)
    } catch (e) {
      setBatchError(startError(e))
      setNotReady(e instanceof NotReady)
    } finally {
      setBatchPhase(undefined)
      setBatchProgress(undefined)
    }
  }

  const batchStatusText =
    batchPhase === 'downloading'
      ? `선택한 공고 첨부파일을 병렬로 내려받는 중${batchProgress ? ` (${batchProgress.done}/${batchProgress.total})` : ''}`
      : batchPhase === 'uploading'
        ? `분석 백엔드에 공고 파일을 등록하는 중${batchProgress ? ` (${batchProgress.done}/${batchProgress.total})` : ''}`
        : batchPhase === 'starting'
          ? '병렬 분석을 시작하는 중'
          : undefined

  return (
    <StepFrame
      step="select"
      note={batchMode ? `병렬 ${checkedNotices.length}건 선택` : picked ? picked.noticeId : undefined}
      footer={
        <StepBar
          summary={
            <p role="status">
              {batchStatusText ? (
                batchStatusText
              ) : batchMode ? (
                <>
                  병렬 선택 <BarNum>{checkedNotices.length}</BarNum>건
                  <BarSep />
                  {pendingDownloads.length > 0 ? (
                    <>
                      아직 안 받은 <BarNum>{pendingDownloads.length}</BarNum>건은 시작 시 자동으로 먼저 내려받습니다
                    </>
                  ) : (
                    '모두 첨부 수신 완료 · 바로 4단계 병렬 분석을 시작합니다'
                  )}
                </>
              ) : (
                <>
                  살펴볼 공고 <BarNum>{shortlist.length}</BarNum>건
                  <BarSep />
                  첨부를 받은 공고 <BarNum>{doneCount}</BarNum>건
                  {singleTarget && !singleReady ? (
                    <>
                      <BarSep />
                      {received(singleTarget) > 0
                        ? '받은 파일 중 분석할 수 있는 형식(HWP·HWPX·PDF·DOCX·XLSX·XLSM·TXT)이 없습니다'
                        : '고른 공고의 첨부파일을 받으면 3단계로 넘어갈 수 있습니다'}
                    </>
                  ) : (
                    shortlist.length >= 2 && (
                      <>
                        <BarSep />
                        2건 이상 체크하면 바로 병렬 분석을 시작할 수 있습니다
                      </>
                    )
                  )}
                </>
              )}
            </p>
          }
          actions={
            <>
              <Button onClick={onBack} disabled={batchBusy} icon={<ArrowLeft aria-hidden size={16} />}>
                1단계로
              </Button>
              {batchMode ? (
                <Button
                  variant="primary"
                  disabled={anyBusy}
                  onClick={() => void runBatchAnalysis()}
                  trailingIcon={
                    batchBusy ? <LoaderCircle aria-hidden size={17} className="animate-spin" /> : <ArrowRight aria-hidden size={17} />
                  }
                >
                  {batchBusy ? '병렬 분석 시작 중' : `${checkedNotices.length}건 병렬 분석 시작`}
                </Button>
              ) : (
                <Button
                  variant="primary"
                  disabled={!singleReady || anyBusy}
                  onClick={() => singleTarget && onNext?.(singleTarget)}
                  trailingIcon={<ArrowRight aria-hidden size={17} />}
                >
                  이 공고로 파일 업로드
                </Button>
              )}
            </>
          }
        />
      }
    >
      <WorkArea layout="split" scroll={false}>
        <div className="flex min-h-0 min-w-0 flex-col gap-3">
          {picked?.sample && (
            <Callout kind="note" title="예시 결과입니다">
              수집기에 연결되지 않아 1단계에서 예시 공고를 골랐습니다. 첨부파일은 실제로 받지 않고, 받아 둔 파일 목록만 보여 줍니다.
            </Callout>
          )}
          {picked?.source === 'demo' && (
            <Callout kind="note" title="데모 · 가상 공고입니다">
              수집기의 시연용 가상 데이터입니다. 받는 첨부파일도 내용이 비어 있는 시연용 파일입니다.
            </Callout>
          )}
          {batchError && (
            <Callout
              kind="error"
              title="병렬 작업을 진행하지 못했습니다"
              action={notReady ? <Button onClick={() => openSettings('setup')}>설정에서 확인</Button> : undefined}
            >
              {batchError}
            </Callout>
          )}
          <NoticeLog
            label="살펴볼 공고"
            items={shortlist}
            mode="pick-check"
            selected={picked ? [picked.noticeId] : []}
            onPress={(n) => onPick?.(n.noticeId)}
            checked={validCheckedIds}
            onCheck={toggleCheck}
            checkDisabled={(n) => checkDisabledReason(n, downloads[n.noticeId], openNotices[n.noticeId])}
            checksLocked={batchBusy}
            toolbar={
              shortlist.length > 0 && (
                <div className="flex flex-col border-b border-rule">
                  <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2">
                    <div className="flex flex-wrap items-center gap-2.5 text-caption text-ink-2">
                      <span>
                        병렬 선택 <strong className="font-mono font-semibold text-track-ink">{checkedNotices.length}</strong>건
                      </span>
                      {defaultCandidates.length > 0 && (
                        <>
                          <span aria-hidden className="text-rule">
                            |
                          </span>
                          <button
                            type="button"
                            disabled={anyBusy}
                            onClick={toggleAll}
                            className="font-semibold text-ink-2 underline underline-offset-2 hover:text-ink disabled:cursor-not-allowed disabled:opacity-45"
                          >
                            {allDefaultChecked
                              ? '선택 모두 해제'
                              : `선택 가능 공고 모두 선택 (${defaultCandidates.length}건)`}
                          </button>
                        </>
                      )}
                    </div>
                    <Button
                      size="sm"
                      disabled={anyBusy || pendingDownloads.length === 0}
                      onClick={() => void runToolbarBatchDownload()}
                      icon={
                        batchPhase === 'downloading' ? (
                          <LoaderCircle aria-hidden size={14} className="animate-spin" />
                        ) : (
                          <Download aria-hidden size={14} />
                        )
                      }
                    >
                      {pendingDownloads.length > 0
                        ? `미수신 ${pendingDownloads.length}건 일괄 받기`
                        : checkedNotices.length > 0
                          ? '선택 공고 모두 받음'
                          : '선택 첨부파일 받기'}
                    </Button>
                  </div>
                  {batchStatusText && (
                    <div className="flex items-center justify-between gap-2 border-t border-rule bg-track-soft px-4 py-1.5 text-caption font-semibold text-track-ink">
                      <span className="inline-flex items-center gap-1.5">
                        <LoaderCircle aria-hidden size={13} strokeWidth={2.5} className="animate-spin" />
                        {batchStatusText}
                      </span>
                      {batchProgress && (
                        <span className="font-mono">
                          {batchProgress.done}/{batchProgress.total}
                        </span>
                      )}
                    </div>
                  )}
                </div>
              )
            }
            status={(n) => {
              if (busyIds.includes(n.noticeId))
                return (
                  <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-caption font-semibold text-track-ink">
                    <LoaderCircle aria-hidden size={12} strokeWidth={2.5} className="animate-spin" />
                    받는 중
                  </span>
                )
              const tabState = openNotices[n.noticeId]
              if (tabState === 'running')
                return (
                  <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-caption font-semibold text-track-ink">
                    <LoaderCircle aria-hidden size={12} strokeWidth={2.5} className="animate-spin" />
                    다른 탭에서 분석 중
                  </span>
                )
              if (tabState === 'done')
                return (
                  <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-caption font-semibold text-ink-2">
                    <Check aria-hidden size={12} strokeWidth={2.5} />
                    다른 탭 분석 완료
                  </span>
                )
              if (tabState === 'open')
                return (
                  <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-caption font-semibold text-ink-2">
                    <FileText aria-hidden size={12} strokeWidth={2} className="text-ink-3" />
                    {received(n) > 0 ? `다른 탭 열림 · 파일 ${received(n)}개` : '다른 탭에 열림'}
                  </span>
                )
              if (received(n) > 0 && readableReceived(n) === 0)
                return (
                  <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-caption font-semibold text-fail">
                    <TriangleAlert aria-hidden size={12} strokeWidth={2.25} />
                    읽을 파일 없음
                  </span>
                )
              return received(n) > 0 ? (
                <StateText tone="plain">받음 · 파일 {received(n)}개</StateText>
              ) : (
                <StateText tone="dim">아직 받지 않음</StateText>
              )
            }}
            empty="1단계에서 체크한 공고가 없습니다. 1단계로 돌아가 살펴볼 공고를 체크하세요."
          />
        </div>
        <div className="relative min-h-0 overflow-y-auto">
          {picked ? (
            <NoticeDetail
              notice={picked}
              download={downloads[picked.noticeId]}
              busy={busyIds.includes(picked.noticeId)}
              error={errors[picked.noticeId] || undefined}
              sample={picked.sample}
              onDownload={() => void downloadOne(picked).catch(() => {})}
            />
          ) : (
            <Callout kind="empty" title="고른 공고가 없습니다">
              왼쪽 목록에서 공고를 누르면 공고 정보와 첨부파일이 여기에 나옵니다.
            </Callout>
          )}
        </div>
      </WorkArea>
    </StepFrame>
  )
}
