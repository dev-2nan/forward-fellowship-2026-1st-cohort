/* 다시 분석: 같은 공고 파일로 새 기록을 만들고(POST /records/{id}/again, 이전 기록은 그대로) 곧바로 분석을 시작한다(POST /records/start).
   팀 설정을 바꾼 뒤 새 기준으로 판정하거나, LLM 로그인이 끊겨 판정이 불완전했을 때 쓴다. 4단계 판정 화면과 처리 중 화면의 실패 안내에서 부른다. */
import { recordAgain, startRecords } from '../data/back/api'
import { ensureReady } from './ready'

/** 새 기록 번호를 돌려준다. 진행은 4단계 처리 중 화면이 읽는다 */
export async function analyzeAgain(recordId: string): Promise<string> {
  await ensureReady()
  const next = await recordAgain(recordId)
  await startRecords({ record_ids: [next.record_id] })
  return next.record_id
}
