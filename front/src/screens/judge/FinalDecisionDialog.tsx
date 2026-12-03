import { ArrowRight, LoaderCircle } from 'lucide-react'
import { useId } from 'react'
import { VERDICT_MARK, VERDICTS } from '../../app/judgment'
import { StepBar } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { ChoiceGroup } from '../../components/ui/ChoiceGroup'
import { Dialog } from '../../components/ui/Dialog'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { TextField } from '../../components/ui/TextField'
import type { Verdict } from '../../data/back/types'

type Props = {
  open: boolean
  onClose: () => void
  automatic: Verdict
  /** 사람이 고른 최종 판정. 처음에는 비어 있다(자동 판정을 미리 골라 두지 않는다: 사람이 직접 정한 기록이 되게) */
  value?: Verdict
  reason: string
  onChange: (v: Verdict) => void
  onReason: (reason: string) => void
  onSave: () => void
  saving?: boolean
  sample?: boolean
  /** 저장을 눌렀는데 빠진 것이 있을 때만 보인다 */
  errors?: { verdict?: string; reason?: string }
  /** 저장 API 오류 */
  saveError?: string
  /** 함께 저장될 정성 평가 건수 */
  ratedCount?: number
}

/** 4단계 최종 판정 팝업: 자동 판정(참고 의견) · 사람의 최종 판정 · 이유 · 저장.
 *  하단 공통 푸터를 얇게 유지하기 위해 "저장하고 보고서로"를 누를 때 팝업으로 연다.
 *  자동 판정과 다르게 고르면 이유가 꼭 있어야 한다(백엔드도 400으로 거절). 저장하면 5단계 보고서로 넘어간다. */
export function FinalDecisionDialog({
  open,
  onClose,
  automatic,
  value,
  reason,
  onChange,
  onReason,
  onSave,
  saving = false,
  sample = false,
  errors = {},
  saveError,
  ratedCount = 0,
}: Props) {
  const formId = useId()
  const differs = value !== undefined && value !== automatic
  const auto = VERDICT_MARK[automatic]

  return (
    <Dialog
      open={open}
      onClose={() => {
        if (!saving) onClose()
      }}
      size="compact"
      title="최종 판정 저장"
      description="자동 판정은 참고 의견입니다. 최종 판정을 고르고 보고서로 넘어갑니다."
      footer={
        <StepBar
          summary={
            <p role="status">
              {saving ? (
                '최종 판정을 저장하는 중'
              ) : sample ? (
                '예시 보고서는 저장하지 않고 5단계 보고서에만 보입니다'
              ) : differs ? (
                '자동 판정과 다르게 골랐습니다 · 이유 필수'
              ) : value ? (
                <>
                  선택한 최종 판정 <strong className="font-semibold text-ink">{value}</strong>
                  {ratedCount > 0 ? ` · 정성 평가 ${ratedCount}건 함께 저장` : ''}
                </>
              ) : ratedCount > 0 ? (
                `최종 판정을 선택해 주세요 · 정성 평가 ${ratedCount}건도 함께 저장됩니다`
              ) : (
                '최종 판정을 선택해 주세요'
              )}
            </p>
          }
          actions={
            <>
              <Button onClick={onClose} disabled={saving}>
                취소
              </Button>
              <Button
                type="submit"
                form={formId}
                variant="primary"
                disabled={saving}
                trailingIcon={saving ? <LoaderCircle aria-hidden size={16} className="animate-spin" /> : <ArrowRight aria-hidden size={16} />}
              >
                {saving ? '저장하는 중' : '저장하고 보고서로'}
              </Button>
            </>
          }
        />
      }
    >
      <form
        id={formId}
        onSubmit={(e) => {
          e.preventDefault()
          onSave()
        }}
        className="flex flex-col gap-3 p-5"
      >
        {saveError && (
          <Callout kind="error" title="요청을 처리하지 못했습니다">
            {saveError}
          </Callout>
        )}
        <div className="divide-y divide-rule border border-rule bg-sheet">
          <div className="flex items-center justify-between gap-3 bg-field px-4 py-2.5">
            <div className="flex items-center gap-2.5">
              <FieldLabel inline>자동 판정 · 참고 의견</FieldLabel>
              <StatusBadge tone={auto.tone} icon={auto.icon} label={automatic} />
            </div>
            {sample && <span className="text-caption text-ink-3">예시 보고서</span>}
          </div>
          <div className="flex flex-col gap-2 px-4 pt-4 pb-3">
            <ChoiceGroup legend="최종 판정" options={VERDICTS.map((v) => ({ value: v, label: v }))} value={value} onChange={onChange} error={errors.verdict} reserveError disabled={saving} />
            <TextField
              className="w-full"
              label={differs ? '이유 · 자동 판정과 달라 꼭 적습니다' : '이유'}
              placeholder={differs ? '왜 다르게 정했는지 적어 주세요' : '자동 판정과 다르게 고르면 꼭 적습니다'}
              value={reason}
              onChange={(e) => onReason(e.target.value)}
              error={errors.reason}
              reserveError
              disabled={saving}
            />
          </div>
        </div>
      </form>
    </Dialog>
  )
}
