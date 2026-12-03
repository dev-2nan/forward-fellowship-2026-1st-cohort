import { useCallback, useState } from 'react'
import { BackOffline, startupStatus } from '../data/back/api'
import { notReadyReason, type NotReadyReason } from './ready'
import { useRecheck } from './useRecheck'

/** 3단계가 시작 버튼을 켜도 되는지 미리 안다(GET /startup, 바꾸지 않음). 화면에 들어올 때 · 창으로 돌아올 때 · 설정 팝업을 닫을 때 다시 읽는다.
 *  분석기에 닿지 못하면 막지 않고(offline) 누를 때의 오류에 맡긴다. 누르는 순간의 ensureReady 는 그대로 둔다. */
export function useReadiness(): { reason?: NotReadyReason; offline: boolean } {
  const [reason, setReason] = useState<NotReadyReason>()
  const [offline, setOffline] = useState(false)
  const check = useCallback(() => {
    startupStatus()
      .then((s) => {
        setOffline(false)
        setReason(notReadyReason(s))
      })
      .catch((e) => {
        setOffline(e instanceof BackOffline)
        setReason(undefined)
      })
  }, [])
  useRecheck(check)
  return { reason, offline }
}
