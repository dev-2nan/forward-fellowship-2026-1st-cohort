import { Check, Download, ExternalLink, LoaderCircle, TriangleAlert } from 'lucide-react'
import type { ReactNode } from 'react'
import { attachmentFormat, dDay, dateTime, daysLeft, fileExtension, fileFormat, kb } from '../../app/format'
import { Button } from '../../components/ui/Button'
import { buttonClass } from '../../components/ui/buttonClass'
import { Callout } from '../../components/ui/Callout'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { FieldRow } from '../../components/ui/FieldRow'
import { FormatTag } from '../../components/ui/FormatTag'
import { sampleCapturedAt } from '../../data/mock/search'
import type { DownloadResult, FoundNotice } from '../../data/types'

type Props = {
  notice: FoundNotice
  download?: DownloadResult
  busy: boolean
  error?: string
  /** 예시 결과라 실제로 받지 않는다 */
  sample?: boolean
  onDownload: () => void
}

/** 2단계 오른쪽 칸: 고른 공고의 정보, 원문 열기, 첨부파일과 받은 결과. 목록 API에 없는 값(사업금액 등)은 적지 않는다. */
export function NoticeDetail({ notice, download, busy, error, sample, onDownload }: Props) {
  const left = daysLeft(notice.closeAt)
  return (
    <section aria-label="고른 공고" className="flex flex-col border border-rule bg-sheet">
      <header className="border-b border-rule px-5 py-3">
        <h2 className="text-headline font-bold text-ink">{notice.title}</h2>
        <p className="mt-0.5 text-caption text-ink-3">
          나라장터 목록에서 가져온 기본 정보입니다. 세부 자격 요건과 사업 조건은 3단계에서 공고 파일을 올린 뒤 AI가 원문을 읽어 확인합니다.
        </p>
      </header>
      <dl>
        <FieldRow label="공고번호">
          <span className="font-mono font-semibold">{notice.noticeId}</span>
        </FieldRow>
        <FieldRow label="공고기관">{notice.org}</FieldRow>
        <FieldRow label="업무구분">{notice.kind}</FieldRow>
        <FieldRow label="공고일시">
          {notice.postedAt ? <span className="font-mono">{dateTime(notice.postedAt)}</span> : <span className="text-ink-3">공고일 없음</span>}
        </FieldRow>
        <FieldRow label="입찰 마감">
          {notice.closeAt ? (
            <span className="font-mono">
              {dateTime(notice.closeAt)} · {dDay(left)}
            </span>
          ) : (
            <span className="text-ink-3">마감일 없음</span>
          )}
        </FieldRow>
        {notice.matched.length > 0 && <FieldRow label="찾은 키워드">{notice.matched.join(', ')}</FieldRow>}
      </dl>
      <div className="flex flex-wrap items-center gap-2 border-b border-rule px-5 py-3">
        {notice.url ? (
          <a href={notice.url} target="_blank" rel="noreferrer" className={buttonClass('secondary')}>
            <ExternalLink aria-hidden size={15} />
            공고 원문 열기
          </a>
        ) : (
          <Button disabled icon={<ExternalLink aria-hidden size={15} />}>
            원문 주소 없음
          </Button>
        )}
        <Button onClick={onDownload} disabled={busy} icon={busy ? <LoaderCircle aria-hidden size={15} className="animate-spin" /> : <Download aria-hidden size={15} />}>
          {busy ? '받는 중' : download ? '첨부파일 다시 받기' : '첨부파일 받기'}
        </Button>
      </div>

      <div className="px-5 py-3">
        <FieldLabel>{download ? `받은 파일 ${download.files.length}개` : `공고 첨부 ${notice.attachments.length}개`}</FieldLabel>
        {download ? (
          <ul className="mt-1.5">
            {download.files.map((f) => {
              const readable = Boolean(fileFormat(f.name))
              const ext = fileExtension(f.name)
              const badZip = !readable && ext === 'ZIP'
              return (
                <File
                  key={f.name}
                  name={f.name}
                  received
                  right={
                    <span className="flex items-center gap-2">
                      {!readable && (
                        <span className="text-caption font-semibold text-fail">{badZip ? '압축 해제 실패 · 분석 불가' : '미지원 형식'}</span>
                      )}
                      <span className="font-mono text-caption text-ink-3">{kb(f.size)}</span>
                    </span>
                  }
                />
              )
            })}
          </ul>
        ) : (
          <ul className="mt-1.5">
            {notice.attachments.map((a) => (
              <File
                key={a.url}
                name={a.name || `${a.doc ?? '첨부파일'} (받을 때 파일명 확인)`}
                pending={!a.name}
                right={a.origin === 'e발주' ? <span className="text-caption text-ink-3">제안요청정보</span> : undefined}
              />
            ))}
          </ul>
        )}
        {!download && <p className="mt-2 text-caption text-ink-3">첨부파일을 받으면 나라장터 제안요청정보에 등록된 제안요청서 등도 함께 내려받습니다.</p>}
        {download && (
          <p className="mt-2 break-all text-caption text-ink-3">
            {sample ? `예시 · 실제로 받지 않았습니다. ${sampleCapturedAt}에 받아 둔 파일 목록입니다.` : `저장 위치 ${download.folder}`}
          </p>
        )}
      </div>
      {(error || download?.warning || (download && download.failed.length > 0)) && (
        <div className="flex flex-col gap-2 px-5 pb-4">
          {error && <Callout kind="error" title="첨부파일을 받지 못했습니다">{error}</Callout>}
          {download && download.failed.length > 0 && (
            <Callout kind="error" title={`${download.failed.length}개 파일을 받지 못했습니다`}>
              {download.failed.map((f) => `${f.name}: ${f.error}`).join(' · ')}
            </Callout>
          )}
          {download?.warning && <Callout kind="note" title="확인할 것">{download.warning}</Callout>}
        </div>
      )}
    </section>
  )
}

/** 파일 한 줄: 받기 전 첨부는 ZIP 포함 표시(이름 미정은 '확인 전'), 받은 후 파일은 분석 가능 형식만 정상 표시 */
function File({ name, right, received, pending }: { name: string; right?: ReactNode; received?: boolean; pending?: boolean }) {
  const format = pending ? undefined : received ? fileFormat(name) : attachmentFormat(name)
  const unsupportedLabel = pending || format ? undefined : fileExtension(name)
  return (
    <li className="grid grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-x-2.5 border-b border-rule py-1.5 last:border-b-0">
      <span className="flex h-5">
        <FormatTag format={format} unsupportedLabel={unsupportedLabel} pendingLabel={pending ? '확인 전' : undefined} standalone />
      </span>
      <span className="flex min-w-0 items-center gap-1.5 text-body text-ink">
        {received &&
          (format ? (
            <Check aria-label="받음" size={14} strokeWidth={2.5} className="shrink-0 text-ink-2" />
          ) : (
            <TriangleAlert aria-label="분석 불가" size={14} strokeWidth={2.25} className="shrink-0 text-fail" />
          ))}
        <span className="truncate" title={name}>
          {name}
        </span>
      </span>
      {right}
    </li>
  )
}
