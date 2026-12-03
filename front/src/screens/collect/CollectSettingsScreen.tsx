import { useCallback, useEffect, useState } from 'react'
import type { SettingsModalProps } from '../../app/settingsModal'
import { CollectorOffline, type CollectorSettings, type CollectorSettingsInput, fetchCollectorSettings, pickCollectorFolder, saveCollectorSettings } from '../../data/api'
import { CollectSettings } from './CollectSettings'

const message = (e: unknown) => (e instanceof Error ? e.message : String(e))

/** 설정 › 공고 수집 탭(#/collect). 수집기 상태를 읽고(GET /api/state) 저장한다(POST /api/settings). */
export function CollectSettingsScreen({ modal, onDirtyChange }: { modal?: SettingsModalProps; onDirtyChange?: (dirty: boolean) => void } = {}) {
  const [settings, setSettings] = useState<CollectorSettings>()
  const [offline, setOffline] = useState(false)
  const [error, setError] = useState<string>()
  const [warning, setWarning] = useState<string>()
  const [savedNote, setSavedNote] = useState<string>()
  const [saving, setSaving] = useState(false)
  // 저장하면 입력을 새로 받은 값으로 다시 시작한다
  const [version, setVersion] = useState(0)

  const load = useCallback(async () => {
    try {
      setSettings(await fetchCollectorSettings())
      setOffline(false)
      setError(undefined)
    } catch (e) {
      setOffline(e instanceof CollectorOffline)
      setError(message(e))
    }
  }, [])

  useEffect(() => {
    let stop = false
    fetchCollectorSettings()
      .then((s) => !stop && setSettings(s))
      .catch((e: unknown) => {
        if (stop) return
        setOffline(e instanceof CollectorOffline)
        setError(message(e))
      })
    return () => {
      stop = true
    }
  }, [])

  const save = async (input: CollectorSettingsInput) => {
    setSaving(true)
    setError(undefined)
    setWarning(undefined)
    try {
      const r = await saveCollectorSettings(input)
      setWarning(r.warning)
      setSettings(await fetchCollectorSettings())
      setVersion((v) => v + 1)
      setSavedNote('저장했습니다')
    } catch (e) {
      setOffline(e instanceof CollectorOffline)
      setError(message(e))
    } finally {
      setSaving(false)
    }
  }

  const pick = async (current: string) => {
    try {
      return await pickCollectorFolder(current, '공고 파일 저장 폴더 고르기')
    } catch (e) {
      setError(message(e))
      return ''
    }
  }

  return (
    <CollectSettings
      key={settings ? `loaded-${version}` : 'loading'}
      settings={settings}
      offline={offline}
      error={error}
      warning={warning}
      savedNote={savedNote}
      saving={saving}
      modal={modal}
      onSave={(s) => void save(s)}
      onPick={pick}
      onRetry={() => void load()}
      onDirtyChange={onDirtyChange}
    />
  )
}
