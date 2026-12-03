/* 분석을 시작하기 전에 준비가 됐는지 확인한다(GET /startup, 바꾸지 않음).
   백엔드는 회사 자료 기초 정리가 없거나 도는 중이어도 분석을 받아 빈 카드 · 오래된 카드로 판정을 낸다(back/bidkit/workflows.py refresh_environment).
   그런 판정은 회사 자료와 비교하지 못한 것이라 쓸 수 없으므로, 화면에서 먼저 막고 설정으로 안내한다. 3단계 시작과 다시 분석이 부른다. */
import { startupStatus } from '../data/back/api'
import { aiText } from './format'
import { cleanRoleText } from './roles'

/** 준비가 안 돼 분석을 시작하지 않았을 때. 화면은 "설정에서 확인" 버튼을 함께 보여 준다 */
export class NotReady extends Error {}

export async function ensureReady(): Promise<void> {
  const s = await startupStatus()
  if (s.job.state === 'running')
    throw new NotReady('회사 자료 기초 정리가 진행 중입니다. 끝난 뒤에 분석을 시작해 주세요. 진행 상황은 설정의 "준비 확인"에서 볼 수 있습니다.')
  if (!s.status.ready) throw new NotReady(`아직 분석할 준비가 되지 않았습니다. 다음 할 일: ${aiText(cleanRoleText(s.status.next_step))}`)
}
