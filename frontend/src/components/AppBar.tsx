import { Building2 } from 'lucide-react'
import { buttonClass } from './buttonClass'

const LINKS = ['진행 중 공고', '회사 자료', '지난 제안서']

/** 맨 위 얇은 앱 바. 화면에서 유일하게 어두운 띠라 작업 영역과 구분된다. 제품 이름은 미정이라 쓰지 않는다. */
export function AppBar() {
  return (
    <div className="flex h-10 items-center justify-between bg-band px-5 text-body text-band-ink">
      <nav aria-label="주 메뉴" className="flex items-center gap-1">
        <span className="mr-4 inline-flex items-center gap-2 font-semibold">
          <Building2 aria-hidden size={15} strokeWidth={2} />
          러닝메이트랩 사업운영팀
        </span>
        {LINKS.map((label) => (
          <a key={label} className={buttonClass('ghost-dark')} href="#">
            {label}
          </a>
        ))}
      </nav>
      <span className="text-band-ink-2">서하늘 매니저</span>
    </div>
  )
}
