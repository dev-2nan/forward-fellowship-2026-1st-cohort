import { ArrowRight, RotateCw } from 'lucide-react'
import { useState } from 'react'
import { AgentProgress } from '../../components/AgentProgress'
import { SettingsShell } from '../../components/SettingsShell'
import { BarNum, StepBar, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { aiText } from '../../app/format'
import { progressView } from '../../app/progress'
import { cleanRoleText } from '../../app/roles'
import { go } from '../../app/route'
import type { SettingsModalProps } from '../../app/settingsModal'
import { LocalSettingsForm } from './LocalSettingsForm'
import { LogoutDialog } from './LogoutDialog'
import { StartupChecks } from './StartupChecks'
import { useSetup } from './useSetup'

type Props = {
  /** 준비가 끝나 다음 화면으로(팝업이면 닫기) */
  onNext: () => void
  /** 설정 팝업 안에서 열렸을 때 */
  modal?: SettingsModalProps
  /** 저장하지 않은 변경 여부를 상위에 알린다(모달 탭 전환 · 닫기 보호용) */
  onDirtyChange?: (dirty: boolean) => void
}

/** 처음 실행 · 설정. 화면이 켜졌을 때 로그인 · 자료 폴더 · 팀 설정이 안 돼 있으면 여기로 온다(App.tsx).
 *  명령줄 없이 여기서 Claude 로그인, 내 컴퓨터 설정, 회사 자료 기초 정리까지 마친다(back/handover/README.md 2절).
 *  공고 한 건의 단계가 아니라서 운송장 칸 · 5단계 노선 대신 head 면에 제목과 준비 수만 둔다.
 *  작업 영역은 다른 단계와 같은 split: 왼쪽 준비 노선(+ 기초 정리 진행), 오른쪽 내 컴퓨터 설정. */
export function SetupScreen({ onNext, modal, onDirtyChange }: Props) {
  const s = useSetup()
  const [logoutOpen, setLogoutOpen] = useState(false)
  const [loggingOut, setLoggingOut] = useState(false)
  const checks = s.view?.status.checks ?? []
  const okCount = checks.filter((c) => c.ok).length
  const ready = s.view?.status.ready ?? false
  const job = s.view?.job
  const build = progressView(s.events)

  return (
    <SettingsShell
      tab="setup"
      modal={modal}
      description="네 가지가 준비되면 공고를 분석할 수 있습니다. 회사 자료 기초 정리는 앞의 셋이 끝나면 자동으로 시작됩니다."
      figure={
        s.view && {
          label: '준비',
          value: (
            <>
              <span className="font-mono">{okCount}</span>
              <span className="font-mono text-ink-2"> / {checks.length}</span>
            </>
          ),
        }
      }
      footer={
        <StepBar
          summary={
            <p role="status">
              {!s.view ? (
                s.offline ? '분석기에 연결하지 못했습니다' : '확인하는 중'
              ) : ready ? (
                '준비 완료 · 공고를 찾아 분석할 수 있습니다'
              ) : (
                <>
                  준비 <BarNum>{okCount}</BarNum>
                  <span className="font-mono text-ink-3"> / {checks.length}</span> · 다음 할 일: {aiText(cleanRoleText(s.view.status.next_step))}
                </>
              )}
            </p>
          }
          actions={
            <>
              <Button variant="primary" disabled={!modal && !ready} onClick={onNext} trailingIcon={!modal ? <ArrowRight aria-hidden size={17} /> : undefined}>
                {modal ? '닫기' : '공고 분석 시작'}
              </Button>
            </>
          }
        />
      }
    >
      <WorkArea layout="split" className="items-start [scrollbar-gutter:stable]">
        <div className="flex min-w-0 flex-col gap-3">
          {s.offline && (
            <Callout kind="error" title="분석기에 연결하지 못했습니다" action={<Button onClick={() => void s.check()} icon={<RotateCw aria-hidden size={15} />}>지금 다시 연결</Button>}>
              분석기를 켜면 자동으로 다시 연결합니다(몇 초마다 다시 시도).
            </Callout>
          )}
          {s.error && (
            <Callout kind="error" title="요청을 처리하지 못했습니다">
              {s.error}
            </Callout>
          )}
          {s.view && (
            <StartupChecks
              view={s.view}
              waitingLogin={s.waitingLogin}
              onLogin={() => void s.login()}
              onLogout={() => setLogoutOpen(true)}
              onCheck={() => void s.check()}
              onTeam={() => (modal ? modal.onTab('team') : go('team'))}
              onRebuild={() => void s.rebuild()}
            />
          )}
          <LogoutDialog
            open={logoutOpen}
            busy={loggingOut}
            onClose={() => setLogoutOpen(false)}
            onConfirm={async () => {
              setLoggingOut(true)
              await s.logout()
              // 실패해도 닫는다: 이유(분석이 도는 중 등)는 위의 오류 줄이 보여 준다
              setLoggingOut(false)
              setLogoutOpen(false)
            }}
          />
          {job?.state === 'failed' && (
            <Callout kind="error" title="회사 자료 기초 정리가 실패했습니다" action={<Button onClick={() => void s.rebuild()}>다시 시도</Button>}>
              {aiText(job.message)}
            </Callout>
          )}
          {job && job.state !== 'idle' && build.steps.length > 0 && (
            <AgentProgress
              title={job.state === 'running' ? '회사 자료를 정리하는 중' : '회사 자료 기초 정리'}
              steps={build.steps}
              progress={build.bar}
              finished={job.state !== 'running'}
              total={build.total}
            />
          )}
          {job?.state === 'running' && <p className="text-center text-caption text-ink-3">처음 한 번은 몇 분 걸립니다. 그다음부터는 바뀐 파일만 다시 읽어 몇 초면 끝납니다.</p>}
        </div>
        {s.view && <LocalSettingsForm onSaved={() => void s.check()} onDirtyChange={onDirtyChange} />}
      </WorkArea>
    </SettingsShell>
  )
}
