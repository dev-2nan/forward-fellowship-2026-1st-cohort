import type { SettingsTab } from '../app/settingsModal'
import { CollectSettingsScreen } from '../screens/collect/CollectSettingsScreen'
import { SetupScreen } from '../screens/setup/SetupScreen'
import { TeamSettingsScreen } from '../screens/team/TeamSettingsScreen'

type Props = {
  tab: SettingsTab
  onTab: (tab: SettingsTab) => void
  onClose: () => void
}

/** 설정 팝업. 현재 보고 있는 화면을 벗어나지 않고 준비 확인 · 팀 설정 · 공고 수집을 오간다. */
export function SettingsDialog({ tab, onTab, onClose }: Props) {
  const modal = { onClose, onTab }
  switch (tab) {
    case 'setup':
      return <SetupScreen onNext={onClose} modal={modal} />
    case 'team':
      return <TeamSettingsScreen modal={modal} />
    case 'collect':
      return <CollectSettingsScreen modal={modal} />
  }
}
