/* 분석을 시작하기 전에 준비가 됐는지 확인한다(GET /startup, 바꾸지 않음).
   백엔드는 회사 자료 기초 정리가 없거나 도는 중이어도 분석을 받아 빈 카드 · 오래된 카드로 판정을 낸다(back/bidkit/workflows.py refresh_environment).
   그런 판정은 회사 자료와 비교하지 못한 것이라 쓸 수 없으므로, 화면에서 먼저 막고 설정으로 안내한다. 3단계 시작과 다시 분석이 부른다. */
import { startupStatus } from '../data/back/api'
import type { StartupView } from '../data/back/models'
import { aiText } from './format'
import { cleanRoleText } from './roles'

/** 준비가 안 돼 분석을 시작하지 않았을 때. 화면은 "설정에서 확인" 버튼을 함께 보여 준다 */
export class NotReady extends Error {}

/** 분석을 시작할 수 없는 이유(시작할 수 있으면 undefined). building: 기초 정리가 도는 중이라 기다리면 된다 */
export type NotReadyReason = { building: boolean; message: string }

export function notReadyReason(s: StartupView): NotReadyReason | undefined {
  if (s.job.state === 'running') return { building: true, message: '회사 자료 기초 정리 중 · 끝나면 시작할 수 있습니다' }
  if (!s.status.ready) return { building: false, message: `분석 전에 할 일: ${aiText(cleanRoleText(s.status.next_step))}` }
  return undefined
}

export async function ensureReady(): Promise<void> {
  const reason = notReadyReason(await startupStatus())
  if (reason) throw new NotReady(reason.message)
}
