import { Plus, RotateCcw, X } from 'lucide-react'
import { aiText } from '../../app/format'
import { ROLE_LABEL } from '../../app/roles'
import { Button } from '../../components/ui/Button'
import { ChoiceGroup } from '../../components/ui/ChoiceGroup'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { TextField } from '../../components/ui/TextField'
import type { SettingField } from '../../data/back/types'
import { type DraftValue, isChanged, joinSubPath, type ProofRow, ROLE_HINT, similarYearsCopy, TEAM_COPY } from './team'

type Props = {
  field: SettingField
  value: DraftValue
  onChange: (value: DraftValue) => void
  /** 기본값으로 되돌리기 */
  onReset: () => void
  /** 백엔드 확인(POST /settings/check)이 이 칸에 준 문구 */
  problem?: string
  /** 내 컴퓨터 설정에 저장된 자료 폴더 경로(하위 폴더 연결 안내용) */
  sourceDir?: string
  /** 역할 폴더 중 "회사 자료" 폴더 이름(원본 증빙 폴더 기준 위치 표시용) */
  companyFolder?: string
}

/** 팀 설정 한 칸. 입력 종류(백엔드 fields 의 input)마다 TextField · ChoiceGroup 으로 그린다.
 *  글자 하나짜리 칸은 TextField 하나, 역할 · 묶음 · 증빙처럼 여러 값을 갖는 칸은 칸 이름 아래에 TextField 를 쌓는다. */
export function TeamField({ field: f, value, onChange, onReset, problem, sourceDir, companyFolder = '회사 자료' }: Props) {
  const changed = isChanged(f, value)
  const copy = f.key === 'similar_performance_years' ? similarYearsCopy(String(value)) : (TEAM_COPY[f.key] ?? aiText(f.description))
  const reset = changed && (
    <Button onClick={onReset} icon={<RotateCcw aria-hidden size={14} />}>
      기본값으로
    </Button>
  )
  const hint = changed ? `${copy} 기본값과 다르게 설정되었습니다.` : copy

  if (f.input === 'text' || f.input === 'number')
    return (
      <TextField
        label={f.label}
        type={f.input === 'number' ? 'number' : 'text'}
        min={f.minimum ?? undefined}
        mono={f.input === 'number'}
        className="max-w-[480px]"
        value={value as string}
        hint={hint}
        error={problem}
        trailing={reset}
        onChange={(e) => onChange(e.target.value)}
      />
    )

  if (f.input === 'long_text') {
    const text = value as string
    return (
      <TextField
        label={f.label}
        rows={4}
        maxLength={f.max_length ?? undefined}
        value={text}
        placeholder="비어 있음 · 메모 없이 판정합니다"
        hint={`${hint} ${text.length} / ${f.max_length ?? '-'}자`}
        error={problem}
        trailing={reset}
        onChange={(e) => onChange(e.target.value)}
      />
    )
  }

  if (f.input === 'text_list')
    return (
      <TextField
        label={f.label}
        value={value as string}
        hint={`${hint} 쉼표(,)로 나눠 입력합니다. 입력한 목록 전체가 기준으로 적용되며 기본값에 더해지지 않습니다.`}
        error={problem}
        trailing={reset}
        onChange={(e) => onChange(e.target.value)}
      />
    )

  const proofBase = sourceDir ? joinSubPath(sourceDir, companyFolder) : `자료 폴더 / ${companyFolder}`

  // 여러 값을 갖는 칸: 칸 이름 · 설명 · 되돌리기 줄 아래에 값마다 입력칸
  return (
    <div className="flex min-w-0 flex-col gap-2">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <FieldLabel>{f.label}</FieldLabel>
          <p className="mt-0.5 text-caption text-ink-3">{hint}</p>
          {problem && <p className="mt-0.5 text-caption font-semibold text-fail">{problem}</p>}
        </div>
        {reset}
      </div>
      {f.input === 'role_folders' && (
        <div className="inline-flex w-fit flex-wrap items-center gap-1.5 border border-rule bg-field px-2.5 py-1 text-caption text-ink-2">
          <span>기준 위치:</span>
          <code className="font-mono font-semibold text-ink">{sourceDir || '내 컴퓨터 설정 › 자료 폴더'}</code>
          {sourceDir && <span className="text-ink-3">(내 컴퓨터 설정 › 자료 폴더)</span>}
        </div>
      )}
      {f.input === 'proof_folders' && (
        <div className="inline-flex w-fit flex-wrap items-center gap-1.5 border border-rule bg-field px-2.5 py-1 text-caption text-ink-2">
          <span>기준 위치:</span>
          <code className="font-mono font-semibold text-ink">{proofBase}</code>
          <span className="text-ink-3">(자료 폴더 › 회사 자료 하위)</span>
        </div>
      )}
      {f.input === 'proof_folders' ? (
        <ProofRows field={f} rows={value as ProofRow[]} companyFolder={companyFolder} onChange={onChange} />
      ) : (
        <div className="grid grid-cols-2 gap-x-4 gap-y-3 border-l border-rule pl-4">
          {(f.choices ?? []).map((c) => {
            const map = value as Record<string, string>
            const isRole = f.input === 'role_folders'
            const baseLabel = isRole ? (ROLE_LABEL[c.value] ?? c.label) : c.label
            const label = isRole && c.value === 'company_records' ? `${baseLabel} (원본 증빙의 상위 폴더)` : baseLabel
            return (
              <TextField
                key={c.value}
                label={label}
                mono={isRole}
                prefix={isRole ? '자료 폴더 /' : undefined}
                value={map[c.value] ?? ''}
                hint={f.input === 'keyword_groups' ? '쉼표(,)로 나눠 입력합니다' : isRole ? ROLE_HINT[c.value] : undefined}
                onChange={(e) => onChange({ ...map, [c.value]: e.target.value })}
              />
            )
          })}
        </div>
      )}
    </div>
  )
}

