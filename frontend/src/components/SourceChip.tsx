import type { SourceRef } from '../data/notice'

type Props = { source?: SourceRef }

/** 값이 온 원본의 위치. 형식 · 파일명 · 위치 순서. 파일명은 자르지 않고, 좁으면 위치를 줄인다.
 *  출처가 없으면 숨기지 않고 "출처 없음"을 보여 준다. */
export function SourceChip({ source }: Props) {
  if (!source) {
    return (
      <span className="inline-flex h-6 items-center rounded-xs border border-dashed border-missing bg-missing-soft px-2 text-xs font-medium whitespace-nowrap text-missing">
        출처 없음
      </span>
    )
  }
  return (
    <button
      type="button"
      title={`${source.file} · ${source.at} 원문 열기`}
      className="inline-flex h-6 max-w-full min-w-0 items-stretch overflow-hidden rounded-xs border border-rule bg-sheet text-xs text-ink-2 transition-colors hover:border-ink hover:text-ink"
    >
      <span className="grid shrink-0 place-items-center border-r border-rule bg-field px-1.5 font-mono text-[11px] font-semibold tracking-wide text-ink">
        {source.format}
      </span>
      <span className="shrink-0 pl-1.5 leading-6 whitespace-nowrap text-ink">{source.file}</span>
      <span className="min-w-0 truncate px-1.5 leading-6 text-ink-3">{source.at}</span>
    </button>
  )
}
