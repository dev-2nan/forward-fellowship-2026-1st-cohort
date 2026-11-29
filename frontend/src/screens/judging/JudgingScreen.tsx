import { useEffect, useRef, useState } from 'react'
import { AgentProgress, type ProgressStep } from '../../components/AgentProgress'
import { BarNum, StepBar, StepFrame, WorkArea } from '../../components/StepFrame'
import { COMPANY_FILES, requirements } from '../../data/mock/notice'

const TOTAL = requirements.length
const CONFLICTS = requirements.flatMap((r) => r.evidence).filter((e) => e.conflict).length

/* 처리 단계. 시각은 시안용 예시이고, 대상 수는 시안 데이터에서 센 값이다 */
const PHASES = [
  { label: '공고 파일 읽기', detail: '파일 3개', time: '14:02' },
  { label: '요건 추출', detail: `요건 ${TOTAL}건`, time: '14:03' },
  { label: '회사 자료와 대조', detail: `회사 자료 ${COMPANY_FILES}건`, time: '14:04' },
  { label: '자료 간 충돌 확인', detail: `값 충돌 ${CONFLICTS}건`, time: '14:05' },
  { label: '요건별 판정', detail: `요건 ${TOTAL}건`, time: '14:05' },
]

/* 틱 → 단계: 0 읽기, 1 추출, 2~(2+TOTAL-1) 대조(요건 하나씩), 그다음 충돌 확인, 판정, 끝 */
const COMPARE_FROM = 2
const COMPARE_TO = COMPARE_FROM + TOTAL - 1
const LAST_TICK = COMPARE_TO + 3
const phaseOf = (tick: number) =>
  tick < COMPARE_FROM ? tick : tick <= COMPARE_TO ? 2 : Math.min(3 + (tick - COMPARE_TO - 1), PHASES.length)

const TICK_MS = 450

type Props = { onNext?: () => void }

/** 4단계 처리 중. 백엔드가 붙기 전이라 시간 경과로 진행을 흉내 낸다(시안).
 *  진행 표시 하나만 가운데에 두고, 끝나면 곧바로 근거 화면으로 넘어간다(사용자 결정 2026-11-29: 요약 칸과 버튼 없음). */
export function JudgingScreen({ onNext }: Props) {
  const [tick, setTick] = useState(0)
  useEffect(() => {
    if (tick >= LAST_TICK) return
    const t = window.setTimeout(() => setTick((n) => n + 1), TICK_MS)
    return () => clearTimeout(t)
  }, [tick])

  const phase = phaseOf(tick)
  const finished = phase >= PHASES.length
  const compared = tick < COMPARE_FROM ? 0 : Math.min(tick - COMPARE_FROM + 1, TOTAL)

  // onNext가 렌더마다 새 함수여도 이동이 한 번만 일어나게 ref로 잡아 둔다
  const next = useRef(onNext)
  useEffect(() => {
    next.current = onNext
  }, [onNext])
  useEffect(() => {
    if (finished) next.current?.()
  }, [finished])

  // 아직 시작하지 않은 단계는 대상 수를 숨긴다("값 충돌 2건"은 그 단계를 마쳐야 아는 결과다)
  const steps: ProgressStep[] = PHASES.map((p, i) => ({
    label: p.label,
    detail: i <= phase ? p.detail : undefined,
    time: i <= phase ? p.time : undefined,
    state: i < phase ? 'done' : i === phase ? 'current' : 'waiting',
  }))

  return (
    <StepFrame
      step="judge"
      note="처리 중"
      footer={
        <StepBar
          summary={
            <p role="status">
              에이전트 처리 중 · 요건 <BarNum>{compared}</BarNum>
              <span className="font-mono text-ink-3"> / {TOTAL}</span> 대조 · 끝나면 판정 근거 화면으로 넘어갑니다
            </p>
          }
        />
      }
    >
      <WorkArea layout="center">
        <div className="w-full max-w-[640px]">
          <AgentProgress title="에이전트가 요건을 대조하는 중" progress={{ done: compared, total: TOTAL, unit: '요건' }} steps={steps} />
          <p className="mt-2 text-center text-caption text-ink-3">더미 동작: 백엔드 연결 전이라 처리 과정을 시간 경과로 보여 줍니다. 시각은 예시입니다.</p>
        </div>
      </WorkArea>
    </StepFrame>
  )
}
