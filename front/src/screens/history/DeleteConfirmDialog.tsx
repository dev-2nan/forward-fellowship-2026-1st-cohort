import { LoaderCircle, Trash2 } from 'lucide-react'
import { aiText, dateTime } from '../../app/format'
import { BarNum, StepBar } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { Dialog } from '../../components/ui/Dialog'
import type { RecordSummary } from '../../data/back/types'
import { RUNNING } from './records'

type Props = {
  /** 삭제를 확인할 기록들(비어 있으면 닫힘) */
  targets: RecordSummary[]
  busy: boolean
  error?: string
  onClose: () => void
  onConfirm: () => void
}

/** 분석 기록 삭제 확인 팝업. 단건 · 다중 삭제와 멈춘 실행 중 기록 강제 삭제를 함께 다룬다. */
export function DeleteConfirmDialog({ targets, busy, error, onClose, onConfirm }: Props) {
  const count = targets.length
  const hasRunning = targets.some((s) => s.status === RUNNING)
  return (
    <Dialog
      open={count > 0}
      onClose={() => {
        if (!busy) onClose()
      }}
      size="compact"
      title={hasRunning ? '실행 중으로 표시된 기록을 강제 삭제하시겠습니까?' : count === 1 ? '분석 기록을 삭제하시겠습니까?' : `분석 기록 ${count}건을 삭제하시겠습니까?`}
      description="삭제한 기록과 올린 공고 파일, 판정 결과, 최종 판정 검토는 되돌릴 수 없습니다."
      footer={
        <StepBar
          summary={
            <p role="status">
              {busy ? (
                '기록을 삭제하는 중입니다'
              ) : (
                <>
                  삭제 대상 <BarNum>{count}</BarNum>건 · 작업 폴더에서 영구 삭제
                </>
              )}
            </p>
          }
          actions={
            <>
              <Button onClick={onClose} disabled={busy}>
                취소
              </Button>
              <Button
                variant="primary"
                disabled={busy}
                onClick={onConfirm}
                icon={busy ? <LoaderCircle aria-hidden size={16} className="animate-spin" /> : <Trash2 aria-hidden size={16} />}
              >
                {busy ? '삭제하는 중' : hasRunning ? '강제 삭제' : count === 1 ? '기록 삭제' : `${count}건 삭제`}
              </Button>
            </>
          }
        />
      }
    >
      <div className="flex flex-col gap-3 p-5">
        {hasRunning && (
          <Callout kind="note" title="실행이 멈춘 기록일 때만 사용해 주세요">
            다른 컴퓨터에서 실제로 분석 중이면 작업이 중단될 수 있습니다. 비정상 종료 등으로 실행 중 상태가 풀리지 않는 기록만 강제 삭제해 주세요.
          </Callout>
        )}
        {error && (
          <Callout kind="error" title="기록을 삭제하지 못했습니다">
            {error}
          </Callout>
        )}
        <ul className="relative max-h-60 overflow-y-auto border border-rule bg-sheet">
          {targets.map((s) => (
            <li key={s.record.record_id} className="border-b border-rule px-4 py-2.5 last:border-b-0">
              <p className="truncate text-body font-semibold text-ink">{s.record.name}</p>
              <p className="mt-0.5 text-caption text-ink-3">
                <span className="font-mono">{dateTime(s.record.added_at)}</span> · 파일{' '}
                <span className="font-mono">{s.record.files.length}</span>개 · {aiText(s.status)}
              </p>
            </li>
          ))}
        </ul>
      </div>
    </Dialog>
  )
}
