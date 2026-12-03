import { Check, FolderOpen, Save } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { TextField } from '../../components/ui/TextField'
import { checkLocalSettings, localSettings, pickFolder, saveLocalSettings } from '../../data/back/api'
import type { LocalSettingsView, SettingField, SettingProblem } from '../../data/back/types'
import { draftFrom, FIELD_COPY, LOCAL_INPUTS, type LocalDraft, settingsFrom, shown, softProblem } from './setup'

/** 입력이 멈춘 뒤 확인(POST /settings/local/check)을 보내기까지 기다리는 시간 */
const CHECK_DELAY_MS = 400

type Props = {
  /** 저장한 뒤(처음 실행 확인을 다시 하도록) */
  onSaved: () => void
  /** 저장하지 않은 변경 여부를 상위에 알린다(모달 탭 전환 · 닫기 보호용) */
  onDirtyChange?: (dirty: boolean) => void
}

/** 내 컴퓨터 설정(GET · PUT /settings/local). 입력칸은 백엔드가 주는 fields 로 그린다(이름 · 설명 · 기본값 · 바꾸면 생기는 일).
 *  폴더 칸은 "폴더 고르기"로 이 컴퓨터의 폴더 창을 연다(POST /system/folder-dialog, 브라우저는 실제 경로를 주지 않음). 직접 붙여 넣어도 된다.
 *  입력하는 동안 확인해서 문제는 그 칸 아래에 바로 보여 준다. 저장은 문제가 없을 때만 된다. */
export function LocalSettingsForm({ onSaved, onDirtyChange }: Props) {
  const [view, setView] = useState<LocalSettingsView>()
  const [draft, setDraft] = useState<LocalDraft>({})
  const [problems, setProblems] = useState<SettingProblem[]>([])
  const [checked, setChecked] = useState(true)
  const [error, setError] = useState<string>()
  const [saving, setSaving] = useState(false)
  const [picking, setPicking] = useState<string>()
  const [savedNote, setSavedNote] = useState(false)

  useEffect(() => {
    let stop = false
    localSettings()
      .then((v) => {
        if (stop) return
        setView(v)
        setDraft(draftFrom(v.saved))
        setProblems(v.problems)
        setChecked(true)
      })
      .catch((e: unknown) => !stop && setError(e instanceof Error ? e.message : String(e)))
    return () => {
      stop = true
    }
  }, [])

  // 입력이 바뀌면 잠시 뒤 확인한다(저장하지 않음)
  useEffect(() => {
    if (!view) return
    let stop = false
    const timer = window.setTimeout(() => {
      checkLocalSettings(settingsFrom(draft))
        .then((found) => {
          if (stop) return
          setProblems(found)
          setChecked(true)
        })
        .catch(() => {})
    }, CHECK_DELAY_MS)
    return () => {
      stop = true
      window.clearTimeout(timer)
    }
  }, [draft, view])

  const fields = view ? view.fields.filter((f) => LOCAL_INPUTS.includes(f.input)) : []
  const saved = view ? draftFrom(view.saved) : {}
  const dirty = fields.some((f) => (draft[f.key] ?? '') !== (saved[f.key] ?? ''))

  useEffect(() => {
    onDirtyChange?.(dirty)
  }, [dirty, onDirtyChange])

  const change = (key: string, value: string) => {
    setDraft((prev) => ({ ...prev, [key]: value }))
    setChecked(false)
    setSavedNote(false)
  }

  const pick = async (f: SettingField) => {
    setPicking(f.key)
    setError(undefined)
    try {
      const { path } = await pickFolder(`${f.label} 고르기`, draft[f.key] ?? '')
      if (path) change(f.key, path)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setPicking(undefined)
    }
  }

  const save = async () => {
    setSaving(true)
    setError(undefined)
    try {
      const settings = settingsFrom(draft)
      const found = await checkLocalSettings(settings)
      setProblems(found)
      setChecked(true)
      if (found.length > 0) return
      const next = await saveLocalSettings(settings)
      setView(next)
      setDraft(draftFrom(next.saved))
      setSavedNote(true)
      onSaved()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setSaving(false)
    }
  }

  if (!view) return error ? <Callout kind="error" title="내 컴퓨터 설정을 불러오지 못했습니다">{error}</Callout> : null

  return (
    <section aria-labelledby="local-settings-title" className="flex flex-col border border-rule bg-sheet">
      <header className="border-b border-rule px-5 py-3">
        <h2 id="local-settings-title" className="text-headline font-bold text-ink">
          내 컴퓨터 설정
        </h2>
        <p className="mt-0.5 text-body-sm text-ink-2">이 컴퓨터에만 저장됩니다. 비워 둔 칸은 흐린 글자(기본값)를 사용합니다.</p>
      </header>
      <form
        className="flex flex-col"
        onSubmit={(e) => {
          e.preventDefault()
          void save()
        }}
      >
        <div className="flex flex-col gap-5 px-5 py-4">
          {fields.map((f) => {
            const value = draft[f.key] ?? ''
            const found = problems.find((p) => p.field === f.key)?.message
            const problem = found && softProblem(found)
            const copy = FIELD_COPY[f.key] ?? { description: f.description, effect: f.effect }
            const label = copy.labelNote ? `${f.label} · ${copy.labelNote}` : f.label
            const fallback = shown(f.default)
            const folder = f.input === 'folder'
            const changed = value !== (saved[f.key] ?? '')
            // 백엔드 검증은 source_dir 존재 여부만 확인하므로 검증이 끝난 source_dir 에만 "폴더 있음"을 표시한다
            const showFolderOk = f.key === 'source_dir' && Boolean(value) && checked && !problem
            return (
              <TextField
                key={f.key}
                label={label}
                type={f.input === 'number' ? 'number' : 'text'}
                min={f.input === 'number' ? (f.minimum ?? undefined) : undefined}
                mono={folder || f.input === 'number'}
                value={value}
                placeholder={fallback ? `기본값 ${fallback}` : folder ? '폴더를 고르거나 경로를 붙여 넣어 주세요' : ''}
                // 바꾼 칸만 "바꾸면 생기는 일"을 덧붙인다
                hint={changed && copy.effect ? `${copy.description} ${copy.effect}` : copy.description}
                error={problem}
                confirm={
                  showFolderOk ? (
                    <span className="inline-flex items-center gap-1 font-semibold">
                      <Check aria-hidden size={13} strokeWidth={2.5} />
                      폴더 있음
                    </span>
                  ) : f.key === 'source_dir' && value && !checked ? (
                    <span className="text-ink-3">확인 중…</span>
                  ) : undefined
                }
                trailing={
                  folder && (
                    <Button onClick={() => void pick(f)} disabled={picking !== undefined} icon={<FolderOpen aria-hidden size={15} />}>
                      {picking === f.key ? '창에서 고르는 중…' : '폴더 고르기'}
                    </Button>
                  )
                }
                onChange={(e) => change(f.key, e.target.value)}
              />
            )
          })}
          {error && (
            <Callout kind="error" title="요청을 처리하지 못했습니다">
              {error}
            </Callout>
          )}
        </div>
        <div className="flex items-center justify-end gap-3 border-t border-rule bg-field px-5 py-3">
          <span role="status" className="text-body-sm text-ink-2">
            {savedNote ? '저장했습니다' : dirty ? '저장하지 않은 변경 사항이 있습니다' : ''}
          </span>
          <Button type="submit" disabled={saving || !dirty || !checked || problems.length > 0} icon={<Save aria-hidden size={15} />}>
            {saving ? '저장하는 중' : '설정 저장'}
          </Button>
        </div>
      </form>
    </section>
  )
}
