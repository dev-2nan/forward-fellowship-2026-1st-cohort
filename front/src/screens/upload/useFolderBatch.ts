import { useCallback, useRef, useState } from 'react'
import { useRecheck } from '../../app/useRecheck'
import { addFolderRecords, BackOffline, folderGroups, localSettings, startRecords, teamSettings } from '../../data/back/api'
import type { FolderGroup, HistoryRecord } from '../../data/back/types'
import { readableCount } from './folderBatch'
import { startError } from './start'

/** 목록을 읽지 못한 이유. no-source: 자료 폴더를 아직 정하지 않음 · missing: 검토할 공고 폴더가 없음 · error: 그 밖(분석기 꺼짐 등) */
export type FolderProblem = { kind: 'no-source' | 'missing' | 'error'; message: string }

export type FolderBatch = {
  /** 팀 설정의 검토할 공고 폴더 이름(예: 06_성능테스트). 설정을 읽지 못하면 빈 글자 */
  folderName: string
  /** 전체 경로(마우스를 올리면 보임). 자료 폴더를 정하지 않았으면 빈 글자 */
  folderPath: string
  /** 아직 한 번도 읽지 못했으면 undefined */
  groups?: FolderGroup[]
  problem?: FolderProblem
  selected: string[]
  toggle: (name: string) => void
  /** 읽을 수 있는 공고를 모두 고르거나(모두 골라져 있으면) 모두 뺀다 */
  toggleAll: () => void
  allSelected: boolean
  selectable: FolderGroup[]
  /** 고른 공고를 기록으로 넣고 분석을 시작한다. 실패하면 던진다(하단 바가 이유를 보여 줌) */
  start: () => Promise<HistoryRecord[]>
}

/** 3단계 "폴더의 공고 여러 건" 칸의 상태. 자료 폴더 안의 검토할 공고 폴더(팀 설정)를 읽는다(GET /records/folder/groups).
 *  "다시 읽기" 버튼 없이 화면에 들어올 때 · 창으로 돌아올 때 · 설정 팝업을 닫을 때 다시 읽고, 고른 공고는 이름으로 유지한다.
 *  preselect: 새로 보이는 공고 중 분석 기록이 없고 읽을 파일이 있는 것을 미리 고른다(2단계에서 공고를 골라 왔으면 false). */
export function useFolderBatch(preselect: boolean): FolderBatch {
  const [folderName, setFolderName] = useState('')
  const [folderPath, setFolderPath] = useState('')
  const [groups, setGroups] = useState<FolderGroup[]>()
  const [problem, setProblem] = useState<FolderProblem>()
  const [selected, setSelected] = useState<string[]>([])
  // 지금까지 본 공고 이름. 다시 읽을 때 새로 생긴 공고만 미리 고르기 위해
  const known = useRef<Set<string> | null>(null)
  // POST /records/folder 는 됐는데 POST /records/start 가 실패했을 때 다시 누르면 같은 기록으로 시작만 한다
  const created = useRef<{ key: string; records: HistoryRecord[] }>(undefined)

  const reload = useCallback(() => {
    Promise.all([teamSettings().catch(() => undefined), localSettings().catch(() => undefined)]).then(([team, local]) => {
      const name = team?.current.input_folders?.target_notices ?? team?.defaults.input_folders?.target_notices ?? ''
      const source = local?.saved.source_dir ?? ''
      setFolderName(name)
      setFolderPath(source && name ? `${source.replace(/[\\/]+$/, '')}\\${name}` : '')
    })
    folderGroups()
      .then((list) => {
        setProblem(undefined)
        setGroups(list)
        const names = new Set(list.map((g) => g.name))
        const seen = known.current
        setSelected((prev) => {
          const kept = prev.filter((n) => names.has(n))
          if (!preselect) return kept
          const fresh = list.filter((g) => !seen?.has(g.name) && (g.records ?? []).length === 0 && readableCount(g) > 0).map((g) => g.name)
          return [...kept, ...fresh.filter((n) => !kept.includes(n))]
        })
        known.current = names
      })
      .catch((e) => {
        const message = startError(e)
        setGroups(undefined)
        setSelected([])
        known.current = null
        if (e instanceof BackOffline) setProblem({ kind: 'error', message })
        else if (message.includes('자료 폴더를 정하')) setProblem({ kind: 'no-source', message })
        else if (message.includes('폴더가 없음')) setProblem({ kind: 'missing', message })
        else setProblem({ kind: 'error', message })
      })
  }, [preselect])
  useRecheck(reload)

  const selectable = (groups ?? []).filter((g) => readableCount(g) > 0)
  const allSelected = selectable.length > 0 && selectable.every((g) => selected.includes(g.name))

  const start = async () => {
    const key = [...selected].sort().join('\n')
    let records = created.current?.key === key ? created.current.records : undefined
    if (!records) {
      records = await addFolderRecords(selected)
      created.current = { key, records }
    }
    await startRecords({ record_ids: records.map((r) => r.record_id) })
    created.current = undefined
    return records
  }

  return {
    folderName,
    folderPath,
    groups,
    problem,
    selected,
    toggle: (name) => setSelected((prev) => (prev.includes(name) ? prev.filter((x) => x !== name) : [...prev, name])),
    toggleAll: () => setSelected(allSelected ? [] : selectable.map((g) => g.name)),
    allSelected,
    selectable,
    start,
  }
}
