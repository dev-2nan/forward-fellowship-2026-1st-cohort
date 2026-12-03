import { useEffect, useState } from 'react'
import { CurrentContext } from './app/current'
import { go, type Route, useRoute } from './app/route'
import { SettingsModalContext, type SettingsTab } from './app/settingsModal'
import { useFlow } from './app/useFlow'
import { SettingsDialog } from './components/SettingsDialog'
import { keepCollectorAlive } from './data/api'
import { startup } from './data/back/api'
import { EligibilityCheck } from './screens/judge/EligibilityCheck'
import { JudgingScreen } from './screens/judging/JudgingScreen'
import { ReportScreen } from './screens/report/ReportScreen'
import { SearchScreen } from './screens/search/SearchScreen'
import { HistoryScreen } from './screens/history/HistoryScreen'
import { openTarget } from './screens/history/records'
import { SelectScreen } from './screens/select/SelectScreen'
import { needsPerson } from './screens/setup/setup'
import { SetupScreen } from './screens/setup/SetupScreen'
import { StartScreen } from './screens/start/StartScreen'
import { TeamSettingsScreen } from './screens/team/TeamSettingsScreen'
import { CollectSettingsScreen } from './screens/collect/CollectSettingsScreen'
import { UploadScreen } from './screens/upload/UploadScreen'

const TITLES: Record<Route, string> = {
  start: '공고 분석',
  setup: '처음 실행 확인 · 설정',
  team: '팀 설정',
  collect: '공고 수집 설정',
  history: '분석 기록',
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
  // 헤더 "설정" 등에서 연 설정 팝업의 활성 탭. null 이면 닫혀 있다
  const [settingsTab, setSettingsTab] = useState<SettingsTab | null>(null)
  const onSettingsPage = route === 'setup' || route === 'team' || route === 'collect'
  const titleName = flow.current.notice?.title
  useEffect(() => {
    document.title = titleName ? `${TITLES[route]} · ${titleName}` : TITLES[route]
  }, [route, titleName])
  // 수집기는 열린 화면이 없으면 5분 뒤 꺼진다. 앱이 열려 있는 동안 살아 있다고 알린다
  useEffect(() => keepCollectorAlive(), [])
  // 화면이 켜질 때 한 번 처음 실행 확인(POST /startup). 기초 정리만 남았으면 백엔드가 스스로 시작하고,
  // 로그인 · 자료 폴더 · 팀 설정처럼 사람이 할 일이 남았으면 설정 팝업을 연다. 백엔드가 꺼져 있으면 그대로 둔다(1·2단계는 수집기만 씀)
  useEffect(() => {
    startup()
      .then((v) => needsPerson(v) && setSettingsTab((prev) => prev ?? 'setup'))
      .catch(() => {})
  }, [])

  // 다시 분석: 같은 공고의 새 기록으로 바꾸고 처리 중 화면에서 진행을 본다
  const again = (id: string) => {
    flow.againRecord(id)
    go('judging')
  }

  const openSettings = (tab: SettingsTab = 'setup') => {
    if (onSettingsPage) go(tab)
    else setSettingsTab(tab)
  }

  return (
    <SettingsModalContext value={{ openSettings, settingsOpen: settingsTab !== null }}>
      <CurrentContext value={flow.current}>
        {screen()}
        {settingsTab && !onSettingsPage && <SettingsDialog tab={settingsTab} onTab={setSettingsTab} onClose={() => setSettingsTab(null)} />}
      </CurrentContext>
    </SettingsModalContext>
  )

  function screen() {
    switch (route) {
      case 'start':
        return (
          <StartScreen
            onSearch={() => {
              flow.startSearch()
              go('search')
            }}
            onUpload={() => {
              flow.startDirectUpload()
              go('upload')
            }}
            onHistory={() => go('history')}
            shortlistCount={flow.shortlist.length}
            openNoticeCount={flow.shortlist.filter((n) => Boolean(flow.openNotices[n.noticeId])).length}
            onSelectShortlist={() => {
              flow.startSelect()
              go('select')
            }}
          />
        )
      case 'setup':
        return <SetupScreen onNext={() => go('start')} />
      case 'team':
        return <TeamSettingsScreen />
      case 'collect':
        return <CollectSettingsScreen />
      case 'history':
        return (
          <HistoryScreen
            onSearch={flow.openFreshTab}
            onDeleted={flow.forgetRecords}
            onOpen={(s) => {
              const target = openTarget(s)
              if (!target) return
              flow.openRecord(s, target)
              go(target)
            }}
          />
        )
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
            openNotices={flow.openNotices}
            onBack={() => go('search')}
            onNext={(n) => {
              flow.choose(n)
              go('upload')
            }}
            onBatchStarted={flow.openSelectBatchRecords}
          />
        )
      case 'upload':
        return (
          <UploadScreen
            // 탭이 바뀌거나 새 공고를 고를 때만 목록을 초기화한다(2단계 파일을 다 빼서 공고 연결만 끊을 때는 유지)
            key={`${flow.activeTabId}:${flow.uploadSession}`}
            notice={flow.chosen}
            received={flow.chosen && flow.downloads[flow.chosen.noticeId]?.files}
            onDetachNotice={flow.detachNotice}
            onStarted={flow.setRecordId}
            onBatchStarted={flow.openBatchRecords}
            onBack={() => go(flow.chosen ? 'select' : 'start')}
            onNext={() => go('judging')}
          />
        )
      case 'judging':
        return (
          <JudgingScreen
            key={flow.recordId ?? flow.activeTabId}
            recordId={flow.recordId}
            cancelling={flow.cancelling}
            onCancelRequested={flow.markCancelling}
            onCancelFailed={flow.unmarkCancelling}
            otherRunningCount={flow.otherRunningCount}
            onNext={() => go('judge')}
            onBack={() => go('upload')}
            onAgain={again}
            onNewTab={flow.newTab}
          />
        )
      case 'judge':
        return (
          <EligibilityCheck
            key={`${flow.activeTabId}:${flow.recordId ?? 'sample'}`}
            recordId={flow.recordId}
            onSaved={flow.saveReview}
            onNext={() => go('report')}
            onAgain={again}
          />
        )
      case 'report':
        return (
          <ReportScreen
            key={`${flow.activeTabId}:${flow.recordId ?? 'sample'}`}
            recordId={flow.recordId}
            review={flow.savedReview && flow.savedReview.recordId === flow.recordId ? flow.savedReview.review : undefined}
            onBack={() => go('judge')}
          />
        )
    }
  }
}
