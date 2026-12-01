import { ArrowRight, RotateCw } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { PageFrame } from '../../components/PageFrame'
import { BarNum, BarSep, StepBar, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { records } from '../../data/back/api'
import type { RecordSummary } from '../../data/back/types'
import { countNeedsReview, newestFirst, readError, RUNNING } from './records'
import { RecordLog } from './RecordLog'

/** 도는 기록이 있을 때 목록을 다시 읽는 간격 */
const POLL_MS = 3000

type Props = {
  /** 기록을 열 때(판정 근거 또는 처리 중 화면으로) */
  onOpen: (s: RecordSummary) => void
  /** 새 공고 찾기(1단계) */
  onSearch: () => void
}

/** 분석 기록(GET /records). 작업 폴더의 history/ 에 쌓인 기록을 최근 것부터 보여 준다(팀이 같은 작업 폴더를 쓰면 팀의 기록).
 *  기록마다 상태, 자동 판정, 사람의 최종 판정, 분석에 걸린 시간. 누르면 그 기록의 판정 근거(또는 진행 · 실패 이유)를 연다. */
export function HistoryScreen({ onOpen, onSearch }: Props) {
  const [list, setList] = useState<RecordSummary[]>()
  const [error, setError] = useState<string>()

  const load = useCallback(async () => {
    try {
      setList(newestFirst(await records()))
      setError(undefined)
    } catch (e) {
      setError(readError(e))
    }
  }, [])

  useEffect(() => {
    let stop = false
    records()
      .then((r) => !stop && setList(newestFirst(r)))
      .catch((e: unknown) => !stop && setError(readError(e)))
    return () => {
      stop = true
    }
  }, [])

  // 도는 기록이 있으면 끝날 때까지 몇 초마다 다시 읽는다
  const running = list?.some((s) => s.status === RUNNING) ?? false
  useEffect(() => {
    if (!running) return
    const timer = window.setInterval(() => void load(), POLL_MS)
    return () => window.clearInterval(timer)
  }, [running, load])

  const count = list?.length ?? 0
  return (
    <PageFrame
      title="분석 기록"
      description="지금까지 분석한 공고입니다. 작업 폴더를 팀이 같이 쓰면 팀원의 기록도 함께 보입니다. 누르면 그 기록의 판정 근거를 엽니다."
      figure={list && { label: '기록', value: <span className="font-mono">{count}</span> }}
      footer={
        <StepBar
          summary={
            <p role="status">
              {!list ? (
                error ? '기록을 읽지 못했습니다' : '기록을 불러오는 중'
              ) : (
                <>
                  기록 <BarNum>{count}</BarNum>건
                  <BarSep />
                  사람 판단 대기 <BarNum>{countNeedsReview(list)}</BarNum>건
                </>
              )}
            </p>
          }
          actions={
            <>
              <Button onClick={() => void load()} icon={<RotateCw aria-hidden size={15} />}>
                새로 고침
              </Button>
              <Button variant="primary" onClick={onSearch} trailingIcon={<ArrowRight aria-hidden size={17} />}>
                새 공고 찾기
              </Button>
            </>
          }
        />
      }
    >
      <WorkArea layout="page">
        <div className="flex w-full max-w-[1200px] flex-col gap-3">
          {error && (
            <Callout kind="error" title="기록을 읽지 못했습니다" action={<Button onClick={() => void load()}>다시 시도</Button>}>
              {error}
            </Callout>
          )}
          {list && count === 0 && (
            <Callout kind="empty" title="아직 분석한 기록이 없습니다" action={<Button onClick={onSearch}>공고 찾기</Button>}>
              1단계에서 공고를 찾거나 3단계에서 공고 파일을 직접 올려 분석하면 여기에 쌓입니다.
            </Callout>
          )}
          {list && count > 0 && <RecordLog list={list} onOpen={onOpen} />}
        </div>
      </WorkArea>
    </PageFrame>
  )
}
