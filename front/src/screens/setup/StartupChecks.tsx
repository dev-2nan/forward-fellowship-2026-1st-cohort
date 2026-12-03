import { ArrowRight, Check, CircleAlert, LoaderCircle, LogIn, LogOut, Play, RotateCw } from 'lucide-react'
import { aiText } from '../../app/format'
import { Button } from '../../components/ui/Button'
import type { StartupView } from '../../data/back/models'
import { cleanRoleText } from '../../app/roles'
import { routeStates } from './setup'

type Props = {
  view: StartupView
  waitingLogin: boolean
  onLogin: () => void
  /** 1번 줄이 됐을 때의 "로그아웃"(계정을 바꿀 때). 확인 팝업은 부르는 쪽이 띄운다 */
  onLogout?: () => void
  onCheck: () => void
  /** 팀 설정 탭으로(#/team). 3번 줄의 버튼 */
  onTeam?: () => void
  /** 4번 줄: 기초 정리가 최신이어도 지금 다시 한다(회사 자료 파일을 막 바꿨을 때) */
  onRebuild?: () => void
}

/** 처음 실행 확인 넷(LLM 로그인 → 자료 폴더 → 팀 설정 → 회사 자료 기초 정리)을 세로 진행 노선으로 그린다.
 *  노선 문법은 TrackBar 와 같다: 지나온 길과 현재 위치만 파랑, 앞으로 갈 곳은 ink/45 윤곽 점과 ink/20 선, 현재 단계 이름은 track-ink.
 *  각 줄의 상태 글자(됨 · 할 일 · 대기)는 판정이 아니므로 상태색 · 도장을 쓰지 않는다(DESIGN.md 두 체계 Rule).
 *  이름과 설명은 백엔드가 주는 한글 그대로. 순서는 백엔드가 정한다(workflows.startup_status): 0 로그인, 3 기초 정리. */
