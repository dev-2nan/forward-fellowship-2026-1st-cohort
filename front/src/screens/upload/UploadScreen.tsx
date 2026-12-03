import { ArrowLeft, ArrowRight, LoaderCircle, TriangleAlert } from 'lucide-react'
import { type ReactNode, useEffect, useState } from 'react'
import { fileExtension, fileFormat, kb } from '../../app/format'
import { ensureReady, NotReady } from '../../app/ready'
import { useSettingsModal } from '../../app/settingsModal'
import { useReadiness } from '../../app/useReadiness'
import { FileDrop, type UploadFile } from '../../components/FileDrop'
import { BarNum, BarSep, StepBar, StepFrame, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import type { HistoryRecord } from '../../data/back/types'
import type { FoundNotice, ReceivedFile } from '../../data/types'
import { ChosenNotice } from './ChosenNotice'
import { FolderPanel } from './FolderPanel'
import { SourcePanel } from './SourcePanel'
import { startAnalysis, startError, uploadFiles } from './start'
import { useFolderBatch } from './useFolderBatch'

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

/** 하단 주요 버튼이 시작할 칸. files: 파일로 공고 1건 · folder: 검토할 공고 폴더의 공고 여러 건 */
type Source = 'files' | 'folder'

type Props = {
  /** 2단계에서 고른 공고. 왼쪽 칸 아래와 기록 이름에 쓰고, 수집기 파일을 이 공고의 폴더에서 받아 온다 */
  notice?: FoundNotice
  /** 2단계에서 수집기가 받아 둔 공고 파일 */
  received?: ReceivedFile[]
  /** 2단계에서 받은 파일을 모두 뺐을 때 이전 공고 연결을 해제한다 */
  onDetachNotice?: () => void
  /** 분석을 시작했으면 기록 번호 · 실제 기록 이름 · 파일 수를 알린다(4·5단계가 이 기록을 본다) */
  onStarted?: (recordId: string, recordName: string, fileCount: number) => void
  /** 폴더의 공고 여러 건을 시작했을 때(공고마다 위쪽 탭으로 연다) */
  onBatchStarted?: (created: HistoryRecord[]) => void
  /** 이전 화면으로 돌아갈 때(2단계에서 왔으면 2단계로, 직접 진입했으면 시작 화면으로) */
  onBack?: () => void
  backLabel?: string
  onNext?: () => void
}

/** 파일 이름에서 확장자만 떼어 기본 공고명으로 쓴다 */
const fileStem = (name: string) => name.replace(/\.[^.]+$/, '')

/** 3단계 공고 파일 업로드. 왼쪽 "파일로 공고 1건", 오른쪽 "폴더의 공고 여러 건" 두 칸 중 머리의 라디오로 고른 쪽을
 *  하단 바의 주요 버튼 하나가 시작한다(위쪽 공고 탭과 겹치지 않게 탭을 쓰지 않음). 파일을 올리면 왼쪽, 폴더 공고를 체크하면 오른쪽이 저절로 골라진다.
 *  분석 준비(로그인 · 기초 정리)는 화면에 들어올 때 미리 확인해 하단 바 한 줄에 적고 버튼을 끈다(칸 높이가 바뀌지 않게).
 *  백엔드는 분석을 시작한 뒤에 파일을 읽으므로, 여기서는 파일을 읽지 않고 "올릴 준비"로만 둔다. */
export function UploadScreen({ notice, received, onDetachNotice, onStarted, onBatchStarted, onBack, backLabel = '시작 화면으로', onNext }: Props) {
  const { openSettings } = useSettingsModal()
  // 예시 공고(수집기 미연결)의 파일은 실제로 받지 않았고, 데모 공고(수집기의 가상 데이터)의 파일은 확장자만 맞춘 빈 시연용 파일이다.
  // 둘 다 분석하면 엉뚱한 결과가 나오므로 올릴 수 없다. 숨기지 않고 오류로 남긴다
  const blockedNote = notice?.sample
    ? '예시 공고 · 실제로 받지 않은 파일이라 올릴 수 없음'
    : notice?.source === 'demo'
      ? '데모 공고 · 내용이 없는 시연용 파일이라 올릴 수 없음'
      : undefined
  const [files, setFiles] = useState<Entry[]>(() =>
    (received ?? []).map((f) =>
      blockedNote
        ? { name: f.name, format: fileFormat(f.name), unsupportedLabel: fileFormat(f.name) ? undefined : fileExtension(f.name), size: kb(f.size), state: 'error', note: blockedNote }
        : entry(f.name, f.size, '수집기에서 받음'),
    ),
  )
  // 2단계에서 공고를 골라 왔으면 폴더 공고를 미리 고르지 않는다(실수로 여러 건이 시작되지 않게)
  const [fromNotice] = useState(() => Boolean(notice || received?.length))
  const folder = useFolderBatch(!fromNotice)
  // 사람이 고른 칸. 고르기 전에는 폴더 공고가 미리 골라져 있으면 폴더, 아니면 파일
  const [chosen, setChosen] = useState<Source | undefined>(fromNotice ? 'files' : undefined)
  const source: Source = chosen ?? (folder.selected.length > 0 ? 'folder' : 'files')
  const { reason, offline } = useReadiness()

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
  const count = folder.selected.length

  // 2단계 공고가 연결돼 있는데 수집기 파일이 하나도 없으면(예: 새로고침 등) 상단 공고명까지 즉시 초기화한다
  useEffect(() => {
    if (notice && !hasCollectorFile) onDetachNotice?.()
  }, [notice, hasCollectorFile, onDetachNotice])

  const choose = (next: Source) => {
    setChosen(next)
    setError(undefined)
  }

  const add = (picked: File[]) => {
    const added = picked.map((f) => entry(f.name, f.size, '직접 올림', f))
    const next = [...files.filter((p) => !added.some((n) => n.name === p.name)), ...added]
    setFiles(next)
    if (notice && !next.some((f) => !f.local)) onDetachNotice?.()
    // 목록이 바뀌면 앞서 올린 기록을 다시 쓰지 않는다(같은 이름의 다른 파일로 바꿨을 수 있다)
    setUploaded(undefined)
    choose('files')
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

  const startFiles = async () => {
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
  }

  const start = async () => {
    setError(undefined)
    setNotReady(false)
    try {
      // 회사 자료 기초 정리가 없거나 도는 중이면 회사 자료와 비교하지 못한 판정이 나오므로 올리기 전에 막는다(미리 확인한 뒤 바뀌었을 수 있다)
      setBusy('start')
      await ensureReady()
      if (source === 'files') await startFiles()
      else onBatchStarted?.(await folder.start())
    } catch (e) {
      setError(startError(e))
      setNotReady(e instanceof NotReady)
    } finally {
      setBusy(undefined)
    }
  }

  const empty = source === 'files' ? ready.length === 0 : count === 0
  const label = source === 'files' ? '적합 판정 시작' : count === 0 ? '분석할 공고 선택' : `${count}건 적합 판정 시작`
  const settingsButton = (
    <Button size="sm" onClick={() => openSettings('setup')}>
      {reason?.building ? '설정에서 보기' : '설정에서 확인'}
    </Button>
  )

  return (
    <StepFrame
      step="upload"
      note={`파일 ${files.length}개`}
      footer={
        <StepBar
          summary={
            busy === 'upload' ? (
              <p role="status">분석할 파일을 올리는 중</p>
            ) : busy === 'start' ? (
              <p role="status">분석을 시작하는 중</p>
            ) : error ? (
              <BarWarn text={error} action={notReady ? settingsButton : undefined} />
            ) : reason ? (
              reason.building ? (
                <p role="status" className="flex min-w-0 items-center gap-2">
                  <LoaderCircle aria-hidden size={15} className="shrink-0 animate-spin text-ink-3" />
                  <span className="truncate">{reason.message}</span>
                  {settingsButton}
                </p>
              ) : (
                <BarWarn text={reason.message} action={settingsButton} />
              )
            ) : offline ? (
              <BarWarn text="분석기에 연결하지 못했습니다. 분석기를 켜면 이 화면으로 돌아올 때 다시 확인합니다." />
            ) : source === 'files' ? (
              <p role="status">
                분석할 파일 <BarNum>{ready.length}</BarNum>개
                {failed.length > 0 && (
                  <>
                    <BarSep />
                    올리지 않는 파일 <BarNum>{failed.length}</BarNum>개(그 파일의 요건은 빠짐)
                  </>
                )}
              </p>
            ) : (
              <p role="status">
                폴더의 공고 <BarNum>{count}</BarNum>건 · 공고마다 위쪽 탭으로 열어 분석
              </p>
            )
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
                disabled={empty || busy !== undefined || reason !== undefined}
                onClick={start}
                trailingIcon={busy ? <LoaderCircle aria-hidden size={17} className="animate-spin" /> : <ArrowRight aria-hidden size={17} />}
              >
                {label}
              </Button>
            </>
          }
        />
      }
    >
      <WorkArea layout="halves" scroll={false}>
        <div role="radiogroup" aria-label="무엇으로 분석할지" className="contents">
          <SourcePanel
            name="upload-source"
            title="파일로 공고 1건"
            description={effectiveNotice ? '2단계에서 받은 첨부파일입니다. 파일을 더 올리거나 뺄 수 있습니다.' : '공고 파일을 직접 올려 한 건을 분석합니다.'}
            active={source === 'files'}
            onSelect={() => choose('files')}
            disabled={busy !== undefined}
            status={
              <>
                파일 <span className="font-mono">{ready.length}</span>개
              </>
            }
          >
            <FileDrop files={files} onFiles={add} onRemove={remove} disabled={busy !== undefined} embedded />
            {files.length === 0 && <p className="text-caption text-ink-3">2단계에서 받은 첨부파일도 여기에 나옵니다.</p>}
            <span className="flex-1" />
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
          </SourcePanel>
          <FolderPanel
            batch={folder}
            active={source === 'folder'}
            onSelect={() => choose('folder')}
            onTouch={() => choose('folder')}
            disabled={busy !== undefined}
          />
        </div>
      </WorkArea>
    </StepFrame>
  )
}

/** 하단 바의 경고 한 줄(fail 글자). 길면 자르고 마우스를 올리면 전체 */
function BarWarn({ text, action }: { text: string; action?: ReactNode }) {
  return (
    <p role="alert" className="flex min-w-0 items-center gap-2 font-semibold text-fail">
      <TriangleAlert aria-hidden size={15} strokeWidth={2.25} className="shrink-0" />
      <span className="truncate" title={text}>
        {text}
      </span>
      {action}
    </p>
  )
}
