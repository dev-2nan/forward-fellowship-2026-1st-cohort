import { useCallback, useEffect, useState } from 'react'
import { BackError, BackOffline, report as fetchReport, reviews as fetchReviews } from '../data/back/api'
import type { JudgmentReport, Review } from '../data/back/types'
import { sampleReport } from '../data/mock/judgment'

type JudgmentState =
  | { state: 'loading' }
  | { state: 'error'; message: string }
  | { state: 'ready'; report: JudgmentReport; reviews: Review[]; sample: boolean }

export type Judgment = JudgmentState & { reload: () => void }

/** 4 · 5단계가 보는 판정 보고서와 사람의 검토들. 기록이 없으면(스토리, 3단계를 거치지 않고 연 화면) 예시 보고서를 쓴다 */
export function useJudgment(recordId?: string): Judgment {
  const [attempt, setAttempt] = useState(0)
  const [loaded, setLoaded] = useState<{ key: string; value: JudgmentState }>()
  const reload = useCallback(() => setAttempt((n) => n + 1), [])
  const loadKey = recordId ? `${recordId}:${attempt}` : ''

  useEffect(() => {
    if (!recordId) return
    let stop = false
    Promise.all([fetchReport(recordId), fetchReviews(recordId)])
      .then(([report, reviews]) => !stop && setLoaded({ key: loadKey, value: { state: 'ready', report, reviews, sample: false } }))
      .catch((e: unknown) => {
        if (stop) return
        const message =
          e instanceof BackOffline
            ? '분석기에 연결하지 못했습니다. 분석기가 켜져 있는지 확인해 주세요.'
            : e instanceof BackError && e.status === 404
              ? `판정 결과가 아직 없습니다(${e.message}). 분석이 끝났는지 4단계 처리 중 화면에서 확인해 주세요.`
              : e instanceof Error
                ? e.message
                : String(e)
        setLoaded({ key: loadKey, value: { state: 'error', message } })
      })
    return () => {
      stop = true
    }
  }, [recordId, loadKey])

  if (!recordId) return { state: 'ready', report: sampleReport, reviews: [], sample: true, reload }
  const current = loaded?.key === loadKey ? loaded.value : { state: 'loading' as const }
  return { ...current, reload } as Judgment
}
