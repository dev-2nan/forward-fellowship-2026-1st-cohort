import { ArrowRight } from 'lucide-react'
import { BarNum, BarSep, StepBar } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { JUDGED_AT } from '../../data/mock/notice'
import type { Requirement } from '../../data/types'

type Props = { items: Requirement[]; onNext?: () => void }

/** 4단계 맨 아래 고정. 에이전트 판정 요약과 다음 단계(참여 판단 보고서). */
export function DecisionBar({ items, onNext }: Props) {
  const n = (v: Requirement['verdict']) => items.filter((r) => r.verdict === v).length
  return (
    <StepBar
      summary={
        <p>
          에이전트 판정 <span className="font-mono text-ink-3">{JUDGED_AT}</span>
          <BarSep />
          요건 <BarNum>{items.length}</BarNum>건 중 부적합 <BarNum>{n('fail')}</BarNum> · 자료 없음 <BarNum>{n('missing')}</BarNum> · 확인 필요{' '}
          <BarNum>{n('check')}</BarNum>
        </p>
      }
      actions={
        <Button variant="primary" onClick={onNext} trailingIcon={<ArrowRight aria-hidden size={17} />}>
          참여 판단 보고서로
        </Button>
      }
    />
  )
}
