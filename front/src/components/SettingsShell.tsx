import type { ReactNode } from 'react'
import type { SettingsModalProps, SettingsTab } from '../app/settingsModal'
import { PageFrame } from './PageFrame'
import { SettingsTabs } from './SettingsTabs'
import { Dialog } from './ui/Dialog'

type Props = {
  tab: SettingsTab
  description: string
  figure?: { label: string; value: ReactNode }
  footer: ReactNode
  children: ReactNode
  /** 주면 현재 작업 화면 위에 대형 팝업(Dialog)으로 띄우고, 없으면 전체 페이지(PageFrame)로 그린다 */
  modal?: SettingsModalProps
}

/** 설정 3개 탭(준비 확인 · 팀 설정 · 공고 수집)의 공통 틀.
 *  헤더 "설정"에서 열면 작업 화면을 유지한 채 Dialog 팝업으로, 직접 URL(#/setup · #/team · #/collect)이나 스토리에서는 PageFrame 으로 그린다. */
export function SettingsShell({ tab, description, figure, footer, children, modal }: Props) {
  if (modal) {
    return (
      <Dialog
        open
        onClose={modal.onClose}
        title="설정"
        description={description}
        figure={figure}
        subHeader={<SettingsTabs current={tab} onSelect={modal.onTab} />}
        footer={footer}
      >
        {children}
      </Dialog>
    )
  }
  return (
    <PageFrame title="설정" description={description} figure={figure} footer={footer}>
      <SettingsTabs current={tab} />
      {children}
    </PageFrame>
  )
}
