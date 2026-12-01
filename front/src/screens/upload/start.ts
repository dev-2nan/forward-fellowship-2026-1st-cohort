/* 3단계 "적합 판정 시작": 화면 목록에 남은 파일을 모아 분석 백엔드에 올리고 분석을 시작한다.
   수집기에서 받은 파일은 이름만 알므로 수집기에서 내용을 받아 온다(collector /api/notice-file).
   직접 끌어 놓은 파일은 브라우저가 가진 File 을 그대로 올린다. */
import { CollectorOffline, receivedFileContent } from '../../data/api'
import { NotReady } from '../../app/ready'
import { BackError, BackOffline, startRecords, uploadRecord } from '../../data/back/api'

/** 화면 목록의 파일 하나. local 이 있으면 직접 올린 파일, 없으면 수집기에서 받은 파일 */
export type UploadSource = { name: string; local?: File }

/** 오류를 사용자가 할 일이 보이는 문장으로 바꾼다. 백엔드의 거절 이유(한글 detail)는 그대로 쓴다 */
export function startError(e: unknown): string {
  if (e instanceof BackOffline) return '분석 백엔드에 연결하지 못했습니다. back 폴더에서 python -m bidkit serve 를 실행했는지 확인하세요.'
  if (e instanceof CollectorOffline)
    return '수집기에 연결하지 못해 2단계에서 받은 파일을 가져오지 못했습니다. collector 폴더의 run_windows.bat(맥은 run_mac.command)을 실행했는지 확인하세요.'
  if (e instanceof BackError || e instanceof NotReady) return e.message
  return e instanceof Error ? e.message : '분석을 시작하지 못했습니다.'
}

/** 파일을 올려 기록 하나를 만든다. 수집기 파일은 noticeId 의 폴더에서 받아 온다 */
export async function uploadFiles(name: string, files: UploadSource[], noticeId?: string): Promise<string> {
  const contents = await Promise.all(
    files.map((f) => {
      if (f.local) return f.local
      if (!noticeId) throw new Error(`${f.name}: 어느 공고의 파일인지 모릅니다. 파일을 직접 올리세요.`)
      return receivedFileContent(noticeId, f.name)
    }),
  )
  const record = await uploadRecord(name, contents)
  return record.record_id
}

/** 기록 하나의 분석을 시작한다(202). 진행은 4단계 처리 중 화면이 읽는다 */
export async function startAnalysis(recordId: string): Promise<void> {
  await startRecords({ record_ids: [recordId] })
}