export function StartupChecks({ view, waitingLogin, onLogin, onLogout, onCheck, onTeam, onRebuild }: Props) {
  const running = view.job.state === 'running'
  const states = routeStates(view)
  const checks = view.status.checks
  return (
    <section aria-labelledby="startup-route-title" className="border border-rule bg-sheet">
      <header className="flex items-baseline justify-between border-b border-rule px-5 py-3">
        <h2 id="startup-route-title" className="text-headline font-bold text-ink">
          준비 순서
        </h2>
        <span className="text-caption text-ink-3">위에서부터 차례로</span>
      </header>
      <ol aria-label="처음 실행 확인" className="py-1">
        {checks.map((c, i) => {
          const pos = states[i]
          const current = pos === 'current'
          const reached = pos !== 'waiting'
          const building = i === 3 && running
          const notInstalled = i === 0 && !c.ok && c.message.includes('없음')
          return (
            <li key={c.name} aria-current={current ? 'step' : undefined} className="grid grid-cols-[56px_minmax(0,1fr)_auto] gap-x-3 pr-5">
              {/* 노선: 위 선 · 점 · 아래 선. 줄 높이만큼 늘어나 다음 줄과 이어진다 */}
              <div aria-hidden className="flex flex-col items-center">
                <span className={`h-4 w-[3px] ${i === 0 ? '' : reached ? 'bg-track' : 'bg-ink/20'}`} />
                <span className={`size-3.5 shrink-0 rounded-full border-2 ${reached ? 'border-track bg-track' : 'border-ink/45 bg-sheet'}`} />
                <span className={`w-[3px] flex-1 ${i === checks.length - 1 ? '' : pos === 'done' ? 'bg-track' : 'bg-ink/20'}`} />
              </div>
              <div className="min-w-0 py-3">
                <div className="flex items-baseline gap-2">
                  <span className="font-mono text-caption font-semibold text-ink-2">{i + 1}</span>
                  <span className={`text-title font-semibold ${current ? 'text-track-ink' : reached ? 'text-ink' : 'text-ink-2'}`}>{aiText(c.name)}</span>
                  {building ? (
                    <span className="inline-flex items-center gap-1 self-center text-caption font-semibold text-track-ink">
                      <LoaderCircle aria-hidden size={14} strokeWidth={2.25} className="animate-spin" />
                      정리 중
                    </span>
                  ) : c.ok ? (
                    <span className="inline-flex items-center gap-1 self-center text-caption font-semibold text-ink-2">
                      <Check aria-hidden size={14} strokeWidth={2.5} />됨
                    </span>
                  ) : i === 3 && !view.status.needs_build ? (
                    // 앞의 셋이 다 돼야 시작할 수 있다. 안 된 것이 아니라 아직 차례가 아님
                    <span className="self-center text-caption font-semibold text-ink-3">대기</span>
                  ) : (
                    <span className="inline-flex items-center gap-1 self-center text-caption font-semibold text-ink">
                      <CircleAlert aria-hidden size={14} strokeWidth={2.25} />할 일
                    </span>
                  )}
                </div>
                <p className="mt-0.5 break-all text-body-sm text-ink-2">{aiText(cleanRoleText(c.message))}</p>
                {notInstalled && (
                  <p className="mt-1 text-body-sm text-ink-2">
                    AI 분석 도구(Claude Code)가 설치되어 있지 않습니다. 설치하면 이 화면이 자동으로 확인합니다. (담당자 설치 명령:{' '}
                    <code className="rounded-xs border border-rule bg-field px-1 font-mono text-caption font-semibold text-ink">npm install -g @anthropic-ai/claude-code</code>)
                  </p>
                )}
                {/* 로그인이 안 된 동안은 몇 초마다, 그리고 앱 창으로 돌아올 때 확인한다(useSetup). 그래서 "다시 확인"을 누를 필요가 없다 */}
                {i === 0 && !c.ok && !notInstalled && (
                  <p role="status" className="mt-1 flex items-center gap-1.5 text-body-sm text-ink-2">
                    <LoaderCircle aria-hidden size={14} strokeWidth={2.25} className="shrink-0 animate-spin text-ink-3" />
                    {waitingLogin ? '열린 창과 브라우저에서 로그인을 마치면 자동으로 다음 단계로 넘어갑니다.' : '로그인을 마치면 자동으로 다음 단계로 넘어갑니다.'}
                  </p>
                )}
                {i === 0 && c.ok && onLogout && running && <p className="mt-1 text-caption text-ink-3">기초 정리가 도는 동안은 로그아웃할 수 없습니다.</p>}
                {i === 1 && current && <p className="mt-1 text-body-sm text-ink-2">오른쪽 "내 컴퓨터 설정"에서 폴더를 고르고 저장해 주세요.</p>}
              </div>
              <div className="self-center">
                {i === 0 && !c.ok && !notInstalled && (
                  <Button onClick={onLogin} icon={<LogIn aria-hidden size={15} />}>
                    {waitingLogin ? '로그인 창 다시 열기' : 'Claude 로그인'}
                  </Button>
                )}
                {i === 0 && c.ok && onLogout && (
                  <Button onClick={onLogout} disabled={running} icon={<LogOut aria-hidden size={15} />}>
                    로그아웃
                  </Button>
                )}
                {/* 팀 설정: 백엔드 준비 순서에 있으니 검사 결과는 여기 두고, 고치는 곳은 "팀 설정" 탭이다 */}
                {i === 2 && onTeam && (
                  <Button onClick={onTeam} trailingIcon={<ArrowRight aria-hidden size={15} />}>
                    {c.ok ? '팀 설정 열기' : '팀 설정 고치기'}
                  </Button>
                )}
                {i === 3 && c.ok && !running && onRebuild && (
                  <Button onClick={onRebuild} icon={<RotateCw aria-hidden size={15} />}>
                    다시 정리
                  </Button>
                )}
                {i === 3 && !c.ok && !running && view.status.needs_build && (
                  <Button onClick={onCheck} icon={<Play aria-hidden size={15} />}>
                    기초 정리 시작
                  </Button>
                )}
              </div>
            </li>
          )
        })}
      </ol>
    </section>
  )
}
