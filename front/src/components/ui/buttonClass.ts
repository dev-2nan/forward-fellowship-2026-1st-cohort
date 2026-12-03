export type ButtonVariant = 'primary' | 'secondary' | 'ghost-dark'
export type ButtonSize = 'md' | 'sm'

/* primary: 화면마다 하나뿐인 다음 단계 동작. secondary: 원문 열기·값 승인 같은 보조 동작.
   ghost-dark: 앱 바 위 링크. <a>에도 같은 모양이 필요하므로 클래스만 따로 내보낸다. */
const VARIANT: Record<ButtonVariant, string> = {
  primary: 'bg-ink text-sheet hover:bg-ink/85',
  secondary: 'border border-control bg-sheet text-ink hover:bg-field',
  'ghost-dark': 'text-band-ink-2 hover:bg-band-2 hover:text-band-ink aria-[current=page]:bg-band-2 aria-[current=page]:text-band-ink',
}

const SIZE: Record<ButtonVariant, Record<ButtonSize, string>> = {
  primary: {
    md: 'h-9 gap-2 px-4 text-body font-semibold',
    sm: 'h-8 gap-1.5 px-3 text-body-sm font-semibold',
  },
  secondary: {
    md: 'h-9 gap-1.5 px-3 text-body font-semibold',
    sm: 'h-7 gap-1 px-2.5 text-caption font-semibold',
  },
  'ghost-dark': {
    md: 'px-2.5 py-1 text-body',
    sm: 'px-2 py-0.5 text-caption',
  },
}

export function buttonClass(variant: ButtonVariant = 'secondary', extra = '', size: ButtonSize = 'md') {
  return `inline-flex shrink-0 items-center justify-center whitespace-nowrap rounded-sm transition-colors disabled:cursor-not-allowed disabled:opacity-45 ${SIZE[variant][size]} ${VARIANT[variant]} ${extra}`
}
