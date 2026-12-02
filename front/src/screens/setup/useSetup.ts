import { useCallback, useEffect, useState } from 'react'
import { BackOffline, buildEnvironment, environmentProgress, llmLogin, startup, startupStatus } from '../../data/back/api'
import type { StartupView } from '../../data/back/models'
import type { ProgressEvent } from '../../data/back/types'

/** 처음 실행 확인을 다시 읽는 간격. 로그인 창을 연 뒤나 기초 정리가 도는 동안만 읽는다 */
const POLL_MS = 2000

export type Setup = {
  view?: StartupView
  /** 기초 정리 진행 알림. 기초 정리가 돌았거나 도는 중일 때만 */
  events: ProgressEvent[]
  /** 분석 백엔드에 닿지 못함 */
  offline: boolean
  error?: string
  /** 로그인 창을 열고 로그인이 끝나기를 기다리는 중 */
  waitingLogin: boolean
  /** 확인하고, 기초 정리만 남았으면 백엔드가 시작한다(POST /startup) */
  check: () => Promise<void>
  login: () => Promise<void>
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
  const polling = running || (waitingLogin && !loggedIn)

  // 로그인 창을 연 뒤, 기초 정리가 도는 동안 몇 초마다 다시 읽는다
  useEffect(() => {
    if (!polling) return
    let stop = false
    let timer: number | undefined
    const read = async () => {
      try {
        let next = await startupStatus()
        if (stop) return
        // 로그인이 끝났으면 한 번 더 확인한다(POST). 나머지가 다 됐으면 이때 기초 정리가 자동으로 시작한다
        if (waitingLogin && next.status.checks[0]?.ok) {
          setWaitingLogin(false)
          next = await startup()
          if (stop) return
        }
        setView(next)
        if (next.job.state !== 'idle') setEvents(await environmentProgress())
      } catch (e) {
        if (!stop) fail(e)
      }
      if (!stop) timer = window.setTimeout(read, POLL_MS)
    }
    timer = window.setTimeout(read, POLL_MS)
    return () => {
      stop = true
      window.clearTimeout(timer)
    }
  }, [polling, waitingLogin])

  const login = useCallback(async () => {
    try {
      await llmLogin()
      setError(undefined)
      setWaitingLogin(true)
    } catch (e) {
      fail(e)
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

  return { view, events, offline, error, waitingLogin, check, login, rebuild }
}
