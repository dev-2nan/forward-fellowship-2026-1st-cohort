import { ArrowLeft, Download } from 'lucide-react'
import { type ReactNode, useState } from 'react'
import { BarNum, BarSep, StepBar, StepFrame, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { SourceChip } from '../../components/ui/SourceChip'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { Tabs } from '../../components/ui/Tabs'
import { JUDGED_AT, notice, requirements } from '../../data/mock/notice'
import { docItems, pastFeedback, pastItems, valueItems } from '../../data/mock/report'
import { VERDICT_LABEL, type Verdict } from '../../data/types'
import { type Approvals, approvalOf } from './approval'
import { DocRows, Panel, PastRows, ValueRows } from './ReportRows'

type Props = { approvals?: Approvals; onBack?: () => void }

type TabKey = 'verified' | 'unverified' | 'past' | 'docs'
const TAB_LABEL: Record<TabKey, string> = { verified: '검증', unverified: '비검증', past: '지난 제안서', docs: '필수서류' }
const TAB_KEYS = Object.keys(TAB_LABEL) as TabKey[]
const PANEL_ID = 'report'

/** 5단계 참여 판단 보고서. 탭으로 나눈다: 검증(원본으로 확인했거나 승인한 값) · 비검증 · 지난 제안서 · 필수서류.
 *  모든 항목에 출처를 붙이고, 참여 여부는 권하지 않는다. PDF로 내보내면 네 탭이 차례로 담긴다. */
export function ReportScreen({ approvals = {}, onBack }: Props) {
  const [tab, setTab] = useState<TabKey>('verified')

  const isApproved = (v: (typeof valueItems)[number]) => !!approvalOf(v, approvals)
  const verified = valueItems.filter((v) => !v.unverified || isApproved(v))
  const unverified = valueItems.filter((v) => v.unverified && !isApproved(v))
  const count: Record<TabKey, number> = { verified: verified.length, unverified: unverified.length, past: pastItems.length, docs: docItems.length }

  const todos = [...unverified.flatMap((v) => (v.todo ? [v.todo] : [])), ...docItems.flatMap((d) => (d.todo ? [d.todo] : []))]
  const noOwner = todos.filter((t) => !t.owner).length

  const panels: Record<TabKey, ReactNode> = {
    verified: (
      <Panel title="검증" lead="원본(실적증명서 · 이력서 등)으로 확인한 값과, 판정 화면에서 사람이 승인한 값입니다. 제안서에 그대로 쓸 수 있습니다.">
        <ValueRows items={verified} approvals={approvals} />
      </Panel>
    ),
    unverified: (
      <Panel title="비검증" lead="아직 원본으로 확인하지 못한 값입니다. 자료가 없거나, 자료끼리 다르거나, 증빙이 없습니다. 제안서에 쓰기 전에 할 일을 마칩니다.">
        <ValueRows items={unverified} approvals={approvals} onBack={onBack} />
      </Panel>
    ),
    past: (
      <Panel title="지난 제안서" lead="지난 제안서에서 다시 쓸 문장과, 그대로 쓰면 원본과 어긋나는 문장입니다.">
        <PastFeedback />
        <PastRows items={pastItems} />
      </Panel>
    ),
    docs: (
      <Panel title="필수서류" lead="입찰공고문 4-1의 입찰등록 시 제출서류와 4-2의 실적증명서 유의사항입니다. 원본 제출이 원칙입니다.">
        <DocRows items={docItems} />
      </Panel>
    ),
  }

  return (
    <StepFrame
      step="result"
      footer={
        <StepBar
          summary={
            <p>
              검증 <BarNum>{verified.length}</BarNum> · 비검증 <BarNum>{unverified.length}</BarNum>
              <BarSep />할 일 <BarNum>{todos.length}</BarNum>건 · 담당 미정 <BarNum>{noOwner}</BarNum>
            </p>
          }
          actions={
            <>
              <Button onClick={onBack} icon={<ArrowLeft aria-hidden size={16} />}>
                판정 근거로
              </Button>
              <Button variant="primary" onClick={() => window.print()} icon={<Download aria-hidden size={17} />}>
                PDF로 내보내기
              </Button>
            </>
          }
        />
      }
    >
      {/* 스크롤바 자리를 늘 비워 두어, 탭을 바꿔도 가운데 정렬된 본문이 좌우로 흔들리지 않게 한다 */}
      <WorkArea layout="page" className="[scrollbar-gutter:stable] print:overflow-visible print:p-0">
        <div className="flex w-full max-w-[960px] flex-col gap-3">
          <Summary />
          <Tabs
            label="보고서 분류"
            className="px-1 print:hidden"
            panelIdPrefix={PANEL_ID}
            value={tab}
            onChange={setTab}
            items={TAB_KEYS.map((k) => ({ key: k, label: TAB_LABEL[k], count: count[k] }))}
          />
          {/* 화면에서는 고른 탭 하나만, 인쇄(PDF)에서는 넷 모두 */}
          {TAB_KEYS.map((k) => (
            <div key={k} id={`${PANEL_ID}-${k}`} role="tabpanel" aria-labelledby={`${PANEL_ID}-tab-${k}`} className={tab === k ? '' : 'hidden print:block'}>
              {panels[k]}
            </div>
          ))}
        </div>
      </WorkArea>
    </StepFrame>
  )
}

/** 요약 줄: 종합 판정과 건수. 참여 여부는 권하지 않는다. 문장은 수와 요건 번호만 쓴다 */
function Summary() {
  const by = (v: Verdict) => requirements.filter((r) => r.verdict === v)
  const fail = by('fail')
  const overall: Verdict = fail.length ? 'fail' : by('missing').length || by('check').length ? 'check' : 'ok'
  return (
    <section aria-label="종합 판정" className="flex flex-wrap items-center gap-x-5 gap-y-2 border border-rule bg-sheet px-5 py-3">
      <div className="min-w-0">
        <FieldLabel>참여 판단 보고서 · {notice.number}</FieldLabel>
        <h1 className="text-headline font-bold text-ink">{notice.title}</h1>
      </div>
      <span className="flex-1" />
      <div className="flex items-center gap-3">
        <StatusBadge verdict={overall} />
        <span className="text-body-sm text-ink-2">
          {(['fail', 'missing', 'check', 'ok'] as const).map((v, i) => (
            <span key={v}>
              {i > 0 && ' · '}
              {VERDICT_LABEL[v]} <span className="font-mono font-semibold text-ink">{by(v).length}</span>
            </span>
          ))}
        </span>
      </div>
      <p className="w-full text-caption text-ink-3">
        {fail.length > 0 && `요건 ${fail.map((r) => r.id).join(', ')}을(를) 현재 자료로 채우지 못합니다. `}
        에이전트 판정 <span className="font-mono">{JUDGED_AT}</span> 기준 · 참여 여부는 대표가 정합니다.
      </p>
    </section>
  )
}

/** 지난 대학 교육용역의 평가 의견. 이번 제안서에서 보완할 점 */
function PastFeedback() {
  return (
    <div className="border-b border-rule bg-field px-5 py-3">
      <FieldLabel>지난 평가 의견 · {pastFeedback.title}</FieldLabel>
      <ul className="mt-1.5 flex flex-col gap-1">
        {pastFeedback.points.map(([k, v]) => (
          <li key={k} className="grid grid-cols-[72px_minmax(0,1fr)] text-body-sm">
            <span className="text-ink-2">{k}</span>
            <span className="text-ink">{v}</span>
          </li>
        ))}
      </ul>
      <div className="mt-1.5">
        <SourceChip source={pastFeedback.source} />
      </div>
    </div>
  )
}
