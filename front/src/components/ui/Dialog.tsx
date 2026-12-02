import { X } from 'lucide-react'
import { type ReactNode, useEffect, useId, useRef } from 'react'
import { FieldLabel } from './FieldLabel'

type Props = {
  open: boolean
  onClose: () => void
  title: string
  description?: string
  /** head 면 오른쪽의 라벨 붙은 값 칸(PageFrame figure와 같은 문법) */
  figure?: { label: string; value: ReactNode }
  /** head 면 바로 아래 붙는 고정 영역(탭 줄 등) */
  subHeader?: ReactNode
  /** 본문(WorkArea 또는 일반 내용). 스크롤이 필요하면 자식이 overflow-y-auto를 갖거나 contentScroll을 켠다 */
  children: ReactNode
  /** 하단 고정 바(StepBar 등) */
  footer?: ReactNode
  /** wide: 설정 같은 대형 서식 창(최대 1160px), compact: 짧은 확인 · 입력 창(최대 640px) */
  size?: 'compact' | 'wide'
}

/** 평면 서식 팝업. 그림자와 흐림(blur) 효과를 쓰지 않고, 단색 반투명 가림막(ink/45)과 1px ink 테두리로 구분한다.
 *  우상단 닫기(×), Esc 키, 바깥 가림막 클릭으로 닫히며 닫힐 때 직전 포커스로 돌아간다. */
export function Dialog({ open, onClose, title, description, figure, subHeader, children, footer, size = 'wide' }: Props) {
  const titleId = useId()
  const closeRef = useRef<HTMLButtonElement>(null)
  const onCloseRef = useRef(onClose)

  useEffect(() => {
    onCloseRef.current = onClose
  }, [onClose])

  useEffect(() => {
    if (!open) return
    const prev = document.activeElement instanceof HTMLElement ? document.activeElement : null
    const prevOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    closeRef.current?.focus()
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onCloseRef.current()
    }
    window.addEventListener('keydown', onKey)
    return () => {
      window.removeEventListener('keydown', onKey)
      document.body.style.overflow = prevOverflow
      prev?.focus()
    }
  }, [open])

  if (!open) return null

  const frameSize =
    size === 'compact'
      ? 'w-[min(640px,calc(100vw-48px))] max-h-[calc(100vh-48px)]'
      : 'w-[min(1160px,calc(100vw-48px))] h-[min(820px,calc(100vh-48px))]'

  return (
    <div
      role="presentation"
      onClick={(e) => e.target === e.currentTarget && onClose()}
      className="fixed inset-0 z-50 flex items-center justify-center bg-ink/45 p-6 print:hidden"
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className={`flex flex-col overflow-hidden rounded-xs border border-ink bg-ground ${frameSize}`}
      >
        <header className="flex shrink-0 items-start justify-between gap-4 border-b border-ink/20 bg-head px-5 py-3">
          <div className="min-w-0">
            <h2 id={titleId} className="text-headline font-bold text-ink">
              {title}
            </h2>
            {description && <p className="mt-0.5 text-body-sm text-ink-2">{description}</p>}
          </div>
          <div className="flex shrink-0 items-center gap-4">
            {figure && (
              <div className="border-l border-ink/20 pl-4 text-right">
                <FieldLabel>{figure.label}</FieldLabel>
                <p className="text-title font-semibold text-ink">{figure.value}</p>
              </div>
            )}
            <button
              ref={closeRef}
              type="button"
              onClick={onClose}
              aria-label="닫기"
              title="닫기 (Esc)"
              className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-sm border border-control bg-sheet text-ink transition-colors hover:bg-field"
            >
              <X aria-hidden size={16} strokeWidth={2.25} />
            </button>
          </div>
        </header>
        {subHeader}
        <div className="flex min-h-0 flex-1 flex-col">{children}</div>
        {footer}
      </div>
    </div>
  )
}
