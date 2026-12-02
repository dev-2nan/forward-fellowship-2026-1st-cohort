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
  /** 번호·금액·날짜처럼 고정폭으로 찍을 값 */
  mono?: boolean
  /** 입력칸 오른쪽에 붙는 보조 버튼("폴더 고르기" 등). 라벨 · 안내 줄은 입력칸과 버튼을 함께 덮는다 */
  trailing?: ReactNode
  /** 오류가 없을 때 안내 대신 보이는 확인 문구("폴더 있음"). 안내보다 한 단계 진한 ink-2 */
  confirm?: ReactNode
}

/** 라벨 붙은 입력칸. 운송장 칸처럼 11px 라벨이 값 위에 붙는다. 경계는 control(3:1 이상). */
export function TextField({ label, hint, error, mono, trailing, confirm, rows, className = '', id, ...rest }: Props) {
  const autoId = useId()
  const inputId = id ?? autoId
  const noteId = `${inputId}-note`
  const note = error ?? confirm ?? hint
  const box = 'w-full min-w-0 rounded-xs border bg-sheet px-2.5 text-body text-ink placeholder:text-ink-3 disabled:bg-field disabled:text-ink-3'
  return (
    <div className={`flex min-w-0 flex-col gap-1 ${className}`}>
      <FieldLabel htmlFor={inputId}>{label}</FieldLabel>
      <div className={`flex min-w-0 gap-2 ${rows ? 'items-start' : 'items-center'}`}>
        {rows ? (
          <textarea
            id={inputId}
            rows={rows}
            aria-invalid={error ? true : undefined}
            aria-describedby={note ? noteId : undefined}
            className={`${box} resize-y py-2 leading-relaxed ${error ? 'border-fail' : 'border-control'}`}
            {...(rest as TextareaHTMLAttributes<HTMLTextAreaElement>)}
          />
        ) : (
          <input
            id={inputId}
            aria-invalid={error ? true : undefined}
            aria-describedby={note ? noteId : undefined}
            className={`${box} h-9 ${error ? 'border-fail' : 'border-control'} ${mono ? 'font-mono font-semibold placeholder:font-sans placeholder:font-normal' : ''}`}
            {...rest}
          />
        )}
        {trailing}
      </div>
      {note && (
        <p id={noteId} className={`text-caption ${error ? 'font-semibold text-fail' : confirm ? 'text-ink-2' : 'text-ink-3'}`}>
          {note}
        </p>
      )}
    </div>
  )
}
