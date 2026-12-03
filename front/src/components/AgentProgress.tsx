import { Check, LoaderCircle } from 'lucide-react'

export type ProgressStep = {
  label: string
  /** 무엇을 대상으로 했는지(파일 3개, 요건 9건 …) */
  detail?: string
  time?: string
  /** 이 단계에 걸린 시간('8초'). 끝난 단계만 */
  took?: string
  state: 'done' | 'current' | 'waiting'
}

type Props = {
  title: string
  steps: ProgressStep[]
  /** 지금 단계의 진행 정도. 모르면 비워 두고 막대를 그리지 않는다 */
  progress?: { done: number; total: number; unit: string }
  /** 처리를 마쳤으면 회전 아이콘 대신 체크를 보인다 */
  finished?: boolean
  /** 다 끝났을 때 전체 걸린 시간. 머리 오른쪽에 찍는다 */
  total?: string
}

/** 에이전트가 처리하는 동안의 화면. 처리 기록이 한 줄씩 쌓이고, 진행 막대는 추적색(파랑)으로 그린다.
 *  지어낸 퍼센트나 예상 시간은 보여 주지 않는다. 셀 수 있는 것(파일, 요건)만 센다. */
export function AgentProgress({ title, steps, progress, finished = false, total }: Props) {
  const pct = progress ? Math.round((progress.done / Math.max(progress.total, 1)) * 100) : 0
  return (
    <section aria-label={title} aria-busy={!finished} className="border border-rule bg-sheet">
      <header className="flex items-center gap-2 border-b border-rule px-5 py-3">
        {finished ? (
          <Check aria-hidden size={17} strokeWidth={2.5} className="text-ink-2" />
        ) : (
          <LoaderCircle aria-hidden size={17} strokeWidth={2.25} className="animate-spin text-track" />
        )}
        <h2 className="text-headline font-bold text-ink">{title}</h2>
        {total && !progress && (
          <span className="ml-auto text-body text-ink-2">
            전체 <span className="font-mono font-semibold text-ink">{total}</span>
          </span>
        )}
        {progress && (
          <span className="ml-auto text-body text-ink-2" role="status">
            {progress.unit} <span className="font-mono font-semibold text-ink">{progress.done}</span>
            <span className="font-mono text-ink-3"> / {progress.total}</span>
          </span>
        )}
      </header>
      {progress && (
        <div
          role="progressbar"
          aria-label={`${progress.unit} 처리`}
          aria-valuemin={0}
          aria-valuemax={progress.total}
          aria-valuenow={progress.done}
          className="h-[3px] bg-ink/20"
        >
          <div className="h-full bg-track transition-[width]" style={{ width: `${pct}%` }} />
        </div>
      )}
      <ol className="px-5 py-2">
        {steps.map((s, i) => (
          <li
            key={i}
            aria-current={s.state === 'current' ? 'step' : undefined}
            className="grid grid-cols-[48px_18px_minmax(0,1fr)_auto] items-baseline gap-x-2 border-b border-rule py-1.5 last:border-b-0"
          >
            <span className="font-mono text-caption text-ink-3">{s.time ?? ''}</span>
            <span className="self-center">
              {s.state === 'done' && <Check aria-hidden size={14} strokeWidth={2.5} className="text-ink-2" />}
              {s.state === 'current' && <LoaderCircle aria-hidden size={14} strokeWidth={2.5} className="animate-spin text-track" />}
            </span>
            <span className={`text-body ${s.state === 'waiting' ? 'text-ink-3' : s.state === 'current' ? 'font-semibold text-ink' : 'text-ink'}`}>
              {s.label}
              {s.detail && <span className="ml-1.5 text-caption font-normal text-ink-3">{s.detail}</span>}
              {s.state === 'waiting' && <span className="ml-1.5 text-caption">대기</span>}
            </span>
            <span className="font-mono text-caption text-ink-2">{s.took ?? ''}</span>
          </li>
        ))}
      </ol>
    </section>
  )
}
