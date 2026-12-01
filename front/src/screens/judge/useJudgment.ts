import { useEffect, useState } from 'react'
import { BackError, BackOffline, report as fetchReport, reviews as fetchReviews } from '../../data/back/api'
import type { JudgmentReport, Review } from '../../data/back/types'
import { sampleReport } from '../../data/mock/judgment'

export type Judgment =
  | { state: 'loading' }
  | { state: 'error'; message: string }
  | { state: 'ready'; report: JudgmentReport; reviews: Review[]; sample: boolean }

/** 4 · 5단계가 보는 판정 보고서와 사람의 검토들. 기록이 없으면(스토리, 3단계를 거치지 않고 연 화면) 예시 보고서를 쓴다 */
export function useJudgment(recordId?: string): Judgment {
  const [loaded, setLoaded] = useState<{ id: string; value: Judgment }>()
  useEffect(() => {
    if (!recordId) return
    let stop = false
    Promise.all([fetchReport(recordId), fetchReviews(recordId)])
      .then(([report, reviews]) => !stop && setLoaded({ id: recordId, value: { state: 'ready', report, reviews, sample: false } }))
      .catch((e: unknown) => {
        if (stop) return
        const message =
          e instanceof BackOffline
            ? '분석 백엔드에 연결하지 못했습니다. back 폴더에서 python -m bidkit serve 를 실행했는지 확인하세요.'
            : e instanceof BackError && e.status === 404
              ? `판정 보고서가 아직 없습니다(${e.message}). 분석이 끝났는지 4단계 처리 중 화면에서 확인하세요.`
              : e instanceof Error
                ? e.message
                : String(e)
        setLoaded({ id: recordId, value: { state: 'error', message } })
      })
    return () => {
      stop = true
    }
  }, [recordId])

  if (!recordId) return { state: 'ready', report: sampleReport, reviews: [], sample: true }
  return loaded?.id === recordId ? loaded.value : { state: 'loading' }
}
