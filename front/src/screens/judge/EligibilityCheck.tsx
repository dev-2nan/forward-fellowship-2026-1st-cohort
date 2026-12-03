import { ArrowRight, RotateCw } from 'lucide-react'
import { useMemo, useState } from 'react'
import { analyzeAgain } from '../../app/again'
import { aiText } from '../../app/format'
import { cardsById, llmGaps, reportChecks } from '../../app/judgment'
import { go } from '../../app/route'
import { useJudgment } from '../../app/useJudgment'
import { BarNum, BarSep, StepBar, StepFrame, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { saveReview } from '../../data/back/api'
import type { JudgmentReport, QualitativeRating, Review, Verdict } from '../../data/back/types'
import { FinalDecisionDialog } from './FinalDecisionDialog'
import { EvaluationPanel, ReasonPanel, RequirementPanel, SummaryPanel } from './ItemPanel'
import { findSelected, firstKey, groupsFor, type Tab, tabItems } from './items'
import { JudgeLog } from './JudgeLog'
import { VerdictBanner } from './VerdictBanner'

type Props = {
  /** 3단계에서 분석을 시작한 기록. 없으면 예시 보고서 */
  recordId?: string
  /** 최종 판정을 저장했을 때(예시 보고서면 저장하지 않고 이 값만 넘긴다) */
  onSaved?: (review: Review) => void
  onNext?: () => void
  /** 다시 분석을 시작했을 때(새 기록 번호). 4단계 처리 중으로 간다 */
  onAgain?: (recordId: string) => void
}

/** 4단계 적합 판정. 분석 백엔드의 판정 보고서를 탭(결론 · 자격 요구 · 평가 항목 · 기타 요구)으로 나눠 근거와 출처를 보여 주고,
 *  사람이 최종 판정 · 이유 · 정성 평가를 정해 저장한다(POST /records/{id}/reviews). 자동 판정은 참고 의견이다. */
export function EligibilityCheck({ recordId, onSaved, onNext, onAgain }: Props) {
  const j = useJudgment(recordId)
  if (j.state !== 'ready')
    return (
      <StepFrame
        step="judge"
        footer={
          <StepBar
            summary={<p role="status">{j.state === 'loading' ? '판정 결과를 불러오는 중' : '판정 결과를 불러오지 못했습니다'}</p>}
            actions={
              j.state === 'error' ? (
                <>
                  <Button onClick={() => go('history')}>분석 기록으로</Button>
                  <Button variant="primary" onClick={j.reload} icon={<RotateCw aria-hidden size={15} />}>
                    다시 시도
                  </Button>
                </>
              ) : undefined
            }
          />
        }
      >
        <WorkArea layout="center">
          {j.state === 'loading' ? (
            <p className="text-body text-ink-3">판정 결과를 불러오는 중</p>
          ) : (
            <Callout
              kind="error"
              title="판정 결과를 불러오지 못했습니다"
              className="max-w-[640px]"
              action={
                <Button size="sm" onClick={j.reload} icon={<RotateCw aria-hidden size={14} />}>
                  다시 시도
                </Button>
              }
            >
              {j.message}
            </Callout>
          )}
        </WorkArea>
      </StepFrame>
    )
  // 보고서가 바뀌면(다른 기록) 고른 값과 입력을 처음부터 다시 잡는다
  return <Judge key={j.report.group_id} report={j.report} last={j.reviews.at(-1)} sample={j.sample} recordId={recordId} onSaved={onSaved} onNext={onNext} onAgain={onAgain} />
}

type JudgeProps = Props & { report: JudgmentReport; last?: Review; sample: boolean }

function Judge({ report, last, sample, recordId, onSaved, onNext, onAgain }: JudgeProps) {
  const [tab, setTab] = useState<Tab>('conclusion')
  const [selectedKey, setSelectedKey] = useState('summary')
  // 이미 저장한 검토가 있으면 그 값으로 시작한다(사람이 정한 값). 없으면 비워 둔다(자동 판정을 미리 골라 두지 않는다)
  const [final, setFinal] = useState<Verdict | undefined>(last?.final_verdict)
  const [reason, setReason] = useState(last?.reason ?? '')
  const [ratings, setRatings] = useState<Record<string, QualitativeRating>>(last?.ratings ?? {})
  const [decisionOpen, setDecisionOpen] = useState(false)
  const [errors, setErrors] = useState<{ verdict?: string; reason?: string }>({})
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState<string>()
  const [againError, setAgainError] = useState<string>()
  const [againing, setAgaining] = useState(false)
  const gaps = llmGaps(report)
  const checks = reportChecks(report)
  const ratedCount = Object.values(ratings).filter((r) => r.rating || r.memo?.trim()).length

  // 같은 공고 파일로 새 기록을 만들어 다시 분석한다(예시 보고서는 백엔드에 기록이 없어 못 한다)
  const again =
    recordId && !sample && onAgain
      ? async () => {
          setAgaining(true)
          setAgainError(undefined)
          try {
            onAgain(await analyzeAgain(recordId))
          } catch (e) {
            setAgainError(e instanceof Error ? e.message : String(e))
            setAgaining(false)
          }
        }
      : undefined
  const againButton = again && (
    <Button onClick={() => void again()} disabled={againing} icon={<RotateCw aria-hidden size={15} />}>
      {againing ? '다시 분석을 시작하는 중' : '다시 분석'}
    </Button>
  )
  const againBannerButton = again && (
    <Button size="sm" onClick={() => void again()} disabled={againing} icon={<RotateCw aria-hidden size={13} />}>
      {againing ? '시작하는 중' : '다시 분석'}
    </Button>
  )

  const cards = useMemo(() => cardsById(report), [report])
  const groups = groupsFor(report, tab, ratings)
  const selected = findSelected(report, selectedKey)

  const changeTab = (t: Tab) => {
    setTab(t)
    setSelectedKey(firstKey(groupsFor(report, t, ratings)))
  }

  const save = async () => {
    const next: typeof errors = {}
    if (!final) next.verdict = '최종 판정을 고르세요.'
    else if (final !== report.verdict && !reason.trim()) next.reason = `자동 판정(${report.verdict})과 다르게 골랐습니다. 이유를 적어 주세요.`
    setErrors(next)
    if (!final || next.reason) return
    const kept = Object.fromEntries(Object.entries(ratings).filter(([, r]) => r.rating || r.memo?.trim()))
    // 화면에는 검토 메모 칸이 없다. 명령줄(run review --memo)로 남긴 메모가 지워지지 않게 직전 검토의 메모를 그대로 싣는다
    const body = { final_verdict: final, reason: reason.trim(), ratings: kept, memo: last?.memo ?? '' }
    if (sample || !recordId) {
      // 예시 보고서는 백엔드에 기록이 없어 저장하지 않는다. 보고서 화면에 보이도록 값만 넘긴다
      onSaved?.({ reviewer: '예시', saved_at: new Date().toISOString(), automatic_verdict: report.verdict, ...body })
      onNext?.()
      return
    }
    setSaving(true)
    setSaveError(undefined)
    try {
      onSaved?.(await saveReview(recordId, body))
      onNext?.()
    } catch (e) {
      setSaveError(e instanceof Error ? e.message : String(e))
    } finally {
      setSaving(false)
    }
  }

  return (
    <StepFrame
      step="judge"
      footer={
        <StepBar
          summary={
            <p>
              자동 판정 {report.verdict}
              <BarSep />
              {last ? (
                <>
                  최종 판정 {last.final_verdict} · {last.reviewer}
                </>
              ) : (
                '최종 판정 전 · 저장할 때 고릅니다'
              )}
              {ratedCount > 0 && (
                <>
                  <BarSep />
                  정성 평가 <BarNum>{ratedCount}</BarNum>건
                </>
              )}
            </p>
          }
          actions={
            <>
              {last && onNext && (
                <Button onClick={onNext} trailingIcon={<ArrowRight aria-hidden size={16} />}>
                  보고서 보기
                </Button>
              )}
              <Button
                variant="primary"
                onClick={() => {
                  setErrors({})
                  setSaveError(undefined)
                  setDecisionOpen(true)
                }}
                trailingIcon={<ArrowRight aria-hidden size={16} />}
              >
                {last ? '최종 판정 수정 · 보고서로' : '최종 판정하고 보고서로'}
              </Button>
            </>
          }
        />
      }
    >
      {/* 목록과 근거 칸이 각자 스크롤하므로 작업 영역 자체는 스크롤하지 않는다. 맨 위 판정 띠는 두 칸에 걸친다 */}
      <WorkArea layout="split" scroll={false} className="grid-rows-[auto_minmax(0,1fr)]">
        <VerdictBanner report={report} last={last} again={againBannerButton} />
        <div className="flex min-h-0 min-w-0 flex-col gap-3">
          {sample && (
            <Callout kind="note" title="예시 보고서입니다">
              분석한 기록이 없어 예시 공고의 보고서를 보여 줍니다(회사 쪽 값은 예시). 최종 판정은 저장되지 않고 5단계 보고서에만 보입니다.
            </Callout>
          )}
          {/* 최종 판정을 고르는 곳이 여기이므로, 판정 근거가 빈약할 수 있다는 백엔드 경고를 5단계까지 미루지 않고 맨 위에 둔다 */}
          {!sample && checks.noCompany && (
            <Callout kind="error" title="회사 자료 없이 나온 판정입니다" action={againButton}>
              회사 자료 기초 정리를 한 번도 하지 않은 상태에서 분석했습니다. 회사 자료와 비교하지 못했으므로 이 판정은 쓰지 마세요. 설정의 "준비 확인"에서 기초 정리를 마친 뒤 다시 분석하세요.
            </Callout>
          )}
          {checks.warnings.length > 0 && (
            <Callout kind="error" title={`판정 전에 확인할 것 ${checks.warnings.length}건`}>
              <ul className="flex flex-col gap-0.5">
                {checks.warnings.map((w, i) => (
                  <li key={i}>· {w}</li>
                ))}
              </ul>
            </Callout>
          )}
          {checks.notes.length > 0 && (
            <Callout kind="note" title="회사 자료를 분석 직전에 다시 정리했습니다">
              {checks.notes.join(' ')}
            </Callout>
          )}
          {gaps.count > 0 && (
            <Callout kind="error" title={`판정이 불완전합니다 · AI 판정 ${gaps.count}건을 하지 못했습니다`} action={againButton}>
              {gaps.pending.length > 0 && `실행하지 못함 ${gaps.pending.length}건(로그인 만료 등): ${aiText(gaps.pending.slice(0, 3).join(', '))}${gaps.pending.length > 3 ? ' …' : ''}. `}
              {gaps.refused.length > 0 && `거절됨 ${gaps.refused.length}건: ${aiText(gaps.refused.slice(0, 3).join(', '))}${gaps.refused.length > 3 ? ' …' : ''}. `}
              이 부분은 AI 없이 정해졌습니다. 설정에서 Claude 로그인을 확인한 뒤 다시 분석해 주세요.
            </Callout>
          )}
          {againError && (
            <Callout kind="error" title="요청을 처리하지 못했습니다">
              {againError}
            </Callout>
          )}
          <JudgeLog tabs={tabItems(report)} tab={tab} onTab={changeTab} groups={groups} selectedKey={selectedKey} onSelect={setSelectedKey} numbered={tab !== 'conclusion'} />
        </div>
        {selected.kind === 'requirement' ? (
          <RequirementPanel report={report} item={selected.item} cards={cards} />
        ) : selected.kind === 'evaluation' ? (
          <EvaluationPanel
            item={selected.item}
            cards={cards}
            rating={ratings[selected.item.number]}
            onRating={(r) => setRatings((prev) => ({ ...prev, [selected.item.number]: r }))}
            saving={saving}
          />
        ) : selected.kind === 'reason' ? (
          <ReasonPanel report={report} item={selected.item} group={selected.group} n={selected.n} />
        ) : (
          <SummaryPanel report={report} />
        )}
      </WorkArea>
      <FinalDecisionDialog
        open={decisionOpen}
        onClose={() => setDecisionOpen(false)}
        automatic={report.verdict}
        value={final}
        reason={reason}
        onChange={(v) => {
          setFinal(v)
          setErrors({})
        }}
        onReason={(nextReason) => {
          setReason(nextReason)
          if (errors.reason) setErrors((prev) => ({ ...prev, reason: undefined }))
        }}
        onSave={() => void save()}
        saving={saving}
        sample={sample}
        errors={errors}
        saveError={saveError}
        ratedCount={ratedCount}
      />
    </StepFrame>
  )
}
