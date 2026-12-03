import { useEffect, useRef, useState } from 'react'
import { go } from '../../app/route'
import type { SettingsModalProps } from '../../app/settingsModal'
import { checkTeamSettings, localSettings, saveTeamSettings, startup, teamSettings } from '../../data/back/api'
import type { SettingProblem, TeamSettingsView, WorkspaceSettings } from '../../data/back/types'
import { TeamSettings } from './TeamSettings'

/** 입력이 멈춘 뒤 확인(POST /settings/check)을 보내기까지 기다리는 시간. 내 컴퓨터 설정과 같다 */
const CHECK_DELAY_MS = 400

const message = (e: unknown) => (e instanceof Error ? e.message : String(e))

/** 팀 설정 탭(#/team). GET /settings 로 불러와 그리고, 입력하는 동안 확인하고, PUT /settings 로 저장한다.
 *  저장한 뒤에는 처음 실행 확인(POST /startup)을 다시 불러, 자료 읽기 항목이 바뀌었으면 백엔드가 기초 정리를 스스로 시작하게 한다. */
export function TeamSettingsScreen({ modal, onDirtyChange }: { modal?: SettingsModalProps; onDirtyChange?: (dirty: boolean) => void } = {}) {
  const [view, setView] = useState<TeamSettingsView>()
  const [sourceDir, setSourceDir] = useState<string>()
  const [problems, setProblems] = useState<SettingProblem[]>([])
  const [error, setError] = useState<string>()
  const [saving, setSaving] = useState(false)
  const [savedNote, setSavedNote] = useState<string>()
  // 저장하면 입력을 새로 받은 값으로 다시 시작한다
  const [version, setVersion] = useState(0)
  const timer = useRef<number | undefined>(undefined)

  useEffect(() => {
    let stop = false
    teamSettings()
      .then((v) => {
        if (stop) return
        setView(v)
        setProblems(v.problems)
      })
      .catch((e: unknown) => !stop && setError(message(e)))
    // 자료 읽기 섹션의 폴더 연결 구조 안내에 실제 자료 폴더 경로를 함께 보여 준다
    localSettings()
      .then((v) => {
        if (stop) return
        const cur: unknown = v.fields.find((f) => f.key === 'source_dir')?.current
        const dir = v.saved.source_dir?.trim() || (typeof cur === 'string' ? cur.trim() : '')
        if (dir) setSourceDir(dir)
      })
      .catch(() => {})
    return () => {
      stop = true
      window.clearTimeout(timer.current)
    }
  }, [])

  const check = (settings: WorkspaceSettings) => {
    setSavedNote(undefined)
    window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => {
      checkTeamSettings(settings)
        .then(setProblems)
        .catch(() => {})
    }, CHECK_DELAY_MS)
  }

  const save = async (settings: WorkspaceSettings) => {
    setSaving(true)
    setError(undefined)
    try {
      const next = await saveTeamSettings(settings)
      setView(next)
      setProblems(next.problems)
      setVersion((v) => v + 1)
    } catch (e) {
      setError(message(e))
      setSaving(false)
      return
    }
    // 저장은 끝났다. 이어지는 처음 실행 확인이 실패해도 저장이 안 된 것처럼 보이지 않게 따로 다룬다
    try {
      const s = await startup()
      setSavedNote(
        s.started_build || s.job.state === 'running'
          ? '저장했습니다 · 회사 자료 기초 정리를 다시 시작했습니다. 진행 상황은 "준비 확인" 탭에서 볼 수 있습니다'
          : '저장했습니다 · 다음 분석부터 반영됩니다',
      )
    } catch {
      setSavedNote('저장했습니다 · 기초 정리가 필요한지는 "준비 확인" 탭에서 다시 확인해 주세요')
    } finally {
      setSaving(false)
    }
  }

  return (
    <TeamSettings
      key={view ? `loaded-${version}` : 'loading'}
      fields={view?.fields}
      problems={problems}
      sourceDir={sourceDir}
      onOpenLocal={() => (modal ? modal.onTab('setup') : go('setup'))}
      modal={modal}
      onDraft={check}
      onSave={(s) => void save(s)}
      saving={saving}
      error={error}
      savedNote={savedNote}
      onDirtyChange={onDirtyChange}
    />
  )
}
