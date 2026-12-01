import { useEffect, useState } from 'react'
import { CurrentContext } from './app/current'
import { go, type Route, useRoute } from './app/route'
import { useFlow } from './app/useFlow'
import { keepCollectorAlive } from './data/api'
import type { Review } from './data/back/types'
import { EligibilityCheck } from './screens/judge/EligibilityCheck'
import { JudgingScreen } from './screens/judging/JudgingScreen'
import { ReportScreen } from './screens/report/ReportScreen'
import { SearchScreen } from './screens/search/SearchScreen'
import { SelectScreen } from './screens/select/SelectScreen'
import { UploadScreen } from './screens/upload/UploadScreen'

const TITLES: Record<Route, string> = {
  search: '공고 탐색',
  select: '공고 선택',
  upload: '파일 업로드',
  judging: '적합 판정 · 처리 중',
  judge: '적합 판정',
  report: '참여 판단 보고서',
}

/** 1단계 공고 탐색 → 2단계 공고 선택 → 3단계 업로드 → 4단계 처리 중 → 4단계 판정 근거 → 5단계 보고서.
 *  1·2단계는 수집기(collector/), 3~5단계는 분석 백엔드(back/)를 쓴다. 고른 공고 · 받은 파일 · 기록 번호는 useFlow 가,
 *  4단계에서 방금 저장한 최종 판정은 여기서 들고 있는다(예시 보고서는 백엔드에 저장되지 않으므로). */
export default function App() {
  const route = useRoute()
  const flow = useFlow(route)
  // 4단계에서 저장한 최종 판정. 실제 기록이면 백엔드에도 저장돼 있고, 예시 보고서면 여기에만 있다
  // 어느 기록의 검토인지 함께 둔다. 다른 기록(다른 공고)의 보고서에 이 값이 섞이지 않게 5단계는 기록 번호가 같을 때만 쓴다
  const [saved, setSaved] = useState<{ recordId?: string; review: Review }>()
  const number = flow.current.notice?.numberCode
  useEffect(() => {
    document.title = number ? `${TITLES[route]} · ${number}` : TITLES[route]
  }, [route, number])
  // 수집기는 열린 화면이 없으면 5분 뒤 꺼진다. 앱이 열려 있는 동안 살아 있다고 알린다
  useEffect(() => keepCollectorAlive(), [])

  return <CurrentContext value={flow.current}>{screen()}</CurrentContext>

  function screen() {
    switch (route) {
      case 'search':
        return <SearchScreen result={flow.result} onResult={flow.setResult} shortlist={flow.shortlist} onToggle={flow.toggle} onNext={() => go('select')} />
      case 'select':
        return (
          <SelectScreen
            shortlist={flow.shortlist}
            picked={flow.picked}
            onPick={flow.pick}
            downloads={flow.downloads}
            onDownloaded={flow.setDownload}
            onBack={() => go('search')}
            onNext={(n) => {
              flow.choose(n)
              go('upload')
            }}
          />
        )
      case 'upload':
        return (
          <UploadScreen
            // 공고가 바뀌면 3단계 목록을 새로 시작한다
            key={flow.chosen?.noticeId ?? 'direct'}
            notice={flow.chosen}
            received={flow.chosen && flow.downloads[flow.chosen.noticeId]?.files}
            onStarted={flow.setRecordId}
            onNext={() => go('judging')}
          />
        )
      case 'judging':
        return <JudgingScreen recordId={flow.recordId} onNext={() => go('judge')} onBack={() => go('upload')} />
      case 'judge':
        return <EligibilityCheck recordId={flow.recordId} onSaved={(review) => setSaved({ recordId: flow.recordId, review })} onNext={() => go('report')} />
      case 'report':
        return <ReportScreen recordId={flow.recordId} review={saved && saved.recordId === flow.recordId ? saved.review : undefined} onBack={() => go('judge')} />
    }
  }
}
