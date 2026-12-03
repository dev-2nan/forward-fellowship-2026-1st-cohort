import { useId } from 'react'

export type Choice<V extends string> = { value: V; label: string }

type Props<V extends string> = {
  /** 무엇을 고르는지. 칸 라벨(11px)로 보이고, legendHidden 이면 스크린리더에만 읽힌다 */
  legend: string
  legendHidden?: boolean
  options: Choice<V>[]
  /** 고른 값. 비우면 아무것도 고르지 않은 상태로 시작한다(미리 골라 두지 않는다) */
  value?: V
  onChange: (value: V) => void
  /** 고르지 않고 저장하려 할 때 같은 오류 */
  error?: string
  /** 오류가 없을 때도 오류 한 줄 자리를 미리 잡아 블록 높이가 흔들리지 않게 한다 */
  reserveError?: boolean
  disabled?: boolean
  className?: string
}

/** 선택 원 묶음(가로). 브라우저 라디오라 방향키 · Space 로 고른다. 선택 원은 ink 색(accent-ink), 고른 글자는 ink 600.
 *  판정 상태색을 쓰지 않는다: 고르는 행위는 상태가 아니다. 쓰는 곳: 4단계 최종 판정, 정성 평가 상 · 중 · 하. */
export function ChoiceGroup<V extends string>({ legend, legendHidden = false, options, value, onChange, error, reserveError = false, disabled = false, className = '' }: Props<V>) {
  const name = useId()
  const errorId = `${name}-error`
  return (
    <fieldset className={`min-w-0 ${className}`} aria-describedby={error ? errorId : undefined} aria-invalid={error ? true : undefined}>
      <legend className={legendHidden ? 'sr-only' : 'mb-1 text-label font-medium text-ink-2'}>{legend}</legend>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
        {options.map((o) => (
          <label
            key={o.value}
            className={`inline-flex items-center gap-1.5 text-body whitespace-nowrap ${value === o.value ? 'font-semibold text-ink' : 'text-ink-2'} ${disabled ? 'cursor-not-allowed opacity-45' : 'cursor-pointer'}`}
          >
            <input
              type="radio"
              name={name}
              value={o.value}
              checked={value === o.value}
              disabled={disabled}
              onChange={() => onChange(o.value)}
              className="size-3.5 shrink-0 accent-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-track"
            />
            {o.label}
          </label>
        ))}
      </div>
      {(error || reserveError) && (
        <p id={error ? errorId : undefined} aria-hidden={!error || undefined} className="mt-1 text-caption font-semibold text-fail">
          {error || '\u00A0'}
        </p>
      )}
    </fieldset>
  )
}
