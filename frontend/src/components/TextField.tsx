import { useId, type InputHTMLAttributes } from 'react'

type Props = Omit<InputHTMLAttributes<HTMLInputElement>, 'size'> & {
  label: string
  /** 입력칸 아래 보조 설명. 오류가 있으면 오류 문구가 대신 나온다 */
  hint?: string
  error?: string
  /** 번호·금액·날짜처럼 고정폭으로 찍을 값 */
  mono?: boolean
}

/** 라벨 붙은 입력칸. 운송장 칸처럼 11px 라벨이 값 위에 붙는다. 경계는 control(3:1 이상). */
export function TextField({ label, hint, error, mono, className = '', id, ...rest }: Props) {
  const autoId = useId()
  const inputId = id ?? autoId
  const noteId = `${inputId}-note`
  const note = error ?? hint
  return (
    <div className={`flex min-w-0 flex-col gap-1 ${className}`}>
      <label htmlFor={inputId} className="text-label font-medium text-ink-2">
        {label}
      </label>
      <input
        id={inputId}
        aria-invalid={error ? true : undefined}
        aria-describedby={note ? noteId : undefined}
        className={`h-9 w-full min-w-0 rounded-xs border bg-sheet px-2.5 text-body text-ink placeholder:text-ink-3 disabled:bg-field disabled:text-ink-3 ${
          error ? 'border-fail' : 'border-control'
        } ${mono ? 'font-mono font-semibold' : ''}`}
        {...rest}
      />
      {note && (
        <p id={noteId} className={`text-caption ${error ? 'font-semibold text-fail' : 'text-ink-3'}`}>
          {note}
        </p>
      )}
    </div>
  )
}
