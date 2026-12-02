import { Building2, History, Settings } from 'lucide-react'
import { go } from '../app/route'
import { currentUser } from '../data/mock/user'
import { buttonClass } from './ui/buttonClass'

/** 맨 위 얇은 앱 바. 화면에서 유일하게 어두운 띠라 작업 영역과 구분된다. 제품 이름은 미정이라 쓰지 않는다. */
export function AppBar() {
  return (
    <div className="flex h-10 items-center justify-between bg-band px-5 text-body text-band-ink">
      <nav aria-label="주 메뉴" className="flex items-center gap-1">
        <span className="mr-4 inline-flex items-center gap-2 font-semibold">
          <Building2 aria-hidden size={15} strokeWidth={2} />
          {currentUser.org}
        </span>
        {/* 이동할 수 있는 메뉴: 분석 기록(#/history), 설정(#/setup 준비 확인 · 내 컴퓨터 설정, 안의 탭으로 #/team 팀 설정) */}
        <button type="button" onClick={() => go('history')} className={buttonClass('ghost-dark', 'gap-1.5')}>
          <History aria-hidden size={14} strokeWidth={2} />
          분석 기록
        </button>
        <button type="button" onClick={() => go('setup')} className={buttonClass('ghost-dark', 'gap-1.5')}>
          <Settings aria-hidden size={14} strokeWidth={2} />
          설정
        </button>
      </nav>
    </div>
  )
}
