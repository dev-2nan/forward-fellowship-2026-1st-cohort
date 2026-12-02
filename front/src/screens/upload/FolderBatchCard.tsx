import { ArrowRight, Check, ChevronDown, ChevronRight, FolderOpen, FolderSearch, LoaderCircle } from 'lucide-react'
import { useState } from 'react'
import { dateTime } from '../../app/format'
import { ensureReady, NotReady } from '../../app/ready'
import { useSettingsModal } from '../../app/settingsModal'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { addFolderRecords, folderGroups, pickFolder, startRecords } from '../../data/back/api'
import type { FolderGroup, HistoryRecord } from '../../data/back/types'
import { startError } from './start'

type Props = {
  /** 선택된 폴더 공고들을 등록·시작한 뒤 크롬 탭 여러 개로 열 때 호출 */
  onBatchStarted?: (created: HistoryRecord[]) => void
  /** 상위 화면에서 업로드/시작이 도는 중이면 잠근다 */
  disabled?: boolean
  /** 단건 업로드 파일이 없을 때만 폴더 시작 버튼을 주황 primary 로 강조한다(화면당 primary 1개 유지) */
  primary?: boolean
  /** 2단계에서 공고 1건을 골라 내려왔을 때는 기본 접힘 상태로 두고 필요할 때 펼친다 */
  defaultCollapsed?: boolean
}

function pastLabel(status?: string): string {
  if (!status) return '이전 기록 있음'
  if (status === '실행 중') return '분석 중'
  if (status === '대기' || status === '취소됨' || status === '오류') return `이전 기록 · ${status}`
  return `이미 분석함 · ${status}`
}

function Box({ checked }: { checked: boolean }) {
  return (
    <span
      aria-hidden
      className={`grid size-4 shrink-0 place-items-center rounded-xs border transition-colors ${
        checked ? 'border-track bg-track text-sheet' : 'border-control bg-sheet'
      }`}
    >
      {checked && <Check size={11} strokeWidth={3} />}
    </span>
  )
}

/** 폴더 그룹 안의 실제 읽을 수 있는 파일 수(g.files 에는 미지원 파일도 포함된다) */
const readableCount = (g: FolderGroup) => Math.max(0, g.files.length - (g.unsupported?.length ?? 0))

/** 3단계 폴더 단위 병렬 분석 카드 (PR #21 연동).
 *  1) GET /records/folder/groups 로 폴더 안 공고 목록을 미리 읽고(기록 생성 안 함),
 *     이미 분석 기록이 있는 공고는 기본으로 체크를 빼 둔다.
 *  2) 사용자가 체크한 공고만 POST /records/folder + POST /records/start 로 병렬 실행하고
 *     각 공고를 크롬 탭으로 열어 실시간 진행을 보여 준다. */
