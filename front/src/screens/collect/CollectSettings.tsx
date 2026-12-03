import { Check, CircleAlert, FolderOpen, RotateCcw, RotateCw, Save } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { SettingsModalProps } from '../../app/settingsModal'
import { SettingsShell } from '../../components/SettingsShell'
import { StepBar, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { ChoiceGroup } from '../../components/ui/ChoiceGroup'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { TextField } from '../../components/ui/TextField'
import type { CollectorSettings, CollectorSettingsInput, DownloadMode } from '../../data/api'

type Props = {
  /** 수집기 상태(GET /api/state). 불러오기 전이거나 수집기가 꺼져 있으면 없다 */
  settings?: CollectorSettings
  /** 수집기에 닿지 못함 */
  offline?: boolean
  /** 불러오기 · 저장이 실패한 이유(수집기 문구 그대로) */
  error?: string
  /** 키는 저장했지만 나라장터가 아직 받지 않는다는 안내(수집기 문구 그대로) */
  warning?: string
  savedNote?: string
  saving?: boolean
  /** 설정 팝업 안에서 열렸을 때 */
  modal?: SettingsModalProps
  onSave?: (input: CollectorSettingsInput) => void
  /** 폴더 고르기 창을 열고 고른 경로를 돌려준다(창을 닫으면 빈 글자) */
  onPick?: (current: string) => Promise<string>
  onRetry?: () => void
  /** 저장하지 않은 변경 여부를 상위에 알린다(모달 탭 전환 · 닫기 보호용) */
  onDirtyChange?: (dirty: boolean) => void
}

/** 설정 › 공고 수집(#/collect). 1 · 2단계가 쓰는 수집기(collector/)의 나라장터 API 키 · 만료일 · 저장 폴더 · 하루 조회 한도.
 *  수집기 자체 화면은 쓰지 않으므로 키 받는 방법까지 여기서 안내한다(collector/README.md 1절).
 *  키는 수집기가 돌려주지 않는다(있는지만 안다). 새 키를 넣을 때만 저장하고, 비워 두면 저장된 키를 그대로 둔다. */
export function CollectSettings({ settings, offline, error, warning, savedNote, saving = false, modal, onSave, onPick, onRetry, onDirtyChange }: Props) {
  const [apiKey, setApiKey] = useState('')
  const [expiry, setExpiry] = useState(settings?.keyExpiry ?? '')
  const [dir, setDir] = useState(settings?.downloadDir ?? '')
  const [mode, setMode] = useState<DownloadMode>(settings?.download.mode ?? 'auto')
  const [limit, setLimit] = useState(settings ? String(settings.usage.limit) : '')
  const [picking, setPicking] = useState(false)

  const changed = settings
    ? {
        apiKey: apiKey.trim() !== '',
        expiry: expiry.trim() !== (settings.keyExpiry ?? ''),
        dir: mode === 'custom' && dir.trim() !== settings.downloadDir,
        mode: mode !== settings.download.mode,
        limit: limit.trim() !== String(settings.usage.limit),
      }
    : undefined
  const dirty = !!changed && Object.values(changed).some(Boolean)
  const limitNumber = Number(limit)
  const limitError = changed?.limit && !(Number.isInteger(limitNumber) && limitNumber >= 1) ? '1 이상의 정수로 입력해 주세요.' : undefined

  useEffect(() => {
    onDirtyChange?.(dirty)
  }, [dirty, onDirtyChange])

  const reset = () => {
    if (!settings) return
    setApiKey('')
    setExpiry(settings.keyExpiry ?? '')
    setDir(settings.downloadDir ?? '')
    setMode(settings.download.mode)
    setLimit(String(settings.usage.limit))
  }

  const save = () => {
    if (!changed || limitError) return
    onSave?.({
      apiKey: changed.apiKey ? apiKey.trim() : undefined,
      keyExpiry: changed.expiry ? expiry.trim() : undefined,
      downloadDir: changed.dir ? dir.trim() : undefined,
      downloadMode: changed.mode ? mode : undefined,
      dailyLimit: changed.limit ? limitNumber : undefined,
    })
  }

  const pick = async () => {
    if (!onPick) return
    setPicking(true)
    try {
      const path = await onPick(dir)
      if (path) setDir(path)
    } finally {
      setPicking(false)
    }
  }

  return (
    <SettingsShell
      tab="collect"
      modal={modal}
      description="1 · 2단계에서 나라장터 공고를 찾고 첨부파일을 받는 데 사용합니다. 이 설정은 현재 컴퓨터에만 저장됩니다."
      footer={
        <StepBar
          summary={<p role="status">{saving ? '저장하는 중입니다' : dirty ? '저장하지 않은 변경 사항이 있습니다' : (savedNote ?? (settings ? '저장하지 않은 변경 사항이 없습니다' : ''))}</p>}
          actions={
            <>
              <Button disabled={!dirty || saving} onClick={reset} icon={<RotateCcw aria-hidden size={15} />}>
                바꾼 것 취소
              </Button>
              <Button variant="primary" disabled={!dirty || saving || !!limitError} onClick={save} icon={<Save aria-hidden size={16} />}>
                {saving ? '저장하는 중' : '저장'}
              </Button>
            </>
          }
        />
      }
    >
      <WorkArea layout="page" className="[scrollbar-gutter:stable]">
        <div className="flex w-full min-w-0 flex-col gap-3">
          {offline && (
            <Callout kind="error" title="공고 수집 프로그램에 연결하지 못했습니다" action={onRetry && <Button onClick={onRetry} icon={<RotateCw aria-hidden size={15} />}>다시 확인</Button>}>
              공고 수집 프로그램을 먼저 켠 뒤 "다시 확인"을 눌러 주세요. (실행 파일: collector 폴더 › run_windows.bat, 맥은 run_mac.command)
            </Callout>
          )}
          {error && !offline && (
            <Callout kind="error" title="요청을 처리하지 못했습니다">
              {error}
            </Callout>
          )}
          {warning && (
            <Callout kind="note" title="키는 저장했습니다">
              {warning}
            </Callout>
          )}
          {settings && (
            <section aria-labelledby="collect-title" className="flex flex-col border border-rule bg-sheet">
              <header className="border-b border-rule px-5 py-3">
                <h2 id="collect-title" className="text-headline font-bold text-ink">
                  나라장터 연결
                </h2>
                <p className="mt-1 flex items-center gap-1.5 text-body-sm font-semibold text-ink">
                  {settings.hasKey ? (
                    <>
                      <Check aria-hidden size={15} strokeWidth={2.5} />
                      API 키 저장됨
                    </>
                  ) : (
                    <>
                      <CircleAlert aria-hidden size={15} strokeWidth={2.25} />
                      API 키 없음 · 현재는 1단계에서 데모(가상 공고)만 조회할 수 있습니다
                    </>
                  )}
                </p>
              </header>
              <div className="flex flex-col gap-5 px-5 py-4">
                <TextField
                  label="나라장터 API 키"
                  mono
                  autoComplete="off"
                  value={apiKey}
                  placeholder={settings.hasKey ? '저장된 키가 있습니다 · 바꿀 때만 새 키를 붙여 넣어 주세요' : '공공데이터포털에서 발급받은 인증키를 붙여 넣어 주세요'}
                  hint="공공데이터포털의 '조달청_나라장터 입찰공고정보서비스'에서 활용신청한 뒤, 마이페이지 › 데이터 활용 › Open API의 일반 인증키(Decoding)를 붙여 넣어 주세요. 막 발급받은 키는 1~2시간 뒤에 반영됩니다."
                  onChange={(e) => setApiKey(e.target.value)}
                />
                <TextField
                  label="키 만료일"
                  mono
                  className="max-w-[480px]"
                  value={expiry}
                  placeholder="예: 2028-11-28"
                  hint={expiryHint(settings)}
                  onChange={(e) => setExpiry(e.target.value)}
                />
                <div className="flex flex-col gap-2">
                  <ChoiceGroup<DownloadMode>
                    legend="공고 파일 받는 곳"
                    options={[
                      { value: 'auto', label: '검토할 공고 폴더로 자동' },
                      { value: 'custom', label: '직접 지정' },
                    ]}
                    value={mode}
                    onChange={setMode}
                  />
                  {mode === 'auto' ? (
                    <AutoPlace settings={settings} />
                  ) : (
                    <TextField
                      label="공고 파일 저장 폴더"
                      mono
                      value={dir}
                      hint="2단계에서 받은 첨부파일이 이 폴더 아래 '공고명_마감일' 폴더에 저장됩니다."
                      trailing={
                        onPick && (
                          <Button onClick={() => void pick()} disabled={picking} icon={<FolderOpen aria-hidden size={15} />}>
                            {picking ? '창에서 고르는 중…' : '폴더 고르기'}
                          </Button>
                        )
                      }
                      onChange={(e) => setDir(e.target.value)}
                    />
                  )}
                </div>
                <TextField
                  label="하루 조회(API) 한도"
                  type="number"
                  min={1}
                  mono
                  className="max-w-[320px]"
                  value={limit}
                  error={limitError}
                  hint={`오늘 ${settings.usage.today}회 조회했습니다. 일반 개발 계정은 하루 1,000회까지 조회할 수 있습니다.`}
                  onChange={(e) => setLimit(e.target.value)}
                />
              </div>
            </section>
          )}
        </div>
      </WorkArea>
    </SettingsShell>
  )
}

/** 자동: 자료 폴더(내 컴퓨터 설정) 아래 검토할 공고 폴더(팀 설정). 분석 백엔드가 이 폴더의 공고 폴더를 분석 대상으로 읽는다.
 *  아직 그 폴더를 알 수 없으면(자료 폴더 없음 · 분석 백엔드 꺼짐) 수집기의 나라장터_공고에 받는다는 것과 이유를 알린다. */
function AutoPlace({ settings }: { settings: CollectorSettings }) {
  const d = settings.download
  return (
    <div className="flex flex-col gap-2">
      <div>
        <FieldLabel>지금 받는 곳</FieldLabel>
        <p className="mt-0.5 font-mono text-body break-all text-ink">{d.autoPath ?? d.path}</p>
        <p className="mt-1 text-caption text-ink-3">
          내 컴퓨터 설정의 자료 폴더 아래, 팀 설정의 검토할 공고 폴더입니다. 공고마다 '공고명_마감일' 폴더가 생기며 분석기가 그 폴더를 공고 하나로 읽습니다. 팀 설정에서 폴더 이름을 바꾸면 자동으로 반영됩니다.
        </p>
      </div>
      {d.fallback && (
        <Callout kind="note" title="자료 폴더를 지정하면 검토할 공고 폴더로 저장됩니다">
          {d.autoProblem} 그동안은 수집기의 나라장터_공고 폴더({d.path})에 저장됩니다.
        </Callout>
      )}
    </div>
  )
}

/** 만료일 칸 안내: 남은 날을 함께 보여 준다 */
function expiryHint(s: CollectorSettings): string {
  const base = "공공데이터포털 '활용신청 현황'의 만료예정일입니다. 입력해 두면 만료가 가까워질 때 1단계에서 안내합니다."
  if (s.daysLeft === undefined) return base
  if (s.daysLeft <= 0) return `이미 만료되었습니다. 공공데이터포털에서 연장한 뒤 새 만료일을 입력해 주세요. ${base}`
  return `${s.daysLeft}일 남았습니다. ${base}`
}
