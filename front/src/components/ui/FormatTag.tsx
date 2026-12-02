import type { FormatTagKind } from '../../data/types'

type Props = {
  /** 비어 있으면 받지 않는 형식이다. 형식을 지어 붙이지 않고 점선 "?"(없음)로 그린다 */
  format?: FormatTagKind
  standalone?: boolean
}

/** 파일 형식 태그(HWP, HWPX, PDF, DOCX, XLSX, XLSM, TXT, ZIP). 출처 칩 안에서는 왼쪽 칸이 되고, 단독으로 쓰면 테두리를 두른다. */
export function FormatTag({ format, standalone = false }: Props) {
  if (!format)
    return (
      <span
        aria-label="받지 않는 형식"
        className="grid h-5 shrink-0 place-items-center rounded-xs border border-dashed border-missing px-1.5 font-mono text-label text-missing"
      >
        ?
      </span>
    )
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
