import { useState } from 'react'
import type { SettingsTab } from '../app/settingsModal'
import { CollectSettingsScreen } from '../screens/collect/CollectSettingsScreen'
import { SetupScreen } from '../screens/setup/SetupScreen'
import { TeamSettingsScreen } from '../screens/team/TeamSettingsScreen'

type Props = {
  tab: SettingsTab
  onTab: (tab: SettingsTab) => void
  onClose: () => void
}

/** 설정 팝업. 현재 보고 있는 화면을 벗어나지 않고 준비 확인 · 팀 설정 · 공고 수집을 오간다.
 *  저장하지 않은 변경 사항이 있을 때 탭 전환이나 닫기 전에 확인받아 실수로 잃지 않도록 한다. */
export function SettingsDialog({ tab, onTab, onClose }: Props) {
  const [dirty, setDirty] = useState(false)

  const confirmLeave = (next: () => void) => {
    if (dirty && !window.confirm('저장하지 않은 변경 사항이 있습니다. 저장하지 않고 이동하시겠습니까?')) return
    setDirty(false)
    next()
  }

  const guardedClose = () => confirmLeave(onClose)
  const guardedTab = (nextTab: SettingsTab) => {
    if (nextTab === tab) return
    confirmLeave(() => onTab(nextTab))
  }

  const modal = { onClose: guardedClose, onTab: guardedTab }
  switch (tab) {
    case 'setup':
      return <SetupScreen onNext={guardedClose} modal={modal} onDirtyChange={setDirty} />
    case 'team':
      return <TeamSettingsScreen modal={modal} onDirtyChange={setDirty} />
    case 'collect':
      return <CollectSettingsScreen modal={modal} onDirtyChange={setDirty} />
  }
}
