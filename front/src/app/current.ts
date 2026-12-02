import { createContext, useContext } from 'react'
import type { Verdict } from '../data/back/types'
import type { HeaderNotice } from '../data/types'
import type { StepStamps } from './steps'

export type TabLiveStatus = {
  state: 'running' | 'done' | 'failed' | 'cancelled' | 'waiting'
  /** 진행 단계 요약 (예: "6/9") */
  progress?: string
  /** 완료 시 표시할 판정 (최종 판정 우선, 없으면 자동 판정) */
  verdict?: Verdict
  /** 사용자가 이 기록의 분석 취소를 요청해 중단 대기 중인지 */
  cancelling?: boolean
}

export type WorkspaceTabItem = {
  id: string
  title: string
  /** 아직 공고를 고르지 않은 빈 탭인지 */
  empty: boolean
  active: boolean
  recordId?: string
  status?: TabLiveStatus
}

export type WorkspaceTabs = {
  items: WorkspaceTabItem[]
  onSelect: (tabId: string) => void
  onClose: (tabId: string) => void
  /** 실행 중인 탭을 "분석 취소하고 닫기" 할 때 호출 */
  onCancelAndClose?: (tabId: string) => Promise<void>
  onNew: () => void
}

/** 지금 다루는 공고와 단계 도달 시각. App 이 채우고 화면 머리(NoticeTabBar · WaybillHeader)와 진행 노선(StepFrame)이 읽는다.
 *  notice: undefined 면 예시 공고(mock), null 이면 고른 공고가 없음(1·2단계, 또는 3단계에서 파일을 직접 올림).
 *  emptyNote: notice 가 null 일 때 머리에 보일 안내. 없으면 "1단계에서 찾고 2단계에서 고른다" 안내.
 *  stamps: 이번에 실제로 지나간 단계의 시각. 비어 있는 단계는 예시 시각을 쓴다.
 *  workspace: 실제 앱의 크롬 탭형 다중 공고 상태(스토리북에서는 비워 두고 WaybillHeader 를 그대로 그린다). */
export type Current = {
  notice?: HeaderNotice | null
  emptyNote?: string
  stamps: Partial<StepStamps>
  workspace?: WorkspaceTabs
}

export const CurrentContext = createContext<Current>({ stamps: {} })

export const useCurrent = () => useContext(CurrentContext)
