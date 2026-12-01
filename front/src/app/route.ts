import { useEffect, useState } from 'react'

/* 화면 경로. 라이브러리 없이 주소의 # 뒤를 쓴다(새로고침해도 같은 화면, 주소를 공유할 수 있음).
   1 search(공고 탐색) → 2 select(공고 선택) → 3 upload → 4 judging · judge → 5 report. 처음 열면 1단계부터 시작한다. */
export const ROUTES = ['search', 'select', 'upload', 'judging', 'judge', 'report'] as const
export type Route = (typeof ROUTES)[number]

const DEFAULT: Route = 'search'

function read(): Route {
  const r = window.location.hash.replace(/^#\/?/, '')
  return (ROUTES as readonly string[]).includes(r) ? (r as Route) : DEFAULT
}

export function go(route: Route) {
  window.location.hash = `/${route}`
}

export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(read)
  useEffect(() => {
    const on = () => {
      setRoute(read())
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])
  return route
}
