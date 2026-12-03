import { useEffect, useRef } from 'react'
import { useSettingsModal } from './settingsModal'

/** 화면에 들어올 때, 앱 창으로 돌아올 때(창 활성화), 설정 팝업이 닫힐 때 check 를 부른다.
 *  3단계가 준비 상태와 검토할 공고 폴더 목록을 "다시 확인" 버튼 없이 새로 읽는 데 쓴다. */
export function useRecheck(check: () => void) {
  const { settingsOpen = false } = useSettingsModal()
  const latest = useRef(check)
  useEffect(() => {
    latest.current = check
  }, [check])

  useEffect(() => {
    latest.current()
    const recheck = () => {
      if (document.visibilityState === 'visible') latest.current()
    }
    window.addEventListener('focus', recheck)
    document.addEventListener('visibilitychange', recheck)
    return () => {
      window.removeEventListener('focus', recheck)
      document.removeEventListener('visibilitychange', recheck)
    }
  }, [])

  // 설정 팝업이 열렸다가 닫힐 때(처음 그릴 때는 위에서 이미 불렀다)
  const wasOpen = useRef(settingsOpen)
  useEffect(() => {
    if (wasOpen.current && !settingsOpen) latest.current()
    wasOpen.current = settingsOpen
  }, [settingsOpen])
}
