/* 분석 백엔드의 요청 · 응답 모양 가운데 스키마 파일(types.ts 생성물)에 없는 것.
   정본: back/bidkit/api.py 의 "요청·응답 모양" 절(Message, LoginStatus, JobState, EnvironmentView, StartupView,
   BuildRequest, FolderRequest, StartRequest, ReviewRequest). 백엔드가 바꾸면 여기도 손으로 맞춘다. */
import type { EnvironmentInfo, QualitativeRating, StartupStatus, Verdict } from './types'

/** 짧은 답 */
export type Message = { message: string }

/** LLM을 부를 준비가 됐는지 (토큰을 쓰지 않는 확인) */
export type LoginStatus = {
  ready: boolean
  message: string
  /** claude_code (구독) / api */
  provider: string
}

/** 서버 안에서 따로 도는 일 하나의 상태 */
export type JobState = {
  state: 'idle' | 'running' | 'done' | 'failed'
  /** failed 이면 이유 */
  message: string
}

/** 기초 정리(환경세팅) 정보와 상태 */
export type EnvironmentView = {
  /** 아직 안 했으면 null */
  info: EnvironmentInfo | null
  /** 다시 돌려야 하는 이유. 비어 있으면 그대로 써도 된다 */
  stale_reasons: string[]
  job: JobState
}

/** 처음 실행 확인과 기초 정리 상태 (GET·POST /startup) */
export type StartupView = {
  status: StartupStatus
  /** 기초 정리가 도는지. running 이면 /environment/progress 로 진행을 읽는다 */
  job: JobState
  /** 이번 요청으로 기초 정리를 시작했는지 */
  started_build: boolean
}

/** 이 컴퓨터의 폴더 고르기 창에서 고른 폴더(POST /system/folder-dialog). 창을 닫았으면 빈 글자 */
export type FolderDialogResult = { path: string }

/** 기초 정리 시작 */
export type BuildRequest = {
  llm?: boolean
  /** 저장된 LLM 결과를 무시하고 다시 부른다 */
  refresh?: boolean
}

/** 분석 시작 */
export type StartRequest = {
  record_ids?: string[]
  /** 아직 분석하지 않은 기록 전부 */
  waiting?: boolean
  llm?: boolean
  refresh?: Array<'labels' | 'judgment'>
}

/** 사람의 최종 판정. 자동 판정과 다르면 reason 이 꼭 있어야 한다(없으면 400) */
export type ReviewRequest = {
  final_verdict: Verdict
  reason?: string
  ratings?: Record<string, QualitativeRating>
  memo?: string
}
