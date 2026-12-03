import { createContext, useContext } from 'react'
import { go } from './route'

export type SettingsTab = 'setup' | 'team' | 'collect'

/** 설정 화면이 팝업(Dialog) 안에서 열렸을 때 받는 제어 함수 */
export type SettingsModalProps = {
  onClose: () => void
  onTab: (tab: SettingsTab) => void
}

export type SettingsModalApi = {
  /** 설정 팝업을 연다. 탭을 지정하지 않으면 첫 탭(준비 확인 · 내 컴퓨터 설정)으로 연다 */
  openSettings: (tab?: SettingsTab) => void
  /** 설정 팝업이 열려 있는지. 닫힐 때 3단계가 준비 상태 · 폴더 목록을 다시 읽는다 */
  settingsOpen?: boolean
}

/** 설정 팝업을 여는 컨텍스트. App 이 채우고 AppBar · 1단계 · 3단계 등 어디서나 페이지 이동 없이 설정을 연다.
 *  컨텍스트가 없으면(스토리 등) 기존 해시 경로로 이동한다. */
export const SettingsModalContext = createContext<SettingsModalApi>({
  openSettings: (tab = 'setup') => go(tab),
})

export const useSettingsModal = () => useContext(SettingsModalContext)
