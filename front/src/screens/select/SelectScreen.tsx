import { ArrowLeft, ArrowRight, Check, FileText, LoaderCircle } from 'lucide-react'
import { useState } from 'react'
import { fileFormat } from '../../app/format'
import { NoticeLog } from '../../components/NoticeLog'
import { BarNum, BarSep, StepBar, StepFrame, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { StateText } from '../../components/ui/StateText'
import { CollectorOffline, downloadNotice } from '../../data/api'
import { sampleReceived } from '../../data/mock/search'
import type { DownloadResult, FoundNotice } from '../../data/types'
import { NoticeDetail } from './NoticeDetail'

type Props = {
  shortlist: FoundNotice[]
  picked?: FoundNotice
  onPick?: (noticeId: string) => void
  downloads?: Record<string, DownloadResult>
  onDownloaded?: (noticeId: string, d: DownloadResult) => void
  /** 이미 다른 탭에 열려 있거나 분석 중인 공고 상태(noticeId → 상태) */
  openNotices?: Record<string, 'running' | 'done' | 'open'>
  onBack?: () => void
  onNext?: (n: FoundNotice) => void
}

/** 2단계 공고 선택. 1단계에서 체크한 공고 중 한 건을 골라 원문과 첨부를 확인하고, 첨부파일을 받은 뒤 3단계로 넘긴다.
 *  파일은 수집기(collector/)가 '공고명_마감일' 폴더에 받는다. */
export function SelectScreen({ shortlist, picked, onPick, downloads = {}, onDownloaded, openNotices = {}, onBack, onNext }: Props) {
  const [busyId, setBusyId] = useState<string>()
  const [errors, setErrors] = useState<Record<string, string>>({})

  const download = async (n: FoundNotice) => {
    setBusyId(n.noticeId)
    setErrors((prev) => ({ ...prev, [n.noticeId]: '' }))
    try {
      if (n.sample) {
        // 예시 결과: 수집기가 없어 받지 않고, 예시 공고를 찾은 날(sampleCapturedAt) 받아 둔 파일 목록을 보여 준다
        onDownloaded?.(n.noticeId, { folder: '', saved: [], skipped: [], failed: [], files: sampleReceived[n.noticeId] ?? [] })
      } else {
        onDownloaded?.(n.noticeId, await downloadNotice(n))
      }
    } catch (e) {
      const msg = e instanceof CollectorOffline ? '공고 수집 프로그램이 실행되어 있지 않습니다. 수집 프로그램을 먼저 켠 뒤 다시 시도해 주세요. (실행 파일: collector 폴더 › run_windows.bat, 맥은 run_mac.command)' : e instanceof Error ? e.message : String(e)
      setErrors((prev) => ({ ...prev, [n.noticeId]: msg }))
    } finally {
      setBusyId(undefined)
    }
  }

  const received = (n: FoundNotice) => downloads[n.noticeId]?.files.length ?? 0
  const readableReceived = (n: FoundNotice) => (downloads[n.noticeId]?.files ?? []).filter((f) => Boolean(fileFormat(f.name))).length
  const ready = picked && readableReceived(picked) > 0
  const doneCount = shortlist.filter((n) => received(n) > 0).length

  return (
    <StepFrame
      step="select"
      note={picked ? picked.noticeId : undefined}
      footer={
        <StepBar
          summary={
            <p>
              살펴볼 공고 <BarNum>{shortlist.length}</BarNum>건
              <BarSep />
              첨부를 받은 공고 <BarNum>{doneCount}</BarNum>건
              {picked && !ready && (
                <>
                  <BarSep />
                  {received(picked) > 0
                    ? '받은 파일 중 분석할 수 있는 형식(HWP·HWPX·PDF·DOCX·XLSX·XLSM·TXT)이 없습니다'
                    : '고른 공고의 첨부파일을 받으면 3단계로 넘어갈 수 있습니다'}
                </>
              )}
            </p>
          }
          actions={
            <>
              <Button onClick={onBack} icon={<ArrowLeft aria-hidden size={16} />}>
                1단계로
              </Button>
              <Button variant="primary" disabled={!ready} onClick={() => picked && onNext?.(picked)} trailingIcon={<ArrowRight aria-hidden size={17} />}>
                이 공고로 파일 업로드
              </Button>
            </>
          }
        />
      }
    >
      <WorkArea layout="split" scroll={false}>
        <div className="flex min-h-0 min-w-0 flex-col gap-3">
          {picked?.sample && (
            <Callout kind="note" title="예시 결과입니다">
              수집기에 연결되지 않아 1단계에서 예시 공고를 골랐습니다. 첨부파일은 실제로 받지 않고, 받아 둔 파일 목록만 보여 줍니다.
            </Callout>
          )}
          {picked?.source === 'demo' && (
            <Callout kind="note" title="데모 · 가상 공고입니다">
              수집기의 시연용 가상 데이터입니다. 받는 첨부파일도 내용이 비어 있는 시연용 파일입니다.
            </Callout>
          )}
          <NoticeLog
            label="살펴볼 공고"
            items={shortlist}
            mode="pick"
            selected={picked ? [picked.noticeId] : []}
            onPress={(n) => onPick?.(n.noticeId)}
            status={(n) => {
              const tabState = openNotices[n.noticeId]
              if (tabState === 'running')
                return (
                  <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-caption font-semibold text-track-ink">
                    <LoaderCircle aria-hidden size={12} strokeWidth={2.5} className="animate-spin" />
                    다른 탭에서 분석 중
                  </span>
                )
              if (tabState === 'done')
                return (
                  <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-caption font-semibold text-ink-2">
                    <Check aria-hidden size={12} strokeWidth={2.5} />
                    다른 탭 분석 완료
                  </span>
                )
              if (tabState === 'open')
                return (
                  <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-caption font-semibold text-ink-2">
                    <FileText aria-hidden size={12} strokeWidth={2} className="text-ink-3" />
                    {received(n) > 0 ? `다른 탭 열림 · 파일 ${received(n)}개` : '다른 탭에 열림'}
                  </span>
                )
              return received(n) > 0 ? (
                <StateText tone="plain">받음 · 파일 {received(n)}개</StateText>
              ) : (
                <StateText tone="dim">아직 받지 않음</StateText>
              )
            }}
            empty="1단계에서 체크한 공고가 없습니다. 1단계로 돌아가 살펴볼 공고를 체크하세요."
          />
        </div>
        <div className="relative min-h-0 overflow-y-auto">
          {picked ? (
            <NoticeDetail
              notice={picked}
              download={downloads[picked.noticeId]}
              busy={busyId === picked.noticeId}
              error={errors[picked.noticeId] || undefined}
              sample={picked.sample}
              onDownload={() => download(picked)}
            />
          ) : (
            <Callout kind="empty" title="고른 공고가 없습니다">
              왼쪽 목록에서 공고를 누르면 공고 정보와 첨부파일이 여기에 나옵니다.
            </Callout>
          )}
        </div>
      </WorkArea>
    </StepFrame>
  )
}
