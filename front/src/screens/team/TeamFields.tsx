import { Plus, RotateCcw, X } from 'lucide-react'
import { Button } from '../../components/ui/Button'
import { ChoiceGroup } from '../../components/ui/ChoiceGroup'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { TextField } from '../../components/ui/TextField'
import type { SettingField } from '../../data/back/types'
import { type DraftValue, isChanged, type ProofRow, TEAM_COPY } from './team'

type Props = {
  field: SettingField
  value: DraftValue
  onChange: (value: DraftValue) => void
  /** 기본값으로 되돌리기 */
  onReset: () => void
  /** 백엔드 확인(POST /settings/check)이 이 칸에 준 문구 */
  problem?: string
}

/** 팀 설정 한 칸. 입력 종류(백엔드 fields 의 input)마다 TextField · ChoiceGroup 으로 그린다.
 *  글자 하나짜리 칸은 TextField 하나, 역할 · 묶음 · 증빙처럼 여러 값을 갖는 칸은 칸 이름 아래에 TextField 를 쌓는다. */
export function TeamField({ field: f, value, onChange, onReset, problem }: Props) {
  const changed = isChanged(f, value)
  const copy = TEAM_COPY[f.key] ?? f.description
  const reset = changed && (
    <Button onClick={onReset} icon={<RotateCcw aria-hidden size={14} />}>
      기본값으로
    </Button>
  )
  const hint = changed ? `${copy} 기본값에서 바뀜.` : copy

  if (f.input === 'text' || f.input === 'number')
    return (
      <TextField
        label={f.label}
        type={f.input === 'number' ? 'number' : 'text'}
        min={f.minimum ?? undefined}
        mono={f.input === 'number'}
        className={f.input === 'number' ? 'max-w-[320px]' : 'max-w-[480px]'}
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
        placeholder="비어 있음 · 메모 없이 판정해요"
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
        hint={`${hint} 쉼표(,)로 나눠 적어요. 적은 목록 전체가 기준이 돼요(기본값에 더해지지 않음).`}
        error={problem}
        trailing={reset}
        onChange={(e) => onChange(e.target.value)}
      />
    )

  // 여러 값을 갖는 칸: 칸 이름 · 설명 · 되돌리기 줄 아래에 값마다 입력칸
  return (
    <div className="flex min-w-0 flex-col gap-2">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <FieldLabel>{f.label}</FieldLabel>
          <p className="mt-0.5 text-caption text-ink-3">{hint}</p>
          {problem && f.input !== 'role_folders' && <p className="mt-0.5 text-caption text-ink-2">{problem}</p>}
        </div>
        {reset}
      </div>
      {f.input === 'proof_folders' ? (
        <ProofRows field={f} rows={value as ProofRow[]} onChange={onChange} />
      ) : (
        <div className="grid grid-cols-2 gap-x-4 gap-y-3 border-l-2 border-rule pl-4">
          {(f.choices ?? []).map((c) => {
            const map = value as Record<string, string>
            // 역할 폴더가 자료 폴더 안에 없다는 확인 문구는 오류가 아니라 알림이다(있는 자료로 정리함). 그 역할 칸 아래에만 적는다
            const missing = f.input === 'role_folders' && problem?.includes(c.label)
            return (
              <TextField
                key={c.value}
                label={c.label}
                mono={f.input === 'role_folders'}
                value={map[c.value] ?? ''}
                hint={f.input === 'keyword_groups' ? '쉼표(,)로 나눠 적어요' : missing ? '이 컴퓨터의 자료 폴더에 아직 없어요. 오류는 아니고, 있는 자료로 정리해요.' : undefined}
                onChange={(e) => onChange({ ...map, [c.value]: e.target.value })}
              />
            )
          })}
        </div>
      )}
    </div>
  )
}

/** 원본 증빙 폴더: 줄마다 폴더 경로 + 증빙 종류(선택 원). 줄을 더하고 뺄 수 있다 */
function ProofRows({ field, rows, onChange }: { field: SettingField; rows: ProofRow[]; onChange: (v: DraftValue) => void }) {
  const set = (i: number, row: ProofRow) => onChange(rows.map((r, j) => (j === i ? row : r)))
  return (
    <div className="flex flex-col gap-3 border-l-2 border-rule pl-4">
      {rows.map((r, i) => (
        <div key={i} className="grid grid-cols-[minmax(0,1fr)_auto_auto] items-end gap-4">
          <TextField label="회사 자료 안의 폴더" mono value={r.path} onChange={(e) => set(i, { ...r, path: e.target.value })} />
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
