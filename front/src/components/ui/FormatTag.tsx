import type { SourceRef } from '../../data/types'

type Props = { format: SourceRef['format']; standalone?: boolean }

/** 파일 형식 태그(HWP, HWPX, PDF, XLSX, DOCX). 출처 칩 안에서는 왼쪽 칸이 되고, 단독으로 쓰면 테두리를 두른다. */
export function FormatTag({ format, standalone = false }: Props) {
  return (
    <span
      className={`grid shrink-0 place-items-center bg-field px-1.5 font-mono text-label font-semibold tracking-wide text-ink ${
        standalone ? 'h-5 rounded-xs border border-rule' : 'border-r border-rule'
      }`}
    >
      {format}
    </span>
  )
}
