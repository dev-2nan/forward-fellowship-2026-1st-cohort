import { useCallback, useEffect, useState } from 'react'
import { BackOffline, buildEnvironment, environmentProgress, llmLogin, llmLogout, startup, startupStatus } from '../../data/back/api'
import type { StartupView } from '../../data/back/models'
import type { ProgressEvent } from '../../data/back/types'

/** 기초 정리가 도는 동안 진행을 다시 읽는 간격 */
const POLL_MS = 2000
/** 로그인이 안 된 동안 로그인됐는지 다시 읽는 간격. 읽을 때마다 백엔드가 claude 명령을 한 번 실행하므로(토큰은 안 씀) 조금 길게 */
const LOGIN_POLL_MS = 4000
/** 분석기에 닿지 못했을 때 다시 연결해 보는 간격 */
const OFFLINE_POLL_MS = 5000

export type Setup = {
  view?: StartupView
  /** 기초 정리 진행 알림. 기초 정리가 돌았거나 도는 중일 때만 */
  events: ProgressEvent[]
  /** 분석 백엔드에 닿지 못함 */
  offline: boolean
  error?: string
  /** 이 화면에서 로그인 창을 열었음(버튼 글자만 바꾼다. 로그인 확인은 이 값과 상관없이 로그인이 안 된 동안 계속한다) */
  waitingLogin: boolean
  /** 확인하고, 기초 정리만 남았으면 백엔드가 시작한다(POST /startup) */
  check: () => Promise<void>
  login: () => Promise<void>
  /** 로그아웃. 끝나면 true(확인 팝업을 닫는다). 상태를 바로 다시 읽어 1번 줄이 "할 일"이 되고 자동 확인이 다시 돈다 */
  logout: () => Promise<boolean>
  /** 회사 자료 기초 정리를 지금 다시 한다(POST /environment/build). 바뀐 파일만 다시 읽으므로 대개 몇 초면 끝난다 */
  rebuild: () => Promise<void>
}

/** 처음 실행 확인(POST · GET /startup)과 로그인 · 기초 정리 기다리기. 흐름은 back/handover/README.md 2절 */
export function useSetup(): Setup {
  const [view, setView] = useState<StartupView>()
  const [events, setEvents] = useState<ProgressEvent[]>([])
  const [offline, setOffline] = useState(false)
  const [error, setError] = useState<string>()
  const [waitingLogin, setWaitingLogin] = useState(false)

  const fail = (e: unknown) => {
    setOffline(e instanceof BackOffline)
    setError(e instanceof BackOffline ? undefined : e instanceof Error ? e.message : String(e))
  }

  const check = useCallback(async () => {
    try {
      const next = await startup()
      setView(next)
      setOffline(false)
      setError(undefined)
      if (next.job.state !== 'idle') setEvents(await environmentProgress())
    } catch (e) {
      fail(e)
    }
  }, [])

  // 화면이 켜질 때 한 번 확인한다(기초 정리만 남았으면 백엔드가 시작한다)
  useEffect(() => {
    let stop = false
    startup()
      .then(async (next) => {
        if (stop) return
        setView(next)
        if (next.job.state !== 'idle') setEvents(await environmentProgress())
      })
      .catch((e: unknown) => !stop && fail(e))
    return () => {
      stop = true
    }
  }, [])

  const running = view?.job.state === 'running'
  const loggedIn = view?.status.checks[0]?.ok ?? false
  /** 로그인이 안 됨: 로그인 버튼을 눌렀는지와 상관없이 확인한다(설정 팝업을 닫았다 열거나 탭을 오가도 이어지게) */
  const needsLogin = view != null && !loggedIn
  const ready = view?.status.ready ?? false
  const polling = (running || needsLogin) && !offline

  // 기초 정리가 도는 동안, 로그인이 안 된 동안 몇 초마다 다시 읽는다
  useEffect(() => {
    if (!polling) return
    let stop = false
    let timer: number | undefined
    const read = async () => {
      try {
        let next = await startupStatus()
        if (stop) return
        // 로그인이 막 됐으면 한 번 더 확인한다(POST). 나머지가 다 됐으면 이때 기초 정리가 자동으로 시작한다
        if (needsLogin && next.status.checks[0]?.ok) {
          setWaitingLogin(false)
          next = await startup()
          if (stop) return
        }
        setView(next)
        if (next.job.state !== 'idle') setEvents(await environmentProgress())
      } catch (e) {
        if (!stop) fail(e)
      }
      if (!stop) timer = window.setTimeout(read, running ? POLL_MS : LOGIN_POLL_MS)
    }
    timer = window.setTimeout(read, running ? POLL_MS : LOGIN_POLL_MS)
    return () => {
      stop = true
      window.clearTimeout(timer)
    }
  }, [polling, running, needsLogin])

  // 분석기에 닿지 못하면 몇 초마다 다시 연결해 본다(분석기를 켜면 저절로 이어진다)
  useEffect(() => {
    if (!offline) return
    const timer = window.setInterval(() => void check(), OFFLINE_POLL_MS)
    return () => window.clearInterval(timer)
  }, [offline, check])

  // 준비가 덜 됐으면 앱 창으로 돌아올 때 바로 확인한다(브라우저에서 로그인을 마치고 돌아올 때, 탐색기에서 폴더를 바꾼 뒤)
  useEffect(() => {
    if (ready && !offline) return
    const recheck = () => {
      if (document.visibilityState === 'visible') void check()
    }
    window.addEventListener('focus', recheck)
    document.addEventListener('visibilitychange', recheck)
    return () => {
      window.removeEventListener('focus', recheck)
      document.removeEventListener('visibilitychange', recheck)
    }
  }, [ready, offline, check])

  const login = useCallback(async () => {
    try {
      await llmLogin()
      setError(undefined)
      setWaitingLogin(true)
    } catch (e) {
      fail(e)
    }
  }, [])

  const logout = useCallback(async () => {
    try {
      await llmLogout()
      setError(undefined)
      setWaitingLogin(false)
      setView(await startupStatus())
      return true
    } catch (e) {
      fail(e)
      return false
    }
  }, [])

  const rebuild = useCallback(async () => {
    try {
      await buildEnvironment()
      setError(undefined)
      // 시작했으면 job 이 running 이 되어 위의 폴링이 진행을 읽는다
      setView(await startupStatus())
      setEvents(await environmentProgress())
    } catch (e) {
      fail(e)
    }
  }, [])

  return { view, events, offline, error, waitingLogin, check, login, logout, rebuild }
}