/** 자료 폴더 → 역할 폴더 → 원본 증빙 폴더의 3단 포함 관계를 입력값에 맞춰 실시간으로 보여 준다 */
export function FolderHierarchyGuide({
  sourceDir,
  roleField,
  roleFolders,
  proofRows,
  onOpenLocal,
}: {
  sourceDir?: string
  roleField?: SettingField
  roleFolders: Record<string, string>
  proofRows: ProofRow[]
  onOpenLocal?: () => void
}) {
  const roles = roleField?.choices ?? []
  const rootLabel = sourceDir || '(자료 폴더 · 내 컴퓨터 설정에서 지정)'
  return (
    <div className="flex flex-col gap-2 border border-rule bg-field px-4 py-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <FieldLabel>폴더 연결 구조 · 내 컴퓨터 설정의 자료 폴더 기준</FieldLabel>
        {onOpenLocal && (
          <button type="button" onClick={onOpenLocal} className="text-caption font-semibold text-ink-2 underline underline-offset-2 hover:text-ink">
            내 컴퓨터 설정에서 자료 폴더 바꾸기
          </button>
        )}
      </div>
      <div className="overflow-x-auto font-mono text-caption leading-relaxed whitespace-pre text-ink">
        <div>
          <span className="font-semibold">{rootLabel}</span>
          <span className="ml-2 font-sans text-ink-3">[내 컴퓨터 설정 › 자료 폴더]</span>
        </div>
        {roles.map((c, idx) => {
          const isLast = idx === roles.length - 1
          const branch = isLast ? '└── ' : '├── '
          const childLead = isLast ? '    ' : '│   '
          const roleLabel = ROLE_LABEL[c.value] ?? c.label
          const folderName = roleFolders[c.value]?.trim() || '(비어 있음)'
          const showProofs = c.value === 'company_records' && proofRows.length > 0
          return (
            <div key={c.value}>
              <div>
                <span className="text-ink-3">{branch}</span>
                <span className="font-semibold text-ink">{folderName}</span>
                <span className="ml-2 font-sans text-ink-3">← 역할 폴더: {roleLabel}</span>
              </div>
              {showProofs &&
                proofRows.map((p, pi) => {
                  const pBranch = pi === proofRows.length - 1 ? '└── ' : '├── '
                  return (
                    <div key={pi}>
                      <span className="text-ink-3">
                        {childLead}
                        {pBranch}
                      </span>
                      <span className="font-semibold text-ink-2">{p.path.trim() || '(경로 입력)'}</span>
                      <span className="ml-2 font-sans text-ink-3">← 원본 증빙 폴더 ({p.kind || '종류 선택'})</span>
                    </div>
                  )
                })}
            </div>
          )
        })}
      </div>
    </div>
  )
}

/** 원본 증빙 폴더: 줄마다 폴더 경로 + 증빙 종류(선택 원). 줄을 더하고 뺄 수 있다 */
function ProofRows({ field, rows, companyFolder, onChange }: { field: SettingField; rows: ProofRow[]; companyFolder: string; onChange: (v: DraftValue) => void }) {
  const set = (i: number, row: ProofRow) => onChange(rows.map((r, j) => (j === i ? row : r)))
  const prefix = `자료 폴더 / ${companyFolder} /`
  return (
    <div className="flex flex-col gap-3 border-l border-rule pl-4">
      {rows.map((r, i) => (
        <div key={i} className="grid grid-cols-[minmax(0,1fr)_auto_auto] items-end gap-4">
          <TextField label="회사 자료 하위 폴더 경로" mono prefix={prefix} value={r.path} onChange={(e) => set(i, { ...r, path: e.target.value })} />
          <ChoiceGroup legend="증빙 종류" options={field.choices ?? []} value={r.kind} onChange={(kind) => set(i, { ...r, kind })} className="pb-2" />
          <Button onClick={() => onChange(rows.filter((_, j) => j !== i))} icon={<X aria-hidden size={14} />}>
            빼기
          </Button>
        </div>
      ))}
      <div>
        <Button onClick={() => onChange([...rows, { path: '', kind: field.choices?.[0]?.value ?? '' }])} icon={<Plus aria-hidden size={14} />}>
          폴더 추가
        </Button>
      </div>
    </div>
  )
}
