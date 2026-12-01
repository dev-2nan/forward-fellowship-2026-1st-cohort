import type { ReactNode } from 'react'
import { useCurrent } from '../app/current'
import { notice as sampleNotice } from '../data/mock/notice'
import { FieldLabel } from './ui/FieldLabel'

/** 운송장 칸 하나: 11px 라벨 위에 15px 값. 칸 사이는 ink/20 세로 괘선 */
function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="min-w-0 border-r border-ink/20 px-5 py-2.5 last:border-r-0">
      <FieldLabel>{label}</FieldLabel>
      <div className="mt-0.5 truncate text-title font-semibold text-ink">{children}</div>
    </div>
  )
}

/** 목록 API에 없어 아직 모르는 값. 공고문을 읽기 전까지 비어 있다고 드러낸다 */
function Unknown() {
  return <span className="text-body font-medium text-ink-3">공고문 확인 전</span>
}

/** 공고를 운송장처럼 라벨 붙은 칸으로 나눠 보여 주는 머리. 공고번호는 등기번호처럼 고정폭 숫자로 세운다.
 *  지금 다루는 공고는 App 이 정한다(useCurrent). 정하지 않았으면 예시 공고, 고른 공고가 없으면 빈 머리(안내는 emptyNote). */
export function WaybillHeader() {
  const { notice: current, emptyNote } = useCurrent()
  if (current === null)
    return (
      <section aria-label="공고 정보" className="border-b border-ink/20 px-5 py-2.5">
        <FieldLabel>공고</FieldLabel>
        <p className="mt-0.5 text-title font-semibold text-ink-3">{emptyNote ?? '아직 고른 공고가 없습니다 · 1단계에서 찾고 2단계에서 한 건을 고릅니다'}</p>
      </section>
    )
  const notice = current ?? sampleNotice
  return (
    <section aria-label="공고 정보" className="grid grid-cols-[auto_minmax(0,1fr)_auto_auto_auto] border-b border-ink/20">
      <Field label="공고번호">
        {/* 분석 기록에서 연 공고처럼 공고번호를 모르면 비어 있다고 드러낸다 */}
        {notice.numberCode ? (
          <>
            {notice.numberPrefix && <span className="text-ink-2">{notice.numberPrefix}</span>}
            <span className="font-mono text-code">{notice.numberCode}</span>
            {notice.numberSuffix && <span className="text-ink-2">{notice.numberSuffix}</span>}
          </>
        ) : (
          <Unknown />
        )}
      </Field>
      <Field label="공고명">
        <h1 className="truncate text-headline font-bold" title={notice.title}>
          {notice.title}
        </h1>
      </Field>
      <Field label={notice.amountNote ? `사업금액 (${notice.amountNote})` : '사업금액'}>
        {notice.amount ? (
          <>
            <span className="font-mono">{notice.amount}</span>
            <span className="ml-0.5 text-body font-medium text-ink-2">원</span>
          </>
        ) : (
          <Unknown />
        )}
      </Field>
      <Field label="입찰 마감">{notice.deadline ? <span className="font-mono">{notice.deadline}</span> : <Unknown />}</Field>
      <Field label="공동수급">{notice.consortium ?? <Unknown />}</Field>
    </section>
  )
}
