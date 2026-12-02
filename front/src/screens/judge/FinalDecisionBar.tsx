import { ArrowRight, LoaderCircle } from 'lucide-react'
import { VERDICT_MARK, VERDICTS } from '../../app/judgment'
import { StepBar } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { ChoiceGroup } from '../../components/ui/ChoiceGroup'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { TextField } from '../../components/ui/TextField'
import type { Verdict } from '../../data/back/types'

type Props = {
  automatic: Verdict
  /** 사람이 고른 최종 판정. 처음에는 비어 있다(자동 판정을 미리 골라 두지 않는다: 사람이 직접 정한 기록이 되게) */
  value?: Verdict
  reason: string
  onChange: (v: Verdict) => void
  onReason: (reason: string) => void
  onSave: () => void
  saving?: boolean
  /** 저장을 눌렀는데 빠진 것이 있을 때만 보인다 */
  errors?: { verdict?: string; reason?: string }
}

/** 4단계 맨 아래: 자동 판정(참고 의견) · 사람의 최종 판정 · 이유 · 저장.
 *  자동 판정과 다르게 고르면 이유가 꼭 있어야 한다(백엔드도 400으로 거절). 저장하면 5단계 보고서로 넘어간다. */
export function FinalDecisionBar({ automatic, value, reason, onChange, onReason, onSave, saving = false, errors = {} }: Props) {
  const differs = value !== undefined && value !== automatic
  const auto = VERDICT_MARK[automatic]
  return (
    <StepBar
      summary={
        <div className="flex flex-wrap items-start gap-x-6 gap-y-2">
          <div>
            <FieldLabel>자동 판정 · 참고 의견</FieldLabel>
            <div className="mt-1">
              <StatusBadge tone={auto.tone} icon={auto.icon} label={automatic} />
            </div>
          </div>
          <ChoiceGroup legend="최종 판정" options={VERDICTS.map((v) => ({ value: v, label: v }))} value={value} onChange={onChange} error={errors.verdict} disabled={saving} />
          <TextField
            className="w-[360px]"
            label={differs ? '이유 · 자동 판정과 달라 꼭 적습니다' : '이유'}
            placeholder={differs ? '왜 다르게 정했는지' : '자동 판정과 다르게 고르면 꼭 적습니다'}
            value={reason}
            onChange={(e) => onReason(e.target.value)}
            error={errors.reason}
            disabled={saving}
          />
        </div>
      }
      actions={
        <Button
          variant="primary"
          onClick={onSave}
          disabled={saving}
          trailingIcon={saving ? <LoaderCircle aria-hidden size={17} className="animate-spin" /> : <ArrowRight aria-hidden size={17} />}
        >
          저장하고 보고서로
        </Button>
      }
    />
  )
}