export function FolderBatchCard({ onBatchStarted, disabled = false, primary = true, defaultCollapsed = false }: Props) {
  const { openSettings } = useSettingsModal()
  const [open, setOpen] = useState(!defaultCollapsed)
  const [folder, setFolder] = useState('')
  const [folderLabel, setFolderLabel] = useState('')
  const [groups, setGroups] = useState<FolderGroup[]>()
  const [selected, setSelected] = useState<string[]>([])
  const [busy, setBusy] = useState<'pick' | 'load' | 'start'>()
  const [error, setError] = useState<string>()
  const [notReady, setNotReady] = useState(false)
  // POST /records/folder 는 성공했는데 POST /records/start 가 실패(로그인 만료 등)했을 때 재시도하면 같은 기록으로 시작만 한다
  const [createdBatch, setCreatedBatch] = useState<{ key: string; records: HistoryRecord[] }>()

  const loadFolder = async (path: string, label: string) => {
    setError(undefined)
    setNotReady(false)
    setBusy('load')
    try {
      const list = await folderGroups(path)
      setFolder(path)
      setFolderLabel(label)
      setGroups(list)
      setCreatedBatch(undefined)
      // 이미 넣은 기록이 있는 공고(records.length > 0)와 읽을 파일이 없는 공고는 기본으로 체크를 빼 둔다(handover README 5절)
      setSelected(list.filter((g) => (g.records ?? []).length === 0 && readableCount(g) > 0).map((g) => g.name))
    } catch (e) {
      setError(startError(e))
    } finally {
      setBusy(undefined)
    }
  }

  const pickAndLoad = async () => {
    setError(undefined)
    setNotReady(false)
    setBusy('pick')
    try {
      const res = await pickFolder('공고 폴더 고르기', folder)
      if (!res.path) return
      await loadFolder(res.path, res.path)
    } catch (e) {
      setError(startError(e))
    } finally {
      setBusy(undefined)
    }
  }

  const toggle = (name: string) => {
    setSelected((prev) => (prev.includes(name) ? prev.filter((x) => x !== name) : [...prev, name]))
  }

  const selectable = (groups ?? []).filter((g) => readableCount(g) > 0)
  const allSelected = selectable.length > 0 && selectable.every((g) => selected.includes(g.name))

  const toggleAll = () => {
    setSelected(allSelected ? [] : selectable.map((g) => g.name))
  }

  const selectionKey = `${folder}\n${[...selected].sort().join('\n')}`

  const startBatch = async () => {
    if (selected.length === 0) return
    setError(undefined)
    setNotReady(false)
    setBusy('start')
    try {
      await ensureReady()
      let created = createdBatch?.key === selectionKey ? createdBatch.records : undefined
      if (!created) {
        created = await addFolderRecords(selected, folder)
        setCreatedBatch({ key: selectionKey, records: created })
      }
      await startRecords({ record_ids: created.map((r) => r.record_id) })
      setCreatedBatch(undefined)
      onBatchStarted?.(created)
    } catch (e) {
      setError(startError(e))
      setNotReady(e instanceof NotReady)
    } finally {
      setBusy(undefined)
    }
  }

  const locked = disabled || busy !== undefined

  return (
    <section aria-label="폴더로 여러 공고 병렬 분석" className="flex min-h-0 flex-col border border-rule bg-sheet">
      <header className={`flex items-center justify-between gap-3 px-5 py-3 ${open ? 'border-b border-rule' : ''}`}>
        <div className="min-w-0">
          <h2 className="text-headline font-bold text-ink">폴더로 여러 공고 병렬 분석</h2>
          <p className="mt-0.5 text-caption text-ink-3">
            공고별 하위 폴더를 미리 확인하고, 체크한 공고만 각각 크롬 탭으로 열어 동시에 분석합니다.
          </p>
        </div>
        {defaultCollapsed && (
          <Button
            size="sm"
            onClick={() => setOpen((v) => !v)}
            icon={open ? <ChevronDown aria-hidden size={14} /> : <ChevronRight aria-hidden size={14} />}
          >
            {open ? '접기' : '펼치기'}
          </Button>
        )}
      </header>
      {open && (
        <div className="flex flex-col gap-3 px-5 py-4">
        <div className="flex flex-wrap items-center gap-2">
          <Button size="sm" disabled={locked} onClick={() => void loadFolder('', '검토할 공고 폴더')} icon={<FolderSearch aria-hidden size={14} />}>
            {busy === 'load' && !folder ? '불러오는 중' : '검토할 공고 폴더 보기'}
          </Button>
          <Button size="sm" disabled={locked} onClick={() => void pickAndLoad()} icon={<FolderOpen aria-hidden size={14} />}>
            {busy === 'pick' ? '폴더 창 여는 중' : '다른 폴더 고르기'}
          </Button>
        </div>

        {error && (
          <Callout
            kind="error"
            title="폴더 공고를 처리하지 못했습니다"
            action={notReady ? <Button onClick={() => openSettings('setup')}>설정에서 확인</Button> : undefined}
          >
            {error}
          </Callout>
        )}

        {groups !== undefined && (
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between gap-2 text-caption text-ink-2">
              <span className="min-w-0 truncate" title={folderLabel}>
                <strong className="font-semibold text-ink">{folderLabel}</strong> · 공고 <span className="font-mono">{groups.length}</span>건
              </span>
              {selectable.length > 0 && (
                <button
                  type="button"
                  disabled={locked}
                  onClick={toggleAll}
                  className="shrink-0 font-semibold text-ink-2 underline underline-offset-2 hover:text-ink disabled:opacity-45"
                >
                  {allSelected ? '선택 모두 해제' : '읽을 수 있는 공고 모두 선택'}
                </button>
              )}
            </div>

            {groups.length === 0 ? (
              <Callout kind="empty" title="이 폴더에 분석할 공고가 없습니다">
                공고 파일이 들어 있는 폴더나 하위 폴더를 선택해 주세요.
              </Callout>
            ) : (
              <ul className="max-h-60 overflow-y-auto border border-rule bg-sheet">
                {groups.map((g) => {
                  const checked = selected.includes(g.name)
                  const readable = readableCount(g)
                  const empty = readable === 0
                  const past = g.records ?? []
                  const unsupported = g.unsupported ?? []
                  return (
                    <li key={g.name} className={`border-b border-rule last:border-b-0 ${checked ? 'bg-track-soft' : ''}`}>
                      <button
                        type="button"
                        role="checkbox"
                        aria-checked={checked}
                        disabled={locked || empty}
                        onClick={() => toggle(g.name)}
                        className="flex w-full items-start gap-2.5 px-3 py-2 text-left transition-colors hover:bg-field disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        <span className="mt-0.5">
                          <Box checked={checked} />
                        </span>
                        <span className="min-w-0 flex-1">
                          <span className="block truncate text-body-sm font-semibold text-ink" title={g.name}>
                            {g.name}
                          </span>
                          <span className="mt-0.5 block text-caption text-ink-3">
                            {empty ? (
                              <>
                                <span className="font-semibold text-fail">읽을 파일 없음</span>
                                {unsupported.length > 0 && (
                                  <>
                                    {' · '}미지원 <span className="font-mono">{unsupported.length}</span>개
                                  </>
                                )}
                              </>
                            ) : (
                              <>
                                {unsupported.length > 0 ? '읽을 파일' : '파일'} <span className="font-mono">{readable}</span>개
                                {unsupported.length > 0 && (
                                  <>
                                    {' · '}미지원 <span className="font-mono">{unsupported.length}</span>개
                                  </>
                                )}
                              </>
                            )}
                            {' · '}
                            <span className="font-mono">{dateTime(g.modified_at).slice(5)}</span>
                            {past.length > 0 && (
                              <span className="ml-1.5 font-semibold text-ink-2">· {pastLabel(past.at(-1)?.status)}</span>
                            )}
                          </span>
                        </span>
                      </button>
                    </li>
                  )
                })}
              </ul>
            )}

            {groups.length > 0 && (
              <div className="flex items-center justify-between gap-2 pt-1">
                <span className="text-caption text-ink-2">
                  선택 <strong className="font-mono font-semibold text-ink">{selected.length}</strong>건
                </span>
                <Button
                  variant={primary ? 'primary' : 'secondary'}
                  size="sm"
                  disabled={locked || selected.length === 0}
                  onClick={() => void startBatch()}
                  trailingIcon={busy === 'start' ? <LoaderCircle aria-hidden size={14} className="animate-spin" /> : <ArrowRight aria-hidden size={14} />}
                >
                  {busy === 'start'
                    ? selected.length === 1
                      ? '분석 시작 중'
                      : '병렬 분석 시작 중'
                    : selected.length === 0
                      ? '분석할 공고 선택'
                      : selected.length === 1
                        ? '1건 분석 시작'
                        : `${selected.length}건 병렬 분석 시작`}
                </Button>
              </div>
            )}
          </div>
        )}
        </div>
      )}
    </section>
  )
}
