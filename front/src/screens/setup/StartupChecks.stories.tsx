import type { Meta, StoryObj } from '@storybook/react-vite'
import type { StartupView } from '../../data/back/models'
import { StartupChecks } from './StartupChecks'

/* 처음 실행 확인의 준비 노선. 설명 글자는 분석 백엔드(workflows.startup_status, llm_client.login_status)가 실제로 주는 문장이고,
   자료 폴더 경로 · 시각 · 카드 수는 시안용 예시다. */

const meta = {
  title: '화면/설정 · 부품',
  component: StartupChecks,
  parameters: { layout: 'padded' },
  decorators: [(Story) => <div className="w-[760px]">{Story()}</div>],
  args: { waitingLogin: false, onLogin: () => {}, onLogout: () => {}, onCheck: () => {} },
} satisfies Meta<typeof StartupChecks>

export default meta
type Story = StoryObj<typeof meta>

const idle = { state: 'idle', message: '' } as const

function view(checks: Array<[boolean, string]>, extra: Partial<StartupView['status']> = {}, job: StartupView['job'] = idle): StartupView {
  const names = ['AI 로그인', '자료 폴더', '팀 설정', '회사 자료 기초 정리']
  const list = checks.map(([ok, message], i) => ({ name: names[i], ok, message }))
  const first = list.find((c) => !c.ok)
  return {
    status: { ready: !first, checks: list, next_step: first ? `${first.name}: ${first.message}` : '공고를 올려 분석할 수 있음', ...extra },
    job,
    started_build: false,
  }
}

/** 처음 켰을 때: 로그인은 됐고 자료 폴더를 정해야 한다. 기초 정리는 차례가 아니라 "대기". */
export const 자료_폴더_필요: Story = {
  args: {
    view: view([
      [true, 'Claude Code 로그인됨 (claude.ai, max)'],
      [false, '내 컴퓨터 설정에서 자료 폴더(회사 자료 원문 폴더)를 정하세요'],
      [true, '문제 없음'],
      [false, '아직 안 함'],
    ]),
  },
}

/** 로그인이 안 됨: 그 자리에 "Claude 로그인" 버튼. */
export const 로그인_필요: Story = {
  args: {
    view: view([
      [false, 'Claude Code 로그인 안 됨: 로그인하세요'],
      [false, '내 컴퓨터 설정에서 자료 폴더(회사 자료 원문 폴더)를 정하세요'],
      [true, '문제 없음'],
      [false, '아직 안 함'],
    ]),
  },
}

/** 로그인 창을 연 뒤: 로그인을 마치면 자동으로 다음 단계로 넘어간다고 알린다. */
export const 로그인_기다리는_중: Story = {
  args: { ...로그인_필요.args, waitingLogin: true },
}

/** Claude Code가 설치돼 있지 않음: 로그인 버튼 대신 설치 명령. */
export const Claude_Code_없음: Story = {
  args: {
    view: view([
      [false, 'Claude Code가 없음 (claude): Claude Code를 설치한 뒤 다시 실행: 로그인하세요'],
      [false, '내 컴퓨터 설정에서 자료 폴더(회사 자료 원문 폴더)를 정하세요'],
      [true, '문제 없음'],
      [false, '아직 안 함'],
    ]),
  },
}

/** 앞의 셋이 다 됨: 기초 정리가 돈다(파랑 회전 = 처리 진행). */
export const 기초_정리_중: Story = {
  args: {
    view: view(
      [
        [true, 'Claude Code 로그인됨 (claude.ai, max)'],
        [true, 'C:\\회사자료 (예시)'],
        [true, '문제 없음'],
        [false, '아직 안 함'],
      ],
      { needs_build: true },
      { state: 'running', message: '' },
    ),
  },
}

/** 네 가지가 다 됨: 노선이 끝까지 파랑. */
export const 준비_완료: Story = {
  args: {
    view: view([
      [true, 'Claude Code 로그인됨 (claude.ai, max)'],
      [true, 'C:\\회사자료 (예시)'],
      [true, '문제 없음'],
      [true, '최신 (2026-12-01T08:20:11, 카드 312개) (예시)'],
    ]),
  },
}
