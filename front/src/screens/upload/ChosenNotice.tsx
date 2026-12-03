import type { ReactNode } from 'react'
import { dDay, dateTime, daysLeft } from '../../app/format'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { TextField } from '../../components/ui/TextField'
import type { FoundNotice } from '../../data/types'

type Props = {
  notice?: FoundNotice
  /** 2단계 공고가 없을 때(직접 업로드 · 파일 교체) 사용할 공고명 입력값 */
  customTitle?: string
  /** 파일 이름에서 자동으로 잡은 기본 공고명 */
  defaultTitle?: string
  onCustomTitle?: (value: string) => void
  disabled?: boolean
}

/** 3단계 "파일로 공고 1건" 칸 아래의 분석할 공고. 칸 안의 한 부분이라 자체 테두리 · 머리 없이 위쪽 구분선과 작은 라벨로 나눈다.
 *  2단계에서 고른 공고면 나라장터 목록에서 읽은 값을 고정으로 보여 주고,
 *  직접 올린 파일(또는 2단계 파일을 모두 빼고 새 파일을 올린 경우)은 분석 기록에 쓰일 공고명을 확인 · 수정할 수 있다. */
export function ChosenNotice({ notice, customTitle = '', defaultTitle = '', onCustomTitle, disabled = false }: Props) {
  if (!notice)
    return (
      <section aria-label="분석할 공고" className="shrink-0 border-t border-rule pt-3">
        <FieldLabel>분석할 공고 · 직접 올림</FieldLabel>
        <div className="mt-2">
          <TextField
            label="분석 공고명"
            value={customTitle}
            placeholder={defaultTitle || '파일을 올리면 첫 파일 이름으로 채워집니다'}
            hint={defaultTitle && !customTitle.trim() ? `비워 두면 "${defaultTitle}" 이름으로 분석합니다.` : '4·5단계 상단과 분석 기록 목록에 이 이름으로 표시됩니다.'}
            disabled={disabled}
            onChange={(e) => onCustomTitle?.(e.target.value)}
          />
        </div>
      </section>
    )
  return (
    <section aria-label="분석할 공고" className="shrink-0 border-t border-rule pt-3">
      <FieldLabel>분석할 공고 · 나라장터</FieldLabel>
      <p className="mt-1 text-title font-semibold text-ink">{notice.title}</p>
      <dl className="mt-2 grid grid-cols-[72px_minmax(0,1fr)] gap-x-3 gap-y-1 text-body-sm">
        <Row label="공고번호">
          <span className="font-mono font-semibold">{notice.noticeId}</span>
        </Row>
        <Row label="공고기관">{notice.org}</Row>
        <Row label="공고일시">
          {notice.postedAt ? <span className="font-mono">{dateTime(notice.postedAt)}</span> : <span className="text-ink-3">공고일 없음</span>}
        </Row>
        <Row label="입찰 마감">
          {notice.closeAt ? (
            <span className="font-mono">
              {dateTime(notice.closeAt)} · {dDay(daysLeft(notice.closeAt))}
            </span>
          ) : (
            <span className="text-ink-3">마감일 없음</span>
          )}
        </Row>
      </dl>
      <p className="mt-2 text-caption text-ink-3">2단계에서 나라장터 목록으로 확인한 값입니다. 받은 파일을 모두 빼고 다른 파일을 올리면 이 공고 연결은 풀리고 공고명 입력칸으로 바뀝니다.</p>
    </section>
  )
}

function Row({ label, children }: { label: string; children: ReactNode }) {
  return (
    <>
      <dt className="text-ink-3">{label}</dt>
      <dd className="min-w-0 text-ink">{children}</dd>
    </>
  )
}
