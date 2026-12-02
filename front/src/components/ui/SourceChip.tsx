import type { SourceRef } from '../../data/types'
import { FormatTag } from './FormatTag'

type Props = {
  source?: SourceRef
  /** 버튼 안에 놓일 때(요건 줄 등)는 누를 수 없는 표시용으로 그린다. 버튼 안의 버튼은 접근성 위반이다 */
  inert?: boolean
  /** 출처가 없을 때 점선 칩에 적을 글자. 왜 없는지 알 때 적는다(예: "원문 위치 없음") */
  emptyLabel?: string
}

const BOX = 'inline-flex h-6 max-w-full min-w-0 items-stretch overflow-hidden rounded-xs border border-rule bg-sheet text-caption text-ink-2'

/** 값이 온 원본의 위치. 형식 · 파일명 · 위치 순서. 파일명은 자르지 않고, 좁으면 위치를 줄인다.
 *  출처가 없으면 숨기지 않고 "출처 없음"을 보여 준다. */
export function SourceChip({ source, inert = false, emptyLabel = '출처 없음' }: Props) {
  if (!source) {
    return (
      <span className="inline-flex h-6 items-center rounded-xs border border-dashed border-missing bg-missing-soft px-2 text-caption font-medium whitespace-nowrap text-missing">
        {emptyLabel}
      </span>
    )
  }
  const body = (
    <>
      <FormatTag format={source.format} />
      <span className="shrink-0 pl-1.5 leading-6 whitespace-nowrap text-ink">{source.file}</span>
      <span className="min-w-0 truncate px-1.5 leading-6 text-ink-3">{source.at}</span>
    </>
  )
  if (inert) return <span className={BOX}>{body}</span>
  return (
    <button type="button" title={`${source.file} · ${source.at} 원문 열기`} className={`${BOX} transition-colors hover:border-ink hover:text-ink`}>
      {body}
    </button>
  )
}
