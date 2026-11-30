import { Check, Download, ExternalLink, LoaderCircle } from 'lucide-react'
import type { ReactNode } from 'react'
import { dDay, dateTime, daysLeft, fileFormat, kb } from '../../app/format'
import { Button } from '../../components/ui/Button'
import { buttonClass } from '../../components/ui/buttonClass'
import { Callout } from '../../components/ui/Callout'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { FormatTag } from '../../components/ui/FormatTag'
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
    <section aria-label="고른 공고" className="flex min-h-0 flex-col self-start border border-rule bg-sheet">
      <header className="border-b border-rule px-5 py-3">
        <h2 className="text-headline font-bold text-ink">{notice.title}</h2>
        <p className="mt-0.5 text-caption text-ink-3">나라장터 목록에서 읽은 값입니다. 사업금액 · 계약방법 · 공동수급은 공고문을 읽은 뒤(3단계 이후) 채웁니다.</p>
      </header>
      <dl>
        <Row label="공고번호">
          <span className="font-mono font-semibold">{notice.noticeId}</span>
        </Row>
        <Row label="공고기관">{notice.org}</Row>
        <Row label="업무구분">{notice.kind}</Row>
        <Row label="공고일시">
          <span className="font-mono">{dateTime(notice.postedAt) || '—'}</span>
        </Row>
        <Row label="입찰 마감">
          <span className="font-mono">
            {dateTime(notice.closeAt)} · {dDay(left)}
          </span>
        </Row>
        {notice.matched.length > 0 && <Row label="찾은 키워드">{notice.matched.join(', ')}</Row>}
      </dl>
      <div className="flex flex-wrap items-center gap-2 border-b border-rule px-5 py-3">
        <a href={notice.url} target="_blank" rel="noreferrer" className={buttonClass('secondary')}>
          <ExternalLink aria-hidden size={15} />
          공고 원문 열기
        </a>
        <Button onClick={onDownload} disabled={busy} icon={busy ? <LoaderCircle aria-hidden size={15} className="animate-spin" /> : <Download aria-hidden size={15} />}>
          {busy ? '받는 중' : download ? '첨부파일 다시 받기' : '첨부파일 받기'}
        </Button>
      </div>

      <div className="px-5 py-3">
        <FieldLabel>{download ? `받은 파일 ${download.files.length}개` : `공고 첨부 ${notice.attachments.length}개`}</FieldLabel>
        {download ? (
          <ul className="mt-1.5">
            {download.files.map((f) => (
              <File key={f.name} name={f.name} right={<span className="font-mono text-caption text-ink-3">{kb(f.size)}</span>} done />
            ))}
          </ul>
        ) : (
          <ul className="mt-1.5">
            {notice.attachments.map((a) => (
              <File key={a.url} name={a.name || `${a.doc ?? '첨부파일'} (이름은 받을 때 확인)`} right={a.origin === 'e발주' ? <span className="text-caption text-ink-3">제안요청정보</span> : undefined} />
            ))}
          </ul>
        )}
        {!download && <p className="mt-2 text-caption text-ink-3">받으면 공고 화면의 제안요청정보(e발주) 첨부(제안요청서 등)도 함께 받습니다.</p>}
        {download && (
          <p className="mt-2 break-all text-caption text-ink-3">
            {sample ? '예시 · 실제로 받지 않았습니다. 2026-11-30에 받아 둔 파일 목록입니다.' : `저장 위치 ${download.folder}`}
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

function Row({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="grid grid-cols-[88px_minmax(0,1fr)] gap-x-3 border-b border-rule px-5 py-2">
      <dt className="pt-0.5">
        <FieldLabel>{label}</FieldLabel>
      </dt>
      <dd className="min-w-0 text-body text-ink">{children}</dd>
    </div>
  )
}

/** 파일 한 줄: 형식 태그(모르는 형식은 점선 "?") · 이름 · 오른쪽 덧붙임 */
function File({ name, right, done }: { name: string; right?: ReactNode; done?: boolean }) {
  const format = fileFormat(name)
  return (
    <li className="grid grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-x-2.5 border-b border-rule py-1.5 last:border-b-0">
      <span className="flex h-5">
        {format ? (
          <FormatTag format={format} standalone />
        ) : (
          <span className="grid h-5 place-items-center rounded-xs border border-dashed border-missing px-1.5 font-mono text-label text-missing">?</span>
        )}
      </span>
      <span className="flex min-w-0 items-center gap-1.5 text-body text-ink">
        {done && <Check aria-label="받음" size={14} strokeWidth={2.5} className="shrink-0 text-ok" />}
        <span className="truncate" title={name}>
          {name}
        </span>
      </span>
      {right}
    </li>
  )
}
