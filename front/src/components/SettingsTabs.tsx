import { go } from '../app/route'
import { Tabs } from './ui/Tabs'

type Tab = 'setup' | 'team' | 'collect'

/** 설정 화면 맨 위 탭. 앱 바 "설정" 하나로 들어와 저장 범위로 나눈다:
 *  준비 확인 · 내 컴퓨터 설정(#/setup, 이 컴퓨터에만) / 팀 설정(#/team, 작업 폴더에 저장돼 팀이 같이 씀) /
 *  공고 수집(#/collect, 수집기의 나라장터 API 키 · 저장 폴더. 수집기 자체 화면은 쓰지 않는다).
 *  탭마다 주소가 따로라 준비 순서 · 판정 화면에서 팀 설정으로 바로 보낼 수 있다. PageFrame 의 head 면 아래, 작업 영역 위에 둔다. */
export function SettingsTabs({ current }: { current: Tab }) {
  return (
    <div className="bg-sheet px-5">
      <Tabs<Tab>
        label="설정 나누기"
        value={current}
        onChange={(t) => go(t)}
        items={[
          { key: 'setup', label: '준비 확인 · 내 컴퓨터 설정' },
          { key: 'team', label: '팀 설정' },
          { key: 'collect', label: '공고 수집' },
        ]}
      />
    </div>
  )
}
