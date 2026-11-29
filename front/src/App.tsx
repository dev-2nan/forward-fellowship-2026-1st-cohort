import { useEffect, useState } from 'react'
import { go, type Route, useRoute } from './app/route'
import { notice } from './data/mock/notice'
import type { Approval } from './data/types'
import { EligibilityCheck } from './screens/judge/EligibilityCheck'
import { JudgingScreen } from './screens/judging/JudgingScreen'
import { ReportScreen } from './screens/report/ReportScreen'
import { UploadScreen } from './screens/upload/UploadScreen'

const TITLES: Record<Route, string> = {
  upload: '파일 업로드',
  judging: '적합 판정 · 처리 중',
  judge: '적합 판정',
  report: '참여 판단 보고서',
}

/** 3단계 업로드 → 4단계 처리 중 → 4단계 판정 근거 → 5단계 보고서.
 *  1·2단계(공고 탐색·선택)는 다른 팀원이 만든다. 값 승인 기록은 4단계와 5단계가 함께 쓰도록 여기서 들고 있는다. */
export default function App() {
  const route = useRoute()
  const [approvals, setApprovals] = useState<Record<string, Approval | undefined>>({})
  useEffect(() => {
    document.title = `${TITLES[route]} · ${notice.number}`
  }, [route])

  switch (route) {
    case 'upload':
      return <UploadScreen onNext={() => go('judging')} />
    case 'judging':
      return <JudgingScreen onNext={() => go('judge')} />
    case 'judge':
      return <EligibilityCheck approvals={approvals} onApprove={(key, a) => setApprovals((prev) => ({ ...prev, [key]: a }))} onNext={() => go('report')} />
    case 'report':
      return <ReportScreen approvals={approvals} onBack={() => go('judge')} />
  }
}
