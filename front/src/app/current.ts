import { createContext, useContext } from 'react'
import type { HeaderNotice } from '../data/types'
import type { StepStamps } from './steps'

/** 지금 다루는 공고와 단계 도달 시각. App 이 채우고 화면 머리(WaybillHeader)와 진행 노선(StepFrame)이 읽는다.
 *  notice: undefined 면 예시 공고(mock), null 이면 고른 공고가 없음(1·2단계, 또는 3단계에서 파일을 직접 올림).
 *  emptyNote: notice 가 null 일 때 머리에 보일 안내. 없으면 "1단계에서 찾고 2단계에서 고른다" 안내.
 *  stamps: 이번에 실제로 지나간 단계의 시각. 비어 있는 단계는 예시 시각을 쓴다. */
export type Current = { notice?: HeaderNotice | null; emptyNote?: string; stamps: Partial<StepStamps> }

export const CurrentContext = createContext<Current>({ stamps: {} })

export const useCurrent = () => useContext(CurrentContext)
