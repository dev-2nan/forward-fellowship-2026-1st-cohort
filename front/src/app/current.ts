import { createContext, useContext } from 'react'
import type { HeaderNotice } from '../data/types'
import type { StepStamps } from './steps'

/** 지금 다루는 공고와 단계 도달 시각. App 이 채우고 화면 머리(WaybillHeader)와 진행 노선(StepFrame)이 읽는다.
 *  notice: undefined 면 예시 공고(mock), null 이면 아직 고른 공고가 없음(1·2단계).
 *  stamps: 이번에 실제로 지나간 단계의 시각. 비어 있는 단계는 예시 시각을 쓴다. */
export type Current = { notice?: HeaderNotice | null; stamps: Partial<StepStamps> }

export const CurrentContext = createContext<Current>({ stamps: {} })

export const useCurrent = () => useContext(CurrentContext)
