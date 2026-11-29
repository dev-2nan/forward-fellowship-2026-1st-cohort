export type ButtonVariant = 'primary' | 'secondary' | 'ghost-dark'

/* primary: 화면마다 하나뿐인 다음 단계 동작. secondary: 원문 열기·값 승인 같은 보조 동작.
   ghost-dark: 앱 바 위 링크. <a>에도 같은 모양이 필요하므로 클래스만 따로 내보낸다. */
const VARIANT: Record<ButtonVariant, string> = {
  primary: 'h-10 gap-2 px-4 text-title font-semibold bg-ink text-sheet hover:bg-ink/85',
  secondary: 'h-9 gap-1.5 px-3 text-body font-semibold border border-control bg-sheet text-ink hover:bg-field',
  'ghost-dark': 'px-2.5 py-1 text-body text-band-ink-2 hover:bg-band-2 hover:text-band-ink',
}

export function buttonClass(variant: ButtonVariant = 'secondary', extra = '') {
  return `inline-flex shrink-0 items-center justify-center whitespace-nowrap rounded-sm transition-colors disabled:cursor-not-allowed disabled:opacity-45 ${VARIANT[variant]} ${extra}`
}
