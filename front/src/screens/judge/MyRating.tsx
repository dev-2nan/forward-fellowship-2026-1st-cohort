import { ChoiceGroup } from '../../components/ui/ChoiceGroup'
import { TextField } from '../../components/ui/TextField'
import type { QualitativeRating } from '../../data/back/types'

type Props = {
  value?: QualitativeRating
  onChange: (value: QualitativeRating) => void
  disabled?: boolean
}

const LEVELS = (['상', '중', '하'] as const).map((v) => ({ value: v, label: v }))

/** 정성 평가 항목 하나에 대한 사람의 판단(상 · 중 · 하와 메모). 4단계 근거 칸에서 강점 · 부족한 점을 읽은 그 자리에서 매기고,
 *  최종 판정을 저장할 때 함께 저장된다(review.ratings). 비워 둬도 된다. */
export function MyRating({ value = {}, onChange, disabled = false }: Props) {
  return (
    <div className="flex flex-wrap items-start gap-x-6 gap-y-2">
      <ChoiceGroup legend="내 평가" options={LEVELS} value={value.rating ?? undefined} onChange={(rating) => onChange({ ...value, rating })} disabled={disabled} />
      <TextField
        className="min-w-[280px] flex-1"
        label="메모"
        placeholder="예: 부족한 점을 협력사 인력으로 보완할 수 있는지"
        value={value.memo ?? ''}
        onChange={(e) => onChange({ ...value, memo: e.target.value })}
        disabled={disabled}
      />
    </div>
  )
}
