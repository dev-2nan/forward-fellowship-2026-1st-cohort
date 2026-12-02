import { go } from '../app/route'
import type { SettingsTab } from '../app/settingsModal'
import { Tabs } from './ui/Tabs'

type Props = {
  current: SettingsTab
  /** 팝업 안에서 쓰일 때 URL을 바꾸지 않고 내부 탭만 전환한다 */
  onSelect?: (tab: SettingsTab) => void
}

/** 설정 화면 맨 위 탭. 앱 바 "설정" 하나로 들어와 저장 범위로 나눈다:
 *  준비 확인 · 내 컴퓨터 설정(#/setup, 이 컴퓨터에만) / 팀 설정(#/team, 작업 폴더에 저장돼 팀이 같이 씀) /
 *  공고 수집(#/collect, 수집기의 나라장터 API 키 · 저장 폴더. 수집기 자체 화면은 쓰지 않는다).
 *  팝업에서는 onSelect 로 내부 탭만 바꾸고, 직접 URL(#/setup · #/team · #/collect)에서는 해시 경로로 이동한다. */
export function SettingsTabs({ current, onSelect }: Props) {
  return (
    <div className="shrink-0 bg-sheet px-5">
      <Tabs<SettingsTab>
        label="설정 나누기"
        value={current}
        onChange={(t) => (onSelect ? onSelect(t) : go(t))}
        items={[
          { key: 'setup', label: '준비 확인 · 내 컴퓨터 설정' },
          { key: 'team', label: '팀 설정' },
          { key: 'collect', label: '공고 수집' },
        ]}
      />
    </div>
  )
}
