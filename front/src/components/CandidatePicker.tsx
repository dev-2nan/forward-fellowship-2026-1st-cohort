import { RotateCcw, UserCheck } from 'lucide-react'
import { useId, useState } from 'react'
import type { Approval, ValueConflict } from '../data/types'
import { Button } from './ui/Button'
import { FieldLabel } from './ui/FieldLabel'
import { NumText } from './ui/NumText'
import { SourceChip } from './ui/SourceChip'
import { TextField } from './ui/TextField'

const MANUAL = 'manual'

type Props = {
  conflict: ValueConflict
  /** 승인하는 사람. 승인 기록에 남는다 */
  approver: string
  /** 승인 시각을 만드는 함수. 시안과 테스트에서 고정 값을 넣을 수 있게 밖에서 받는다 */
  now?: () => string
  onApprove?: (approval: Approval | undefined) => void
}

function stamp() {
  const d = new Date()
  const p = (n: number) => String(n).padStart(2, '0')
  return `${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

/** 자료끼리 값이 다를 때 사람이 값을 고르는 자리.
 *  권장 후보(규칙이 있을 때만) · 그 외 후보 · 직접 입력을 각 출처와 함께 보여 주고, 승인 기록을 남긴다.
 *  에이전트의 판정을 사람이 확정하는 것이 아니다. 승인한 값으로 에이전트가 다시 판정한다. */
export function CandidatePicker({ conflict, approver, now = stamp, onApprove }: Props) {
  const name = useId()
  const [approval, setApproval] = useState<Approval | undefined>(conflict.approval)
  const [chosen, setChosen] = useState<string>(conflict.recommendedId ?? '')
  const [manualValue, setManualValue] = useState('')
  const [manualReason, setManualReason] = useState('')
  const [tried, setTried] = useState(false)

  const update = (next: Approval | undefined) => {
    setApproval(next)
    onApprove?.(next)
  }

  if (approval) {
    const picked = conflict.candidates.find((c) => c.id === approval.candidateId)
    return (
      <div className="border border-rule bg-field px-3 py-2.5" role="group" aria-label={`${conflict.field} 승인 기록`}>
        <FieldLabel className="flex items-center gap-1.5">
          <UserCheck aria-hidden size={14} strokeWidth={2} />
          승인한 값 · {conflict.field}
        </FieldLabel>
        <div className="mt-1 text-title font-semibold text-ink">
          <NumText text={approval.value} />
        </div>
        <div className="mt-0.5 text-caption text-ink-2">
          {approval.by} · <span className="font-mono">{approval.at}</span> ·{' '}
          {picked ? (approval.candidateId === conflict.recommendedId ? '권장 후보' : '그 외 후보') : '직접 입력'}
        </div>
        {approval.reason && <p className="mt-1 text-body-sm text-ink">사유: {approval.reason}</p>}
        <div className="mt-1.5">
          <SourceChip source={picked?.source} />
        </div>
        <p className="mt-2 text-caption text-ink-3">승인한 값으로 에이전트가 이 요건을 다시 판정합니다.</p>
        <Button className="mt-2" icon={<RotateCcw aria-hidden size={14} />} onClick={() => update(undefined)}>
          승인 취소
        </Button>
      </div>
    )
  }

  const manualMissing = chosen === MANUAL && (!manualValue.trim() || !manualReason.trim())
  const approve = () => {
    setTried(true)
    if (!chosen || manualMissing) return
    if (chosen === MANUAL) {
      update({ value: manualValue.trim(), reason: manualReason.trim(), by: approver, at: now() })
      return
    }
    const c = conflict.candidates.find((x) => x.id === chosen)!
    update({ value: c.value, candidateId: c.id, by: approver, at: now() })
  }

  // 권장 후보를 맨 위에 둔다
  const ordered = [...conflict.candidates].sort((a, b) => Number(b.id === conflict.recommendedId) - Number(a.id === conflict.recommendedId))

  // 고른 후보는 판정 기록의 선택한 줄과 같은 모양(주황 바림 + 1px 안쪽 주황 윤곽)
  const row = (on: boolean) =>
    `flex cursor-pointer gap-2.5 border-b border-rule px-3 py-2 last:border-b-0 transition-colors ${
      on ? 'bg-track-soft ring-1 ring-inset ring-track' : 'hover:bg-field'
    }`

  return (
    <fieldset className="relative min-w-0 border border-rule bg-sheet">
      <legend className="sr-only">{conflict.field} 값 고르기</legend>
      <div className="border-b border-rule bg-field px-3 py-2">
        <FieldLabel>값 고르기 · {conflict.field}</FieldLabel>
        <p className="mt-0.5 text-caption text-ink-2">{conflict.rule}</p>
      </div>

      {ordered.map((c) => {
        const on = chosen === c.id
        const recommended = c.id === conflict.recommendedId
        return (
          <label key={c.id} className={row(on)}>
            <input
              type="radio"
              name={name}
              value={c.id}
              checked={on}
              onChange={() => setChosen(c.id)}
              className="mt-1 size-3.5 shrink-0 accent-ink"
            />
            <span className="flex min-w-0 flex-col gap-0.5">
              <span className="flex flex-wrap items-center gap-x-2 gap-y-0.5">
                <span className="font-mono text-body font-semibold text-ink">{c.value}</span>
                {recommended && (
                  <span className="inline-flex h-5 items-center rounded-xs border border-ink-3 px-1.5 text-label font-semibold text-ink-2">
                    권장
                  </span>
                )}
              </span>
              <span className="text-caption text-ink-2">{c.note}</span>
              <span className="mt-1 block min-w-0 overflow-hidden">
                <SourceChip source={c.source} />
              </span>
            </span>
          </label>
        )
      })}

      <div className={row(chosen === MANUAL)}>
        <input
          id={`${name}-manual`}
          type="radio"
          name={name}
          value={MANUAL}
          checked={chosen === MANUAL}
          onChange={() => setChosen(MANUAL)}
          className="mt-1 size-3.5 shrink-0 accent-ink"
        />
        <div className="flex min-w-0 flex-1 flex-col gap-2">
          <label htmlFor={`${name}-manual`} className="cursor-pointer text-body font-semibold text-ink">
            직접 입력
            <span className="ml-1.5 text-caption font-normal text-ink-3">출처가 없으므로 사유를 남깁니다</span>
          </label>
          {chosen === MANUAL && (
            <>
              <TextField
                label="값"
                mono
                value={manualValue}
                onChange={(e) => setManualValue(e.target.value)}
                error={tried && !manualValue.trim() ? '값을 입력하세요.' : undefined}
              />
              <TextField
                label="사유"
                placeholder="예: 발주처에 전화로 확인"
                value={manualReason}
                onChange={(e) => setManualReason(e.target.value)}
                error={tried && !manualReason.trim() ? '사유를 입력하세요. 출처 대신 기록됩니다.' : undefined}
              />
            </>
          )}
        </div>
      </div>

      <div className="flex items-center gap-3 border-t border-rule px-3 py-2">
        <Button onClick={approve} icon={<UserCheck aria-hidden size={15} />}>
          이 값으로 승인
        </Button>
        {tried && !chosen && <span className="text-caption font-semibold text-fail">후보를 하나 고르세요.</span>}
      </div>
    </fieldset>
  )
}
