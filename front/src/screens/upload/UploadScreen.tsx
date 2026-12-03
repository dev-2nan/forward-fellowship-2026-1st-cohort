import { ArrowLeft, ArrowRight, LoaderCircle } from 'lucide-react'
import { useEffect, useState } from 'react'
import { fileExtension, fileFormat, kb } from '../../app/format'
import { FileDrop, type UploadFile } from '../../components/FileDrop'
import { BarNum, BarSep, StepBar, StepFrame, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import type { HistoryRecord } from '../../data/back/types'
import type { FoundNotice, ReceivedFile } from '../../data/types'
import { ChosenNotice } from './ChosenNotice'
import { FolderBatchCard } from './FolderBatchCard'
import { ensureReady, NotReady } from '../../app/ready'
import { useSettingsModal } from '../../app/settingsModal'
import { startAnalysis, startError, uploadFiles } from './start'

const UNSUPPORTED = '받지 않는 형식 · HWP, HWPX, PDF, DOCX, XLSX, XLSM, TXT만'
const EMPTY_FILE = '빈 파일(0B)은 분석할 수 없습니다'

/** 화면 목록의 파일 한 줄. local 이 있으면 직접 올린 파일, 없으면 수집기에서 받은 파일(이름만 안다) */
type Entry = UploadFile & { local?: File }

const entry = (name: string, size: number, from: '수집기에서 받음' | '직접 올림', local?: File): Entry => {
  const format = fileFormat(name)
  if (!format) return { name, unsupportedLabel: fileExtension(name), size: kb(size), state: 'error', note: UNSUPPORTED, local }
  if (size <= 0) return { name, format, size: kb(size), state: 'error', note: EMPTY_FILE, local }
  return { name, format, size: kb(size), state: 'ready', note: from, local }
}

type Props = {
  /** 2단계에서 고른 공고. 오른쪽 칸과 기록 이름에 쓰고, 수집기 파일을 이 공고의 폴더에서 받아 온다 */
  notice?: FoundNotice
  /** 2단계에서 수집기가 받아 둔 공고 파일 */
  received?: ReceivedFile[]
  /** 2단계에서 받은 파일을 모두 뺐을 때 이전 공고 연결을 해제한다 */
  onDetachNotice?: () => void
  /** 분석을 시작했으면 기록 번호 · 실제 기록 이름 · 파일 수를 알린다(4·5단계가 이 기록을 본다) */
  onStarted?: (recordId: string, recordName: string, fileCount: number) => void
  /** 폴더 일괄 병렬 분석으로 여러 기록을 시작했을 때 */
  onBatchStarted?: (created: HistoryRecord[]) => void
  /** 이전 화면으로 돌아갈 때(2단계에서 왔으면 2단계로, 직접 진입했으면 시작 화면으로) */
  onBack?: () => void
  backLabel?: string
  onNext?: () => void
}

/** 파일 이름에서 확장자만 떼어 기본 공고명으로 쓴다 */
const fileStem = (name: string) => name.replace(/\.[^.]+$/, '')

/** 3단계 공고 파일 업로드. 목록에 남은 파일을 분석 백엔드(bidkit)에 올리고 분석을 시작한 뒤 4단계 처리 중으로 넘어간다.
 *  백엔드는 분석을 시작한 뒤에 파일을 읽으므로, 여기서는 파일을 읽지 않고 "올릴 준비"로만 둔다. */
export function UploadScreen({ notice, received, onDetachNotice, onStarted, onBatchStarted, onBack, backLabel = '시작 화면으로', onNext }: Props) {
  const { openSettings } = useSettingsModal()
  // 예시 공고(수집기 미연결)의 파일은 실제로 받지 않아 올릴 수 없다. 숨기지 않고 오류로 남긴다
  const [files, setFiles] = useState<Entry[]>(() =>
    (received ?? []).map((f) =>
      notice?.sample
        ? { name: f.name, format: fileFormat(f.name), unsupportedLabel: fileFormat(f.name) ? undefined : fileExtension(f.name), size: kb(f.size), state: 'error', note: '예시 공고 · 실제로 받지 않은 파일이라 올릴 수 없음' }
        : entry(f.name, f.size, '수집기에서 받음'),
    ),
  )
  const [customTitle, setCustomTitle] = useState('')
  const [busy, setBusy] = useState<'upload' | 'start'>()
  const [error, setError] = useState<string>()
  // 준비가 안 돼 막았으면 안내에 "설정에서 확인" 버튼을 붙인다
  const [notReady, setNotReady] = useState(false)
  // 올리기는 됐는데 분석 시작이 거절됐을 때(로그인 필요 등) 다시 누르면 같은 기록으로 시작만 한다. 목록이나 이름이 바뀌면 버린다
  const [uploaded, setUploaded] = useState<{ id: string; key: string }>()

  const ready = files.filter((f) => f.state === 'ready')
  const failed = files.filter((f) => f.state === 'error')
  const hasCollectorFile = files.some((f) => !f.local)
  const effectiveNotice = notice && hasCollectorFile ? notice : undefined
  const defaultTitle = ready[0] ? fileStem(ready[0].name) : ''
  const recordName = effectiveNotice ? effectiveNotice.title : customTitle.trim() || defaultTitle
  const uploadKey = `${recordName}\n${ready.map((f) => f.name).join('\n')}`

  // 2단계 공고가 연결돼 있는데 수집기 파일이 하나도 없으면(예: 새로고침 등) 상단 공고명까지 즉시 초기화한다
  useEffect(() => {
    if (notice && !hasCollectorFile) onDetachNotice?.()
  }, [notice, hasCollectorFile, onDetachNotice])

  const add = (picked: File[]) => {
    const added = picked.map((f) => entry(f.name, f.size, '직접 올림', f))
    const next = [...files.filter((p) => !added.some((n) => n.name === p.name)), ...added]
    setFiles(next)
    if (notice && !next.some((f) => !f.local)) onDetachNotice?.()
    // 목록이 바뀌면 앞서 올린 기록을 다시 쓰지 않는다(같은 이름의 다른 파일로 바꿨을 수 있다)
    setUploaded(undefined)
    setError(undefined)
  }
  const remove = (name: string) => {
    const next = files.filter((f) => f.name !== name)
    setFiles(next)
    // 2단계에서 받은 공고 파일이 하나도 남지 않으면 이전 공고명 연결을 즉시 해제한다
    if (notice && !next.some((f) => !f.local)) onDetachNotice?.()
    // 문서를 모두 비우면 직접 입력한 공고명도 함께 초기화한다
    if (next.length === 0) setCustomTitle('')
    setUploaded(undefined)
    setError(undefined)
  }

  const start = async () => {
    setError(undefined)
    setNotReady(false)
    try {
      // 회사 자료 기초 정리가 없거나 도는 중이면 회사 자료와 비교하지 못한 판정이 나오므로 올리기 전에 막는다
      setBusy('start')
      await ensureReady()
      let id = uploaded?.key === uploadKey ? uploaded.id : undefined
      if (!id) {
        setBusy('upload')
        // 기록 이름: 2단계 공고 파일이 남아 있으면 공고명, 아니면 직접 입력한 이름(비었으면 첫 파일 이름)
        id = await uploadFiles(recordName, ready, effectiveNotice?.noticeId)
        setUploaded({ id, key: uploadKey })
      }
      setBusy('start')
      await startAnalysis(id)
      onStarted?.(id, recordName, ready.length)
      onNext?.()
    } catch (e) {
      setError(startError(e))
      setNotReady(e instanceof NotReady)
    } finally {
      setBusy(undefined)
    }
  }

  return (
    <StepFrame
      step="upload"
      note={`파일 ${files.length}개`}
      footer={
        <StepBar
          summary={
            <p role="status">
              {busy === 'upload' ? (
                '분석할 파일을 올리는 중'
              ) : busy === 'start' ? (
                '분석을 시작하는 중'
              ) : (
                <>
                  분석할 파일 <BarNum>{ready.length}</BarNum>개
                  {failed.length > 0 && (
                    <>
                      <BarSep />
                      올리지 않는 파일 <BarNum>{failed.length}</BarNum>개
                    </>
                  )}
                </>
              )}
            </p>
          }
          actions={
            <>
              {onBack && (
                <Button onClick={onBack} disabled={busy !== undefined} icon={<ArrowLeft aria-hidden size={16} />}>
                  {effectiveNotice ? '2단계로' : backLabel}
                </Button>
              )}
              <Button
                variant="primary"
                disabled={ready.length === 0 || busy !== undefined}
                onClick={start}
                trailingIcon={busy ? <LoaderCircle aria-hidden size={17} className="animate-spin" /> : <ArrowRight aria-hidden size={17} />}
              >
                적합 판정 시작
              </Button>
            </>
          }
        />
      }
    >
      <WorkArea layout="split">
        <div className="flex min-w-0 flex-col gap-3">
          {error && (
            <Callout
              kind="error"
              title="분석을 시작하지 못했습니다"
              action={notReady ? <Button onClick={() => openSettings('setup')}>설정에서 확인</Button> : undefined}
            >
              {error}
            </Callout>
          )}
          <FileDrop files={files} onFiles={add} onRemove={remove} disabled={busy !== undefined} />
          {files.length === 0 && (
            <Callout kind="empty" title="올릴 파일이 없습니다">
              2단계에서 첨부파일을 받거나, 위 영역에 공고 파일을 끌어 놓으면 여기에 표시됩니다.
            </Callout>
          )}
          {failed.map((f) => (
            <Callout key={f.name} kind="error" title={`${f.name} 파일은 올리지 않습니다`}>
              {f.note}. 이 파일 없이도 판정은 진행되지만, 이 파일에서 나올 요건은 빠집니다.
            </Callout>
          ))}
        </div>
        <div className="flex min-w-0 flex-col gap-3">
          <ChosenNotice
            notice={effectiveNotice}
            customTitle={customTitle}
            defaultTitle={defaultTitle}
            onCustomTitle={(v) => {
              setCustomTitle(v)
              setUploaded(undefined)
            }}
            disabled={busy !== undefined}
          />
          {onBatchStarted && (
            <FolderBatchCard
              onBatchStarted={onBatchStarted}
              disabled={busy !== undefined}
              defaultCollapsed={Boolean(effectiveNotice)}
            />
          )}
        </div>
      </WorkArea>
    </StepFrame>
  )
}
