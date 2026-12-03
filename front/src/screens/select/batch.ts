/* 2단계(공고 선택) 병렬 다운로드 · 병렬 분석 시작 유틸리티.
   - 예외 공고 규칙은 3단계 FolderGroupList 와 맞춘다:
     · 예시 공고 / 다른 탭에서 분석 중 / 이미 받았는데 읽을 파일 0개 → 체크 불가
     · 다른 탭 분석 완료 → 기본 전체 선택에서 제외(수동 체크로 재분석 가능)
   - 나라장터(g2b) 부하를 피하기 위해 다운로드와 업로드는 동시성 제한(2건)으로 실행한다. */
import { fileFormat } from '../../app/format'
import { CollectorOffline, receivedFileContent } from '../../data/api'
import { uploadRecord } from '../../data/back/api'
import type { HistoryRecord } from '../../data/back/types'
import type { DownloadResult, FoundNotice, ReceivedFile } from '../../data/types'

export const DOWNLOAD_CONCURRENCY = 2
export const UPLOAD_CONCURRENCY = 2

export type OpenNoticeState = 'running' | 'done' | 'open'

/** 2단계 병렬 분석으로 생성된 (공고, 백엔드 기록) 쌍 */
export type SelectBatchItem = {
  notice: FoundNotice
  record: HistoryRecord
}

/** 받은 파일 중 백엔드가 실제로 분석할 수 있는 파일만 골라낸다(지원 형식 + 0B 제외) */
export function readableFiles(download?: DownloadResult): ReceivedFile[] {
  return (download?.files ?? []).filter((f) => Boolean(fileFormat(f.name)) && f.size > 0)
}

/** 병렬 선택 체크박스를 막아야 하는 사유. undefined 면 체크 가능 */
export function checkDisabledReason(
  n: FoundNotice,
  download: DownloadResult | undefined,
  tabState: OpenNoticeState | undefined,
): string | undefined {
  if (n.sample) return '예시 공고는 실제로 파일을 받을 수 없어 병렬 분석할 수 없습니다'
  if (tabState === 'running') return '이미 다른 탭에서 분석 중입니다'
  if (download && readableFiles(download).length === 0) {
    return '분석할 수 있는 파일(HWP·HWPX·PDF·DOCX·XLSX·XLSM·TXT)이 없습니다'
  }
  return undefined
}

/** "선택 가능 공고 모두 선택"의 대상인지(체크 가능하면서 이미 완료된 공고는 기본 제외) */
export function isDefaultCandidate(
  n: FoundNotice,
  download: DownloadResult | undefined,
  tabState: OpenNoticeState | undefined,
): boolean {
  return !checkDisabledReason(n, download, tabState) && tabState !== 'done'
}

export function downloadErrorMessage(e: unknown): string {
  if (e instanceof CollectorOffline) {
    return '공고 수집 프로그램이 실행되어 있지 않습니다. 수집 프로그램을 먼저 켠 뒤 다시 시도해 주세요. (실행 파일: collector 폴더 › run_windows.bat, 맥은 run_mac.command)'
  }
  return e instanceof Error ? e.message : String(e)
}

/** 동시 실행 수를 limit 개로 제한해 작업 목록을 병렬 실행한다 */
export async function runWithConcurrency<T>(
  items: T[],
  limit: number,
  worker: (item: T, index: number) => Promise<void>,
): Promise<void> {
  if (items.length === 0) return
  let cursor = 0
  const count = Math.min(Math.max(1, limit), items.length)
  await Promise.all(
    Array.from({ length: count }, async () => {
      while (cursor < items.length) {
        const idx = cursor++
        await worker(items[idx], idx)
      }
    }),
  )
}

/** 선택된 공고들의 분석 가능 파일을 수집기에서 읽어 백엔드에 공고별 기록으로 등록한다.
 *  등록 결과는 입력한 공고 순서를 그대로 유지한다. */
export async function uploadSelectBatch(
  targets: Array<{ notice: FoundNotice; files: ReceivedFile[] }>,
  onProgress?: (done: number, total: number) => void,
): Promise<SelectBatchItem[]> {
  const results = new Array<SelectBatchItem>(targets.length)
  let done = 0
  onProgress?.(0, targets.length)
  await runWithConcurrency(targets, UPLOAD_CONCURRENCY, async ({ notice, files }, idx) => {
    const contents = await Promise.all(files.map((f) => receivedFileContent(notice.noticeId, f.name)))
    const record = await uploadRecord(notice.title, contents)
    results[idx] = { notice, record }
    done += 1
    onProgress?.(done, targets.length)
  })
  return results
}
