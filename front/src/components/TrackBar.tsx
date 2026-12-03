import type { Step } from '../app/steps'

type Props = { steps: readonly Step[] }

/** 공고 한 건의 5단계 추적. 파랑은 지나온 길과 현재 위치에만 쓴다. 단계 상태는 stepsAt()이 만든다.
 *  판정이 난 단계(4 적합 판정)는 이름 옆에 작은 판정 도장(badge)을 붙인다. */
export function TrackBar({ steps }: Props) {
  return (
    <ol aria-label="진행 단계" className="grid border-b border-ink/20"
      style={{ gridTemplateColumns: `repeat(${steps.length}, minmax(0, 1fr))` }}>
      {steps.map((step, i) => {
        const done = step.state === 'done'
        const current = step.state === 'current'
        const skipped = step.state === 'skipped'
        const reached = done || current
        const prevSkipped = i > 0 && steps[i - 1].state === 'skipped'
        const first = i === 0
        const last = i === steps.length - 1
        return (
          <li
            key={step.key}
            aria-current={current ? 'step' : undefined}
            className="min-w-0 px-5 py-1.5"
          >
            {/* 노선: 점과 이어지는 선. 글자와 겹치지 않도록 한 줄을 따로 쓴다 */}
            <div className="flex h-3 items-center" aria-hidden>
              <span
                className={
                  first
                    ? '-ml-5 h-[3px] w-5'
                    : prevSkipped
                      ? '-ml-5 h-0 w-5 border-t-2 border-dashed border-missing/60'
                      : `-ml-5 h-[3px] w-5 ${reached ? 'bg-track' : 'bg-ink/20'}`
                }
              />
              <span
                className={`size-3 shrink-0 rounded-full border-2 ${
                  reached ? 'border-track bg-track' : skipped ? 'border-dashed border-missing bg-transparent' : 'border-ink/45 bg-transparent'
                }`}
              />
              <span
                className={
                  last
                    ? '-mr-5 h-[3px] flex-1'
                    : skipped
                      ? '-mr-5 h-0 flex-1 border-t-2 border-dashed border-missing/60'
                      : `-mr-5 h-[3px] flex-1 ${done ? 'bg-track' : 'bg-ink/20'}`
                }
              />
            </div>
            <div className="mt-1 flex min-w-0 items-center gap-1.5">
              <span className={`shrink-0 font-mono text-caption ${skipped ? 'text-ink-3' : 'text-ink-2'}`}>{i + 1}</span>
              <span className={`shrink-0 text-body-sm font-semibold ${current ? 'text-track-ink' : reached ? 'text-ink' : skipped ? 'text-ink-3' : 'text-ink-2'}`}>
                {step.label}
              </span>
              {/* 4단계의 판정 도장. 판정 상태색은 도장에만 쓰고 노선(파랑)과 섞지 않는다 */}
              {step.badge && <span className="shrink-0">{step.badge}</span>}
              {(step.time || step.note) && (
                <span
                  className={`min-w-0 truncate text-label ${skipped ? 'text-ink-3' : 'text-ink-2'}`}
                  title={[step.time, step.note].filter(Boolean).join(' ')}
                >
                  {step.time && <span className="font-mono">{step.time}</span>}
                  {step.time && step.note && ' '}
                  {step.note}
                </span>
              )}
            </div>
          </li>
        )
      })}
    </ol>
  )
}
