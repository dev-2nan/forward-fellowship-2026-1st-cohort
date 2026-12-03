import type { ReactNode } from 'react'

type Props = {
  /** 라디오 묶음 이름(두 칸이 같은 값) */
  name: string
  title: string
  description: ReactNode
  /** 하단 바의 주요 버튼이 이 칸을 시작하는지 */
  active: boolean
  onSelect: () => void
  /** 머리 오른쪽 짧은 상태("선택 1건", "파일 2개") */
  status?: ReactNode
  disabled?: boolean
  children: ReactNode
}

/** 3단계의 "무엇으로 분석할지" 칸 하나. 위쪽 공고 탭과 겹치지 않게 탭 대신 칸 머리의 라디오로 고른다.
 *  골라진 칸만 ink 테두리 + 왼쪽 track 3px 선, 머리 오른쪽 상태는 track-ink. 안 골라진 칸은 흐리게 하지 않는다(언제든 손댈 수 있음). */
export function SourcePanel({ name, title, description, active, onSelect, status, disabled = false, children }: Props) {
  return (
    <section
      aria-label={title}
      className={`flex min-h-0 flex-col border border-l-[3px] bg-sheet ${active ? 'border-ink border-l-track' : 'border-rule'}`}
    >
      <header className="flex items-start gap-3 border-b border-rule px-5 py-3">
        <input
          type="radio"
          name={name}
          checked={active}
          disabled={disabled}
          onChange={onSelect}
          aria-label={`${title}(으)로 분석`}
          className="mt-1.5 size-4 shrink-0 accent-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-track"
        />
        <div className="min-w-0 flex-1">
          <h2 className="text-headline font-bold text-ink">
            <button type="button" disabled={disabled} onClick={onSelect} className="text-left disabled:cursor-not-allowed">
              {title}
            </button>
          </h2>
          <div className="mt-0.5 text-caption text-ink-3">{description}</div>
        </div>
        {status && <span className={`shrink-0 pt-1 text-caption ${active ? 'font-semibold text-track-ink' : 'text-ink-3'}`}>{status}</span>}
      </header>
      <div className="flex min-h-0 flex-1 flex-col gap-3 px-5 py-4">{children}</div>
    </section>
  )
}
