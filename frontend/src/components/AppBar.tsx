import { Building2 } from 'lucide-react'

/** 맨 위 얇은 앱 바. 화면에서 유일하게 어두운 띠라 작업 영역과 구분된다. 제품 이름은 미정이라 쓰지 않는다. */
export function AppBar() {
  return (
    <div className="flex h-10 items-center justify-between bg-band px-5 text-sm text-band-ink">
      <nav aria-label="주 메뉴" className="flex items-center gap-1">
        <span className="mr-4 inline-flex items-center gap-2 font-semibold">
          <Building2 aria-hidden size={15} strokeWidth={2} />
          러닝메이트랩 사업운영팀
        </span>
        <a className="rounded-sm px-2.5 py-1 text-band-ink-2 hover:bg-band-2 hover:text-band-ink" href="#">
          진행 중 공고
        </a>
        <a className="rounded-sm px-2.5 py-1 text-band-ink-2 hover:bg-band-2 hover:text-band-ink" href="#">
          회사 자료
        </a>
        <a className="rounded-sm px-2.5 py-1 text-band-ink-2 hover:bg-band-2 hover:text-band-ink" href="#">
          지난 제안서
        </a>
      </nav>
      <span className="text-band-ink-2">서하늘 매니저</span>
    </div>
  )
}
