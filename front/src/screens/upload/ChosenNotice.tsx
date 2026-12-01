import { dDay, dateTime, daysLeft } from '../../app/format'
import { Callout } from '../../components/ui/Callout'
import { FieldRow } from '../../components/ui/FieldRow'
import type { FoundNotice } from '../../data/types'

type Props = { notice?: FoundNotice }

/** 3단계 오른쪽 칸: 분석할 공고. 2단계에서 고른 공고면 나라장터 목록에서 읽은 값을 보여 준다.
 *  분석 백엔드는 올린 파일을 분석을 시작한 뒤에야 읽으므로, 공고문에서 읽은 값과 요건은 4단계에서 보인다. */
export function ChosenNotice({ notice }: Props) {
  if (!notice)
    return (
      <Callout kind="empty" title="직접 올린 공고입니다" className="self-start">
        2단계에서 고른 공고가 없습니다. 공고 정보와 요건은 분석이 끝나면 4단계에서 공고 파일에서 읽은 값으로 보입니다.
      </Callout>
    )
  return (
    <section aria-label="분석할 공고" className="flex min-h-0 flex-col self-start border border-rule bg-sheet">
      <header className="border-b border-rule px-5 py-3">
        <h2 className="text-headline font-bold text-ink">{notice.title}</h2>
        <p className="mt-0.5 text-caption text-ink-3">
          2단계에서 나라장터 목록으로 확인한 값입니다. 공고 파일에서 읽은 값과 요건은 분석이 끝나면 4단계에서 보입니다.
        </p>
      </header>
      <dl>
        <FieldRow label="공고번호">
          <span className="font-mono font-semibold">{notice.noticeId}</span>
        </FieldRow>
        <FieldRow label="공고기관">{notice.org}</FieldRow>
        <FieldRow label="공고일시">
          {notice.postedAt ? <span className="font-mono">{dateTime(notice.postedAt)}</span> : <span className="text-ink-3">공고일 없음</span>}
        </FieldRow>
        <FieldRow label="입찰 마감">
          {notice.closeAt ? (
            <span className="font-mono">
              {dateTime(notice.closeAt)} · {dDay(daysLeft(notice.closeAt))}
            </span>
          ) : (
            <span className="text-ink-3">마감일 없음</span>
          )}
        </FieldRow>
      </dl>
    </section>
  )
}
