import { Building2, FileSearch, History, Settings } from 'lucide-react'
import { useCurrent } from '../app/current'
import { go, useRoute } from '../app/route'
import { useSettingsModal } from '../app/settingsModal'
import { currentUser } from '../data/mock/user'
import { Button } from './ui/Button'

/** 맨 위 얇은 앱 바. 화면에서 유일하게 어두운 띠라 작업 영역과 구분된다. 제품 이름은 미정이라 쓰지 않는다. */
export function AppBar() {
  const { openSettings } = useSettingsModal()
  const { workspace } = useCurrent()
  const route = useRoute()
  const inHistory = route === 'history'
  const inSettings = route === 'setup' || route === 'team' || route === 'collect'
  const inAnalysis = !inHistory && !inSettings

  const openAnalysis = () => {
    const active = workspace?.items.find((t) => t.active)
    if (workspace && active && !active.empty && (inHistory || inSettings)) workspace.onSelect(active.id)
    else go('start')
  }

  return (
    <div className="flex h-9 items-center justify-between bg-band px-5 text-body-sm text-band-ink">
      <nav aria-label="주 메뉴" className="flex items-center gap-1">
        <span className="mr-4 inline-flex items-center gap-2 font-semibold">
          <Building2 aria-hidden size={14} strokeWidth={2} />
          {currentUser.org}
        </span>
        {/* 이동할 수 있는 메뉴: 공고 분석(열린 공고 탭 복귀 또는 #/start), 분석 기록(#/history), 설정(팝업) */}
        <Button
          variant="ghost-dark"
          size="sm"
          aria-current={inAnalysis ? 'page' : undefined}
          onClick={openAnalysis}
          className="gap-1.5"
          icon={<FileSearch aria-hidden size={14} strokeWidth={2} />}
        >
          공고 분석
        </Button>
        <Button
          variant="ghost-dark"
          size="sm"
          aria-current={inHistory ? 'page' : undefined}
          onClick={() => go('history')}
          className="gap-1.5"
          icon={<History aria-hidden size={14} strokeWidth={2} />}
        >
          분석 기록
        </Button>
        <Button
          variant="ghost-dark"
          size="sm"
          aria-current={inSettings ? 'page' : undefined}
          onClick={() => openSettings('setup')}
          className="gap-1.5"
          icon={<Settings aria-hidden size={14} strokeWidth={2} />}
        >
          설정
        </Button>
      </nav>
    </div>
  )
}
