/* 처음 실행 · 설정 화면의 값 다루기.
   내 컴퓨터 설정(GET /settings/local)의 fields 를 입력칸으로 그리고, 입력한 글자를 LocalSettings 로 되돌린다.
   빈 칸 = 정하지 않음(백엔드가 기본값을 씀). 기본값은 입력칸의 placeholder 로 보여 준다. */
import type { StartupView } from '../../data/back/models'
import type { LocalSettings, SettingField } from '../../data/back/types'

/** 입력칸의 글자들. 키는 LocalSettings 의 칸 이름 */
export type LocalDraft = Record<string, string>

/** 이 화면이 그리는 입력 종류. 내 컴퓨터 설정에는 이 셋만 있다(팀 설정의 목록 · 짝 입력은 쓰지 않음) */
export const LOCAL_INPUTS: ReadonlyArray<SettingField['input']> = ['folder', 'text', 'number']

/** 스키마는 default · current 를 객체로 적지만 실제로는 글자 · 숫자가 온다. 화면에 찍을 글자로 바꾼다 */
export function shown(value: unknown): string {
  if (value === null || value === undefined) return ''
  if (typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean') return String(value)
  return ''
}

/** 저장된 설정 → 입력칸 글자. 정하지 않은 칸(빈 글자, 0)은 비워 placeholder(기본값)가 보이게 한다 */
export function draftFrom(saved: LocalSettings): LocalDraft {
  const draft: LocalDraft = {}
  for (const [key, value] of Object.entries(saved)) draft[key] = value === 0 ? '' : shown(value)
  return draft
}

/** 입력칸 글자 → 저장할 설정. 숫자 칸은 비우면 0(= 기본값) */
export function settingsFrom(draft: LocalDraft): LocalSettings {
  const text = (key: string) => (draft[key] ?? '').trim()
  const n = Number(text('max_parallel_groups'))
  return {
    source_dir: cleanPath(text('source_dir')),
    workspace_dir: cleanPath(text('workspace_dir')),
    user_name: text('user_name'),
    max_parallel_groups: Number.isFinite(n) && n > 0 ? Math.floor(n) : 0,
  }
}

/** 준비 노선에서 각 줄의 자리. 처음으로 안 된 줄이 현재, 그 앞은 지나옴, 그 뒤는 아직(그 줄 자체가 됐더라도 차례가 아님) */
export function routeStates(view: StartupView): Array<'done' | 'current' | 'waiting'> {
  const at = view.status.checks.findIndex((c) => !c.ok)
  return view.status.checks.map((_, i) => (at < 0 || i < at ? 'done' : i === at ? 'current' : 'waiting'))
}

/** 경로 입력 정리: 탐색기에서 "경로로 복사"하면 붙는 따옴표와 앞뒤 공백을 지운다 */
export const cleanPath = (text: string) => text.trim().replace(/^"(.*)"$/, '$1').trim()

/** 사람이 손대야 다음으로 갈 수 있는지(로그인 · 자료 폴더 · 팀 설정 중 하나가 안 됨).
 *  기초 정리만 남았으면(needs_build) 백엔드가 스스로 돌리므로 사람이 할 일은 없다 */
export function needsPerson(view: StartupView): boolean {
  return !view.status.ready && !view.status.needs_build && view.job.state !== 'running'
}

/** 내 컴퓨터 설정 칸의 화면 문구. 백엔드(config.py local_setting_fields)의 설명은 "~한다 / ~씀" 말투라 화면에서는 부드럽게 바꿔 보여 준다.
 *  여기에 없는 칸(백엔드에 새로 생긴 칸)은 백엔드 문구를 그대로 쓴다. 칸의 뜻이 바뀌면 백엔드 설명과 함께 맞춘다. */
export const FIELD_COPY: Record<string, { labelNote?: string; description: string; effect?: string }> = {
  source_dir: {
    labelNote: '회사 사내 자료 경로',
    description:
      '회사 사내 자료(실적증명서 · 인증서 · 지난 제안서 · 샘플 공고 등) 원문이 들어 있는 상위 폴더예요. 팀원과 사내 자료를 함께 쓰려면 공유 드라이브 폴더를 지정하세요. 이 아래의 하위 폴더 이름은 팀 설정 › 자료 읽기의 역할 폴더와 연결돼요.',
    effect: '바꾸면 다음 확인 때 자료를 처음부터 다시 정리해요.',
  },
  workspace_dir: {
    labelNote: '분석 결과 및 히스토리 저장 공간',
    description:
      '기초 정리된 회사 정보, 공고 분석 결과, 분석 기록(히스토리)과 팀 설정(settings.json)이 저장되는 공간이에요. 팀원과 기록 · 설정을 함께 쓰려면 공유 드라이브 폴더를 지정하세요.',
    effect: '바꾸면 그 폴더에 있는 기록을 바로 이어서 써요.',
  },
  user_name: {
    labelNote: '작성자 · 검토자 표기',
    description: '분석 기록과 최종 판정 · 보고서에 작성자 이름으로 기록돼요.',
    effect: '다음 기록부터 이 이름으로 남아요.',
  },
  max_parallel_groups: {
    labelNote: '한 번에 처리할 공고 개수',
    description: '한 번에 분석하는 공고 수예요. Claude 구독 사용량이 넉넉하지 않다면 낮게 두는 게 좋아요. 비워 두면 기본값을 써요.',
    effect: '다음 분석부터 적용돼요.',
  },
}

/** 설정 문제 문구를 부드럽게: 백엔드의 "자료 폴더가 없음: 경로" → "이 경로에 폴더가 없어요: 경로" */
export function softProblem(message: string): string {
  const missing = /^(.+?)가 없음: (.+)$/.exec(message)
  if (missing) return `이 경로에서 폴더를 찾지 못했어요. 경로를 다시 확인해 주세요: ${missing[2]}`
  return message.replace(/함$/, '해요').replace(/음$/, '어요')
}
