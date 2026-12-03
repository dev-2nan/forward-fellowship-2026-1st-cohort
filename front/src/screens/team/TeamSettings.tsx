import { RotateCcw, Save } from 'lucide-react'
import { Fragment, useEffect, useState } from 'react'
import { cleanRoleText } from '../../app/roles'
import type { SettingsModalProps } from '../../app/settingsModal'
import { SettingsShell } from '../../components/SettingsShell'
import { BarNum, BarSep, StepBar, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import type { SettingField, SettingProblem, WorkspaceSettings } from '../../data/back/types'
import { draftFrom, isChanged, isDirty, type ProofRow, SECTIONS, settingsFrom, type TeamDraft, toDraft } from './team'
import { FolderHierarchyGuide, TeamField } from './TeamFields'

type Props = {
  /** 팀 설정(GET /settings)의 fields. 불러오기 전이면 없다 */
  fields?: SettingField[]
  problems: SettingProblem[]
  /** 내 컴퓨터 설정에 저장된 자료 폴더 경로(역할 · 원본 증빙 폴더 기준 위치 표시용) */
  sourceDir?: string
  /** 내 컴퓨터 설정 탭(#/setup)으로 이동 */
  onOpenLocal?: () => void
  /** 설정 팝업 안에서 열렸을 때 */
  modal?: SettingsModalProps
  /** 스토리용: 처음부터 바꿔 둔 입력 */
  initial?: Partial<TeamDraft>
  /** 입력이 바뀔 때마다(저장할 값). 화면이 잠시 뒤 확인(POST /settings/check)을 보낸다 */
  onDraft?: (settings: WorkspaceSettings) => void
  onSave?: (settings: WorkspaceSettings) => void
  saving?: boolean
  /** 불러오기 · 저장이 실패한 이유(백엔드 문구 그대로) */
  error?: string
  /** 저장한 뒤의 안내 */
  savedNote?: string
  /** 저장하지 않은 변경 여부를 상위에 알린다(모달 탭 전환 · 닫기 보호용) */
  onDirtyChange?: (dirty: boolean) => void
}

/** 팀 설정. 설정 화면의 두 번째 탭(#/team). 작업 폴더의 settings.json 에 저장돼 팀원 모두가 같은 기준으로 판정받는다.
 *  SettingsShell 안에 묶음 칸(내 컴퓨터 설정 칸과 같은 모양) 셋을 쌓는다: 판정 기준 · 자료 읽기 · 평가 연결 키워드.
 *  묶음은 바꿨을 때 생기는 일로 나눈다. 백엔드 주고받기는 TeamSettingsScreen 이 한다. */
export function TeamSettings({ fields, problems, sourceDir, onOpenLocal, modal, initial, onDraft, onSave, saving = false, error, savedNote, onDirtyChange }: Props) {
  const [draft, setDraft] = useState<TeamDraft>(() => ({ ...(fields ? draftFrom(fields) : {}), ...initial }) as TeamDraft)
  const list = fields ?? []
  const byKey = new Map(list.map((f) => [f.key, f]))
  const roleFolders = (draft.input_folders as Record<string, string> | undefined) ?? {}
  const defaultRoleFolders = (byKey.get('input_folders')?.default as Record<string, unknown> | undefined) ?? {}
  const defaultCompanyFolder = typeof defaultRoleFolders.company_records === 'string' ? defaultRoleFolders.company_records : ''
  const companyFolder = roleFolders.company_records?.trim() || defaultCompanyFolder || '회사 자료'
  const proofRows = (draft.proof_folders as ProofRow[] | undefined) ?? []

  const changedCount = list.filter((f) => isChanged(f, draft[f.key])).length
  const dirty = list.filter((f) => isDirty(f, draft[f.key]))
  const rebuild = dirty.some((f) => SECTIONS.find((s) => s.id === 'read')?.keys.includes(f.key))
  const invalidNumber = list.some((f) => f.input === 'number' && String(draft[f.key] ?? '').trim() !== '' && !Number.isFinite(Number(draft[f.key])))

  useEffect(() => {
    onDirtyChange?.(dirty.length > 0)
  }, [dirty.length, onDirtyChange])

  const update = (next: TeamDraft) => {
    setDraft(next)
    onDraft?.(settingsFrom(list, next))
  }

  return (
    <SettingsShell
      tab="team"
      modal={modal}
      description="팀 설정은 AI가 공고를 판정할 때 사용하는 기준입니다. 작업 폴더에 저장되어 팀원 모두에게 동일하게 적용되며, 변경하지 않은 항목은 기본값으로 판정합니다."
      figure={
        fields && {
          label: '기본값에서 바꾼 항목',
          value: (
            <>
              <span className="font-mono">{changedCount}</span>
              <span className="font-mono text-ink-2"> / {list.length}</span>
            </>
          ),
        }
      }
      footer={
        <StepBar
          summary={
            <p role="status">
              {saving ? (
                '저장하는 중'
              ) : dirty.length === 0 ? (
                (savedNote ?? '저장하지 않은 변경이 없습니다')
              ) : (
                <>
                  저장하지 않은 항목 <BarNum>{dirty.length}</BarNum>개
                  <BarSep />
                  {rebuild ? '저장하면 회사 자료 기초 정리를 다시 합니다' : '저장하면 다음 분석부터 반영됩니다'}
                </>
              )}
            </p>
          }
          actions={
            <>
              <Button disabled={dirty.length === 0 || saving} onClick={() => update(draftFrom(list))} icon={<RotateCcw aria-hidden size={15} />}>
                바꾼 것 취소
              </Button>
              <Button
                variant="primary"
                disabled={dirty.length === 0 || saving || problems.length > 0 || invalidNumber}
                onClick={() => onSave?.(settingsFrom(list, draft))}
                icon={<Save aria-hidden size={16} />}
              >
                팀 설정 저장
              </Button>
            </>
          }
        />
      }
    >
      <WorkArea layout="page" className="[scrollbar-gutter:stable]">
        <div className="flex w-full min-w-0 flex-col gap-3">
          {error && (
            <Callout kind="error" title={fields ? '팀 설정을 저장하지 못했습니다' : '팀 설정을 불러오지 못했습니다'}>
              {cleanRoleText(error)}
            </Callout>
          )}
          {rebuild && (
            <Callout kind="note" title="저장하면 회사 자료 기초 정리를 다시 진행합니다">
              회사 이름 · 대외비 키워드 · 폴더 설정을 바꾸면 자료 파일을 처음부터 다시 읽습니다. 처음 한 번은 몇 분 걸리며, 진행하는 동안에는 새 분석을 시작할 수 없습니다.
            </Callout>
          )}
          {fields &&
            SECTIONS.map((s) => {
              const items = s.keys.map((k) => byKey.get(k)).filter((f): f is SettingField => !!f)
              const n = items.filter((f) => isChanged(f, draft[f.key])).length
              return (
                <section key={s.id} aria-labelledby={`team-${s.id}`} className="flex flex-col border border-rule bg-sheet">
                  <header className="flex items-start justify-between gap-3 border-b border-rule px-5 py-3">
                    <div className="min-w-0">
                      <h2 id={`team-${s.id}`} className="text-headline font-bold text-ink">
                        {s.title}
                        <span className="ml-2 text-body font-medium text-ink-3">
                          바꾼 항목{' '}
                          <span className="font-mono">
                            {n} / {items.length}
                          </span>
                        </span>
                      </h2>
                      <p className="mt-0.5 text-body-sm text-ink-2">{s.effect}</p>
                    </div>
                  </header>
                  <div className="flex flex-col gap-6 px-5 py-4">
                    {items.map((f) => {
                      // 백엔드 확인 문구의 역할 표기만 화면 이름에 맞춰 정리하고, 같은 항목에 여럿이면 모두 이어 붙인다
                      const found = problems
                        .filter((p) => p.field === f.key)
                        .map((p) => cleanRoleText(p.message))
                        .join(' / ')
                      return (
                        <Fragment key={f.key}>
                          {f.key === 'input_folders' && (
                            <FolderHierarchyGuide
                              sourceDir={sourceDir}
                              roleField={f}
                              roleFolders={roleFolders}
                              proofRows={proofRows}
                              onOpenLocal={onOpenLocal}
                            />
                          )}
                          <TeamField
                            field={f}
                            value={draft[f.key]}
                            problem={found || undefined}
                            sourceDir={sourceDir}
                            companyFolder={companyFolder}
                            onChange={(v) => update({ ...draft, [f.key]: v })}
                            onReset={() => update({ ...draft, [f.key]: toDraft(f, f.default) })}
                          />
                        </Fragment>
                      )
                    })}
                  </div>
                </section>
              )
            })}
        </div>
      </WorkArea>
    </SettingsShell>
  )
}
