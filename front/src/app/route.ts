import { useEffect, useState } from 'react'

/* 화면 경로. 라이브러리 없이 주소의 # 뒤를 쓴다(새로고침해도 같은 화면, 주소를 공유할 수 있음).
   start(공고 분석 시작: 1단계 · 3단계 선택)에서 1 search(공고 탐색) → 2 select(공고 선택) → 3 upload → 4 judging · judge → 5 report로 이어진다.
   setup(처음 실행 확인 · 내 컴퓨터 설정), team(팀 설정), collect(공고 수집 설정), history(분석 기록)는 단계 밖의 화면이다. setup · team · collect 는 설정 화면의 탭이다. 로그인 · 자료 폴더 · 팀 설정이 안 됐으면 App 이 여기로 보낸다. */
export const ROUTES = ['start', 'setup', 'team', 'collect', 'history', 'search', 'select', 'upload', 'judging', 'judge', 'report'] as const
export type Route = (typeof ROUTES)[number]

const DEFAULT: Route = 'start'

function read(): Route {
  const r = window.location.hash.replace(/^#\/?/, '')
  return (ROUTES as readonly string[]).includes(r) ? (r as Route) : DEFAULT
}

const listeners = new Set<() => void>()

export function go(route: Route) {
  const target = `#/${route}`
  if (window.location.hash !== target) window.location.hash = `/${route}`
  // hashchange 는 비동기로 오므로 같은 클릭 이벤트 안의 탭 전환 상태와 한 프레임에 함께 반영되게 즉시 알린다
  for (const fn of listeners) fn()
}

export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(read)
  useEffect(() => {
    const on = () => {
      const next = read()
      setRoute((prev) => {
        if (prev !== next) window.scrollTo(0, 0)
        return next
      })
    }
    listeners.add(on)
    window.addEventListener('hashchange', on)
    return () => {
      listeners.delete(on)
      window.removeEventListener('hashchange', on)
    }
  }, [])
  return route
}
