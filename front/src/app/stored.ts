import { useEffect, useState } from 'react'

const PREFIX = 'flow:'

/** sessionStorage 에 같이 저장되는 상태. 같은 탭에서 새로고침해도 값이 남고, 탭을 닫으면 사라진다.
 *  저장하거나 읽지 못하면(사생활 보호 모드 등) 보통의 상태처럼 메모리에만 둔다. */
export function useStoredState<T>(key: string, initial: T) {
  const [value, setValue] = useState<T>(() => {
    try {
      const raw = sessionStorage.getItem(PREFIX + key)
      return raw === null ? initial : (JSON.parse(raw) as T)
    } catch {
      return initial
    }
  })
  useEffect(() => {
    try {
      if (value === undefined) sessionStorage.removeItem(PREFIX + key)
      else sessionStorage.setItem(PREFIX + key, JSON.stringify(value))
    } catch {
      // 저장하지 못해도 화면은 그대로 쓴다
    }
  }, [key, value])
  return [value, setValue] as const
}
