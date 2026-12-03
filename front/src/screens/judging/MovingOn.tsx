import { ArrowRight, CircleCheck } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Button } from '../../components/ui/Button'

type Props = {
  /** 이 시간 동안 막대가 0에서 끝까지 찬다. 화면은 같은 시간 뒤에 넘어간다 */
  delayMs: number
  /** 기다리지 않고 바로 넘어가기. 없으면(스토리) 버튼을 두지 않는다 */
  onNow?: () => void
}

/** 분석을 마친 뒤 판정 근거 화면으로 넘어가기 전의 안내. 진행 목록 맨 위에 띄워 "곧 넘어간다"를 분명히 보여 준다.
 *  아래 하단 바 한 줄만으로는 눈에 잘 띄지 않아, 큰 제목 + 넘어가기까지 차오르는 파랑 막대(처리 진행) + "바로 보기"를 둔다.
 *  막대는 셀 수 있는 값이 아니라 남은 대기 시간이다. 움직임 줄이기 설정이면 막대를 처음부터 채워 둔다. */
export function MovingOn({ delayMs, onNow }: Props) {
  // 처음 그린 뒤 다음 프레임에 너비를 바꿔야 transition 이 일어난다
  const [full, setFull] = useState(false)
  useEffect(() => {
    const frame = window.requestAnimationFrame(() => setFull(true))
    return () => window.cancelAnimationFrame(frame)
  }, [])

  return (
    <section role="status" aria-live="polite" aria-label="분석 완료" className="flex flex-col border border-rule bg-sheet">
      <div className="flex items-center gap-3 px-5 py-4">
        <CircleCheck aria-hidden size={24} strokeWidth={2.25} className="shrink-0 text-ink" />
        <div className="min-w-0 flex-1">
          <h2 className="text-headline font-bold text-ink">분석을 마쳤습니다</h2>
          <p className="mt-0.5 text-body-sm text-ink-2">판정 근거 화면으로 이동합니다. 잠시만 기다려 주세요.</p>
        </div>
        {onNow && (
          <Button onClick={onNow} trailingIcon={<ArrowRight aria-hidden size={16} />}>
            바로 보기
          </Button>
        )}
      </div>
      <div aria-hidden className="h-[3px] bg-ink/20">
        <div
          className="h-full bg-track motion-reduce:w-full! motion-reduce:transition-none"
          style={{ width: full ? '100%' : '0%', transition: `width ${delayMs}ms linear` }}
        />
      </div>
    </section>
  )
}
