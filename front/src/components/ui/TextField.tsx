import { useId, type ChangeEvent, type InputHTMLAttributes, type ReactNode, type TextareaHTMLAttributes } from 'react'
import { FieldLabel } from './FieldLabel'

type Props = Omit<InputHTMLAttributes<HTMLInputElement>, 'size' | 'onChange'> & {
  onChange?: (e: ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => void
  /** 주면 여러 줄 입력칸(textarea)이 된다(판단 기준 메모 같은 글). 높이는 이 줄 수, 세로로만 늘릴 수 있다 */
  rows?: number
  label: string
  /** 입력칸 아래 보조 설명. 오류가 있으면 오류 문구가 대신 나온다 */
  hint?: string
  error?: string
  /** 오류·안내가 없을 때도 아래 한 줄 자리를 미리 잡아 블록 높이가 변하지 않게 한다 */
  reserveError?: boolean
  /** 번호·금액·날짜처럼 고정폭으로 찍을 값 */
  mono?: boolean
  /** 입력칸 앞쪽에 붙는 고정폭 기준 경로(예: "자료 폴더 /"). 한 줄 입력칸에서만 쓴다 */
  prefix?: string
  /** 입력칸 오른쪽에 붙는 보조 버튼("폴더 고르기" 등). 라벨 · 안내 줄은 입력칸과 버튼을 함께 덮는다 */
  trailing?: ReactNode
  /** 오류가 없을 때 라벨 오른쪽에 함께 보이는 확인 문구("폴더 있음"). 안내(hint)를 가리지 않고 나란히 둔다 */
  confirm?: ReactNode
}

/** 라벨 붙은 입력칸. 운송장 칸처럼 11px 라벨이 값 위에 붙는다. 경계는 control(3:1 이상). */
export function TextField({ label, hint, error, reserveError = false, mono, prefix, trailing, confirm, rows, className = '', id, ...rest }: Props) {
  const autoId = useId()
  const inputId = id ?? autoId
  const noteId = `${inputId}-note`
  const confirmId = `${inputId}-confirm`
  const note = error ?? hint
  const hasConfirm = !error && !!confirm
  const describedBy = [hasConfirm ? confirmId : undefined, note ? noteId : undefined].filter(Boolean).join(' ') || undefined
  const box = 'w-full min-w-0 rounded-xs border bg-sheet px-2.5 text-body text-ink placeholder:text-ink-3 disabled:bg-field disabled:text-ink-3'
  const monoClass = mono ? 'font-mono font-semibold placeholder:font-sans placeholder:font-normal' : ''
  return (
    <div className={`flex min-w-0 flex-col gap-1 ${className}`}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <FieldLabel htmlFor={inputId}>{label}</FieldLabel>
        {hasConfirm && (
          <span id={confirmId} className="text-caption text-ink-2">
            {confirm}
          </span>
        )}
      </div>
      <div className={`flex min-w-0 gap-2 ${rows ? 'items-start' : 'items-center'}`}>
        {rows ? (
          <textarea
            id={inputId}
            rows={rows}
            aria-invalid={error ? true : undefined}
            aria-describedby={describedBy}
            className={`${box} resize-y py-2 leading-relaxed ${error ? 'border-fail' : 'border-control'}`}
            {...(rest as TextareaHTMLAttributes<HTMLTextAreaElement>)}
          />
        ) : prefix ? (
          <div
            className={`flex h-9 w-full min-w-0 items-stretch overflow-hidden rounded-xs border bg-sheet has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-track ${error ? 'border-fail' : 'border-control'}`}
          >
            <span aria-hidden className="inline-flex shrink-0 items-center border-r border-rule bg-field px-2.5 font-mono text-caption text-ink-3">
              {prefix}
            </span>
            <input
              id={inputId}
              aria-invalid={error ? true : undefined}
              aria-describedby={describedBy}
              className={`h-full w-full min-w-0 bg-transparent px-2.5 text-body text-ink placeholder:text-ink-3 focus-visible:outline-none disabled:bg-field disabled:text-ink-3 ${monoClass}`}
              {...rest}
            />
          </div>
        ) : (
          <input
            id={inputId}
            aria-invalid={error ? true : undefined}
            aria-describedby={describedBy}
            className={`${box} h-9 ${error ? 'border-fail' : 'border-control'} ${monoClass}`}
            {...rest}
          />
        )}
        {trailing}
      </div>
      {(note || reserveError) && (
        <p id={note ? noteId : undefined} aria-hidden={!note || undefined} className={`text-caption ${error ? 'font-semibold text-fail' : 'text-ink-3'}`}>
          {note || '\u00A0'}
        </p>
      )}
    </div>
  )
}
