import { LoaderCircle, LogOut } from 'lucide-react'
import { StepBar } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Dialog } from '../../components/ui/Dialog'

type Props = {
  open: boolean
  busy: boolean
  onClose: () => void
  onConfirm: () => void
}

/** AI 로그아웃 확인 팝업. 이 컴퓨터의 Claude Code 전체가 풀리므로(터미널에서 쓰는 것도) 누르기 전에 확인받는다.
 *  실패 이유(분석이 도는 중 등)는 설정 화면의 오류 줄이 보여 준다. */
export function LogoutDialog({ open, busy, onClose, onConfirm }: Props) {
  return (
    <Dialog
      open={open}
      onClose={() => {
        if (!busy) onClose()
      }}
      size="compact"
      title="AI 로그아웃"
      description="이 컴퓨터의 Claude Code 로그인이 풀립니다."
      footer={
        <StepBar
          summary={<p role="status">{busy ? '로그아웃하는 중입니다' : '다시 쓰려면 "Claude 로그인"으로 로그인합니다'}</p>}
          actions={
            <>
              <Button onClick={onClose} disabled={busy}>
                취소
              </Button>
              <Button
                variant="primary"
                disabled={busy}
                onClick={onConfirm}
                icon={busy ? <LoaderCircle aria-hidden size={16} className="animate-spin" /> : <LogOut aria-hidden size={16} />}
              >
                {busy ? '로그아웃하는 중' : '로그아웃'}
              </Button>
            </>
          }
        />
      }
    >
      <ul className="list-disc space-y-1 py-4 pr-5 pl-10 text-body-sm text-ink-2">
        <li>터미널 등에서 쓰는 Claude Code도 함께 로그아웃됩니다.</li>
        <li>다시 로그인할 때 다른 계정을 고를 수 있습니다.</li>
        <li>분석이나 기초 정리가 도는 중이면 로그아웃하지 않습니다.</li>
      </ul>
    </Dialog>
  )
}
