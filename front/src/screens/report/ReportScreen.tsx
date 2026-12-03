import { ArrowLeft, CircleMinus, Printer, RotateCw } from 'lucide-react'
import { aiText, dateTime, took } from '../../app/format'
import { isTopicReason, llmGaps, reportChecks, TOPIC_MARK, VERDICT_MARK } from '../../app/judgment'
import { go } from '../../app/route'
import { useJudgment } from '../../app/useJudgment'
import { BarSep, StepBar, StepFrame, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { VerdictSummary } from '../../components/VerdictSummary'
import type { JudgmentReport, Review } from '../../data/back/types'
import { EvaluationSection, QualificationTable, Section, SubmitSection, UsefulSection } from './ReportSections'

type Props = {
  /** 3단계에서 분석을 시작한 기록. 없으면 예시 보고서 */
  recordId?: string
  /** 4단계에서 방금 저장한 검토(예시 보고서는 백엔드에 저장하지 않아 이것만 있다) */
  review?: Review
  onBack?: () => void
}

const KEY_STATUS = new Set(['미충족', '확인 필요', '충족·미증명'])

/** 5단계 참여 판단 보고서. 화면 = 인쇄 순서: 1 판정 → 2 자격에서 걸린 것 → 3 평가 예상 → 4 제출 준비 → 5 활용 정보 → 6 확인할 것.
 *  자동 판정은 참고 의견이고, 최종 판정은 4단계에서 사람이 저장한 값이다. PDF는 이 화면을 인쇄해 만든다(백엔드는 파일로 내보내지 않음). */
export function ReportScreen({ recordId, review, onBack }: Props) {
  const j = useJudgment(recordId)
  if (j.state !== 'ready')
    return (
      <StepFrame
        step="result"
        footer={
          <StepBar
            summary={<p role="status">{j.state === 'loading' ? '보고서를 불러오는 중' : '보고서를 불러오지 못했습니다'}</p>}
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
            <p className="text-body text-ink-3">보고서를 불러오는 중</p>
          ) : (
            <Callout
              kind="error"
              title="보고서를 불러오지 못했습니다"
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
  // 방금 저장한 값이 백엔드의 마지막 검토보다 앞선다(예시 보고서는 백엔드에 없다)
  const final = review ?? j.reviews.at(-1)
  return <Report report={j.report} final={final} sample={j.sample} onBack={onBack} />
}

function Report({ report, final, sample, onBack }: { report: JudgmentReport; final?: Review; sample: boolean; onBack?: () => void }) {
  const auto = VERDICT_MARK[report.verdict]
  const qual = report.requirements.filter((x) => x.kind === '자격')
  const key = qual.filter((x) => KEY_STATUS.has(x.status))
  // 제출 준비는 자격 요구만이 아니라 요구 전체에서 모은다(백엔드 보고서 report_text.py 와 같다)
  const submit = report.requirements.filter((x) => x.status === '제출 준비')
  const count = (s: string) => key.filter((x) => x.status === s).length
  // 6 확인할 것: 백엔드가 남긴 문제 · 기초 정리 갱신, 그리고 LLM 을 부르지 못했거나 거절된 작업(그 부분은 LLM 없이 정해짐)
  const gaps = llmGaps(report)
  const found = reportChecks(report)
  const checks = [
    ...(found.noCompany && !sample ? ['회사 자료 기초 정리 없이 분석됨: 회사 자료와 비교하지 못한 판정이므로 쓰지 마세요'] : []),
    ...found.warnings,
    ...found.notes,
    ...gaps.pending.map((x) => `AI 판정을 하지 못함(로그인 만료 등): ${aiText(x)}`),
    ...gaps.refused.map((x) => `AI가 거절함: ${aiText(x)}`),
  ]
  const topicInReasons = report.verdict_reasons.some(isTopicReason)

  return (
    <StepFrame
      step="result"
      footer={
        <StepBar
          summary={
            <p>
              자동 판정 {report.verdict}
              <BarSep />
              최종 판정 {final ? `${final.final_verdict} · ${final.reviewer}` : '최종 판정 전'}
            </p>
          }
          actions={
            <>
              <Button onClick={onBack} icon={<ArrowLeft aria-hidden size={16} />}>
                판정 근거로
              </Button>
              <Button
                variant="primary"
                title="인쇄 창에서 'PDF로 저장'을 선택해 주세요"
                onClick={() => window.print()}
                icon={<Printer aria-hidden size={17} />}
              >
                인쇄 · PDF 저장
              </Button>
            </>
          }
        />
      }
    >
      <WorkArea layout="page" className="[scrollbar-gutter:stable] print:block print:overflow-visible print:p-0">
        <div className="flex w-full max-w-[960px] flex-col gap-3 print:block print:max-w-none print:space-y-3">
          {sample && (
            <Callout kind="note" title="예시 보고서입니다" className="print:hidden">
              분석한 기록이 없어 예시 공고의 보고서를 보여 줍니다(회사 쪽 값은 예시).
            </Callout>
          )}
          <section aria-label="보고서 머리" className="border border-rule bg-sheet px-5 py-3 print:break-inside-avoid">
            <FieldLabel>참여 판단 보고서</FieldLabel>
            <h1 className="text-headline font-bold text-ink">{report.group_name}</h1>
            <div className="mt-2 flex flex-wrap items-center gap-x-5 gap-y-2">
              <span className="flex items-center gap-2 text-body-sm text-ink-2">
                자동 판정 <StatusBadge tone={auto.tone} icon={auto.icon} label={report.verdict} />
              </span>
              <span className="flex items-center gap-2 text-body-sm text-ink-2">
                최종 판정{' '}
                {final ? (
                  <StatusBadge tone={VERDICT_MARK[final.final_verdict].tone} icon={VERDICT_MARK[final.final_verdict].icon} label={final.final_verdict} />
                ) : (
                  <StatusBadge tone="missing" icon={CircleMinus} label="최종 판정 전" />
                )}
              </span>
              <span className="text-caption text-ink-3">
                분석 <span className="font-mono">{dateTime(report.created_at)}</span>
                {final && (
                  <>
                    {' · '}검토 {final.reviewer} <span className="font-mono">{dateTime(final.saved_at)}</span>
                  </>
                )}
              </span>
            </div>
            {final?.reason && <p className="mt-2 text-body-sm text-ink">최종 판정 이유: {final.reason}</p>}
          </section>

          <Section no={1} title="판정" sub={`자동 판정은 참고 의견입니다 · 이유 ${report.verdict_reasons.length}개`}>
            {!topicInReasons && report.topic?.fit && (
              <p className="mb-2 flex flex-wrap items-center gap-2 text-body-sm text-ink">
                사업 영역 <StatusBadge tone={TOPIC_MARK[report.topic.fit].tone} icon={TOPIC_MARK[report.topic.fit].icon} label={report.topic.fit} size="sm" /> {report.topic.reason ? aiText(report.topic.reason) : ''}
              </p>
            )}
            <VerdictSummary report={report} maxSources={1} />
            {report.judgment_memo && (
              <p className="mt-2 border border-rule bg-field px-3 py-2 text-body-sm text-ink">
                <span className="text-ink-2">AI가 참고한 판단 기준 메모(팀 설정): </span>
                {report.judgment_memo}
              </p>
            )}
          </Section>
          <Section no={2} title="자격에서 걸린 것" sub={`미충족 ${count('미충족')} · 확인 필요 ${count('확인 필요')} · 충족·미증명 ${count('충족·미증명')}`}>
            <QualificationTable items={key} />
          </Section>
          <Section no={3} title="평가 예상" sub={report.quantitative_max ? `정량 ${report.quantitative_expected ?? 0} / ${report.quantitative_max}점` : undefined}>
            <EvaluationSection report={report} ratings={final?.ratings ?? {}} />
          </Section>
          <Section no={4} title="제출 준비" sub={`${submit.length}개`}>
            <SubmitSection items={submit} />
          </Section>
          <Section no={5} title="활용 정보" sub={`이 공고에 쓸 회사 자료 (${Object.keys(report.useful ?? {}).length}개 분류)`}>
            <UsefulSection useful={report.useful ?? {}} />
          </Section>
          <Section no={6} title="확인할 것">
            {checks.length > 0 ? (
              <ul className="flex flex-col gap-1">
                {checks.map((p, i) => (
                  <li key={i} className="text-body-sm text-ink print:break-inside-avoid">
                    · {p}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-body-sm text-ink-3">분석 과정에서 확인된 문제가 없습니다.</p>
            )}
            <p className="mt-2 text-caption text-ink-3">
              분석 일시 <span className="font-mono">{dateTime(report.created_at)}</span>
              {report.timing?.seconds != null && (
                <>
                  {' · '}소요 시간 <span className="font-mono">{took(report.timing.seconds)}</span>
                </>
              )}
              {report.environment_built_at && (
                <>
                  {' · '}회사 자료 기준일 <span className="font-mono">{dateTime(report.environment_built_at)}</span>
                </>
              )}
            </p>
          </Section>
        </div>
      </WorkArea>
    </StepFrame>
  )
}
