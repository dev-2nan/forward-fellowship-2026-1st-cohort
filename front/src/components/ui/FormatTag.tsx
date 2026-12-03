import type { FormatTagKind } from '../../data/types'

type Props = {
  /** 비어 있으면 받지 않는 형식이다. 미지원 확장자(unsupportedLabel)가 있으면 점선으로 표시하고, 없으면 "?"로 그린다 */
  format?: FormatTagKind
  /** 미지원 형식일 때 점선 칩 안에 표시할 확장자(예: PPTX, DOC, ZIP) */
  unsupportedLabel?: string
  /** 받기 전 파일명을 아직 모르는 첨부 등에 쓰는 중립 태그(예: '확인 전') */
  pendingLabel?: string
  standalone?: boolean
}

/** 파일 형식 태그(HWP, HWPX, PDF, DOCX, XLSX, XLSM, TXT, ZIP). 출처 칩 안에서는 왼쪽 칸이 되고, 단독으로 쓰면 테두리를 두른다. */
export function FormatTag({ format, unsupportedLabel, pendingLabel, standalone = false }: Props) {
  if (pendingLabel)
    return (
      <span
        aria-label={pendingLabel}
        className="grid h-5 shrink-0 place-items-center rounded-xs border border-rule bg-field px-1.5 text-label font-medium text-ink-3"
      >
        {pendingLabel}
      </span>
    )
  if (!format)
    return (
      <span
        aria-label={unsupportedLabel ? `미지원 형식 ${unsupportedLabel}` : '받지 않는 형식'}
        className="grid h-5 shrink-0 place-items-center rounded-xs border border-dashed border-missing px-1.5 font-mono text-label text-missing"
      >
        {unsupportedLabel || '?'}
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
