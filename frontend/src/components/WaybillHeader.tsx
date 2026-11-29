import type { ReactNode } from 'react'
import { notice } from '../data/mock/notice'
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

/** 공고를 운송장처럼 라벨 붙은 칸으로 나눠 보여 주는 머리. 공고번호는 등기번호처럼 고정폭 숫자로 세운다. */
export function WaybillHeader() {
  return (
    <section aria-label="공고 정보" className="grid grid-cols-[auto_minmax(0,1fr)_auto_auto_auto] border-b border-ink/20">
      <Field label="공고번호">
        <span className="text-ink-2">{notice.numberPrefix}</span>
        <span className="font-mono text-code">{notice.numberCode}</span>
        <span className="text-ink-2">{notice.numberSuffix}</span>
      </Field>
      <Field label="공고명">
        <h1 className="truncate text-headline font-bold" title={notice.title}>
          {notice.title}
        </h1>
      </Field>
      <Field label={`사업금액 (${notice.amountNote})`}>
        <span className="font-mono">{notice.amount}</span>
        <span className="ml-0.5 text-body font-medium text-ink-2">원</span>
      </Field>
      <Field label="입찰 마감">
        <span className="font-mono">{notice.deadline}</span>
      </Field>
      <Field label="공동수급">{notice.consortium}</Field>
    </section>
  )
}
