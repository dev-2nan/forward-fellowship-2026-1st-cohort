import { useEffect, useMemo, useRef, useState } from 'react'
import { records } from '../data/back/api'
import type { RecordSummary } from '../data/back/types'
import type { TabLiveStatus } from './current'

const POLL_MS = 2500

function toStatus(s: RecordSummary): TabLiveStatus {
  const verdict = s.final_verdict ?? s.automatic_verdict ?? undefined
  if (s.status === '실행 중') {
    const match = s.progress?.match(/\d+\/\d+/)
    return { state: 'running', progress: match?.[0] }
  }
  if (s.status === '실패' || s.status === '오류') return { state: 'failed' }
  if (s.status === '취소됨') return { state: 'cancelled' }
  if (s.status === '완료' || verdict) return { state: 'done', verdict }
  return { state: 'waiting' }
}

/** 열린 탭들의 recordId 에 대해 분석기(GET /records)의 실시간 상태(진행 중 · 완료 판정 · 실패)를 읽어 온다.
 *  실행 중인 탭이 하나라도 있으면 주기적으로 다시 읽고, 백그라운드에서 완료된 기록이 생기면 onCompleted 로 알린다. */
export function useTabStatuses(
  recordIds: string[],
  onCompleted?: (completedIds: string[]) => void,
): Record<string, TabLiveStatus> {
  const [statuses, setStatuses] = useState<Record<string, TabLiveStatus>>({})
  const key = useMemo(() => [...new Set(recordIds)].sort().join(','), [recordIds])
  const onCompletedRef = useRef(onCompleted)

  useEffect(() => {
    onCompletedRef.current = onCompleted
  }, [onCompleted])

  useEffect(() => {
    if (!key) return
    const wanted = new Set(key.split(','))
    let stop = false
    let timer: number | undefined

    const poll = async () => {
      try {
        const list = await records()
        if (stop) return
        const next: Record<string, TabLiveStatus> = {}
        const doneIds: string[] = []
        let hasActive = false
        for (const summary of list) {
          const id = summary.record.record_id
          if (!wanted.has(id)) continue
          const st = toStatus(summary)
          next[id] = st
          if (st.state === 'running' || st.state === 'waiting') hasActive = true
          if (st.state === 'done') doneIds.push(id)
        }
        // 아직 listRecords 에 반영되기 직전인 새 기록도 잠시 더 확인한다
        if (Object.keys(next).length < wanted.size) hasActive = true
        setStatuses(next)
        if (doneIds.length > 0) onCompletedRef.current?.(doneIds)
        if (hasActive) timer = window.setTimeout(poll, POLL_MS)
      } catch {
        if (!stop) timer = window.setTimeout(poll, POLL_MS * 2)
      }
    }

    void poll()
    return () => {
      stop = true
      window.clearTimeout(timer)
    }
  }, [key])

  return key ? statuses : {}
}
