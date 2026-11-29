import { Building2 } from 'lucide-react'
import { currentUser } from '../data/mock/user'
import { buttonClass } from './ui/buttonClass'

const LINKS = ['진행 중 공고', '회사 자료', '지난 제안서']

/** 맨 위 얇은 앱 바. 화면에서 유일하게 어두운 띠라 작업 영역과 구분된다. 제품 이름은 미정이라 쓰지 않는다. */
export function AppBar() {
  return (
    <div className="flex h-10 items-center justify-between bg-band px-5 text-body text-band-ink">
      <nav aria-label="주 메뉴" className="flex items-center gap-1">
        <span className="mr-4 inline-flex items-center gap-2 font-semibold">
          <Building2 aria-hidden size={15} strokeWidth={2} />
          {currentUser.org} {currentUser.team}
        </span>
        {/* 아직 이동할 화면이 없다. href="#"는 해시 경로를 비워 3단계로 튕기므로 쓰지 않는다 */}
        {LINKS.map((label) => (
          <button key={label} type="button" title="아직 없는 화면" className={buttonClass('ghost-dark')}>
            {label}
          </button>
        ))}
      </nav>
      <span className="text-band-ink-2">
        {currentUser.name} {currentUser.title}
      </span>
    </div>
  )
}
