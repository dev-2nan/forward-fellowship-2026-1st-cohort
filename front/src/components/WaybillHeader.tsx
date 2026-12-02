import { useCurrent } from '../app/current'
import { notice as sampleNotice } from '../data/mock/notice'
import { FieldLabel } from './ui/FieldLabel'

/** 지금 다루는 공고의 이름을 한 줄로 보여 주는 머리.
 *  공고번호 · 사업금액 · 입찰 마감 · 공동수급은 경로(탐색 · 직접 업로드 · 분석 기록)에 따라 비거나 분석기에 없는 값이라
 *  모든 경로에서 일관되게 존재하는 공고명만 둔다. 정하지 않았으면 예시 공고, 고른 공고가 없으면 빈 머리(안내는 emptyNote). */
export function WaybillHeader() {
  const { notice: current, emptyNote } = useCurrent()
  if (current === null)
    return (
      <section aria-label="공고 정보" className="flex items-center gap-2.5 border-b border-ink/20 px-5 py-1.5">
        <FieldLabel inline className="shrink-0 whitespace-nowrap">
          공고
        </FieldLabel>
        <p className="truncate text-body font-semibold text-ink-3">{emptyNote ?? '아직 고른 공고가 없습니다 · 1단계에서 찾고 2단계에서 한 건을 고릅니다'}</p>
      </section>
    )
  const notice = current ?? sampleNotice
  return (
    <section aria-label="공고 정보" className="flex items-center gap-2.5 border-b border-ink/20 px-5 py-1.5">
      <FieldLabel inline className="shrink-0 whitespace-nowrap">
        공고명
      </FieldLabel>
      <h1 className="min-w-0 truncate text-title font-bold text-ink" title={notice.title}>
        {notice.title}
      </h1>
    </section>
  )
}
