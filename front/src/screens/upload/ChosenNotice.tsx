import { dDay, dateTime, daysLeft } from '../../app/format'
import { FieldRow } from '../../components/ui/FieldRow'
import { TextField } from '../../components/ui/TextField'
import type { FoundNotice } from '../../data/types'

type Props = {
  notice?: FoundNotice
  /** 2단계 공고가 없을 때(직접 업로드 · 파일 교체) 사용할 공고명 입력값 */
  customTitle?: string
  /** 파일 이름에서 자동으로 잡은 기본 공고명 */
  defaultTitle?: string
  onCustomTitle?: (value: string) => void
  disabled?: boolean
}

/** 3단계 오른쪽 칸: 분석할 공고. 2단계에서 고른 공고면 나라장터 목록에서 읽은 값을 보여 준다.
 *  직접 올린 파일(또는 2단계 파일을 모두 빼고 새 파일을 올린 경우)은 분석 기록에 쓰일 공고명을 확인 · 수정할 수 있다. */
export function ChosenNotice({ notice, customTitle = '', defaultTitle = '', onCustomTitle, disabled = false }: Props) {
  if (!notice)
    return (
      <section aria-label="분석할 공고" className="flex min-h-0 flex-col self-start border border-rule bg-sheet">
        <header className="border-b border-rule px-5 py-3">
          <h2 className="text-headline font-bold text-ink">직접 올린 공고</h2>
          <p className="mt-0.5 text-caption text-ink-3">
            연결된 나라장터 공고가 없습니다. 아래 이름으로 분석 기록이 저장되며, 비워 두면 첫 번째 파일 이름을 씁니다.
          </p>
        </header>
        <div className="px-5 py-4">
          <TextField
            label="분석 공고명"
            value={customTitle}
            placeholder={defaultTitle || '파일을 올리면 자동으로 채워집니다'}
            hint={defaultTitle && !customTitle.trim() ? `비워 두면 "${defaultTitle}" 이름으로 분석합니다.` : '4·5단계 상단과 분석 기록 목록에 이 이름으로 표시됩니다.'}
            disabled={disabled}
            onChange={(e) => onCustomTitle?.(e.target.value)}
          />
        </div>
      </section>
    )
  return (
    <section aria-label="분석할 공고" className="flex min-h-0 flex-col self-start border border-rule bg-sheet">
      <header className="border-b border-rule px-5 py-3">
        <h2 className="text-headline font-bold text-ink">{notice.title}</h2>
        <p className="mt-0.5 text-caption text-ink-3">
          2단계에서 나라장터 목록으로 확인한 값입니다. 받은 파일을 모두 빼고 다른 파일을 올리면 이 공고 연결은 자동으로 해제됩니다.
        </p>
      </header>
      <dl>
        <FieldRow label="공고번호">
          <span className="font-mono font-semibold">{notice.noticeId}</span>
        </FieldRow>
        <FieldRow label="공고기관">{notice.org}</FieldRow>
        <FieldRow label="공고일시">
          {notice.postedAt ? <span className="font-mono">{dateTime(notice.postedAt)}</span> : <span className="text-ink-3">공고일 없음</span>}
        </FieldRow>
        <FieldRow label="입찰 마감">
          {notice.closeAt ? (
            <span className="font-mono">
              {dateTime(notice.closeAt)} · {dDay(daysLeft(notice.closeAt))}
            </span>
          ) : (
            <span className="text-ink-3">마감일 없음</span>
          )}
        </FieldRow>
      </dl>
    </section>
  )
}
