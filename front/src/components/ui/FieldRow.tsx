import type { ReactNode } from 'react'
import { FieldLabel } from './FieldLabel'

type Props = { label: string; children: ReactNode }

/** 라벨 · 값 한 줄(정의 목록의 한 항목). 왼쪽 88px 칸에 11px 라벨, 오른쪽에 값과 덧붙임(출처 칩 등)을 위에서 아래로.
 *  `<dl>` 안에 쌓아 쓴다. 3단계 "읽어 낸 공고 정보"와 2단계 "고른 공고" 칸이 함께 쓴다. */
export function FieldRow({ label, children }: Props) {
  return (
    <div className="grid grid-cols-[88px_minmax(0,1fr)] gap-x-3 border-b border-rule px-5 py-2.5">
      <dt className="pt-0.5">
        <FieldLabel>{label}</FieldLabel>
      </dt>
      <dd className="flex min-w-0 flex-col items-start gap-1 text-body text-ink">{children}</dd>
    </div>
  )
}
