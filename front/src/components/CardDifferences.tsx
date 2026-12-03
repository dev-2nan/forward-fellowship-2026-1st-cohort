import { CircleAlert } from 'lucide-react'
import type { DifferenceRow, SourcedLine } from '../app/judgment'
import { NumText } from './ui/NumText'
import { StateText } from './ui/StateText'

/** 회사 카드의 "다른 자료와 값 차이". 4단계 판정 근거(ItemPanel)와 5단계 활용 정보(ReportSections)가 같이 쓴다.
 *  왼쪽 열은 항목 이름, 오른쪽은 값들. 카드에 쓴 값은 ground 바탕 · 굵은 글자(범례 "카드에 쓴 값"), 다른 자료의 값은 보통 글자.
 *  값마다 바로 아래 줄에 출처(파일 이름 · 짧은 위치, 전체 경로 · 위치는 마우스를 올리면). 차이 종류(표기 차이 등)는 쓰지 않는다.
 *  인쇄(PDF 내보내기): 브라우저는 "배경 그래픽"을 끄면 바탕색을 지우므로, 카드에 쓴 값은 왼쪽 ink 굵은 선으로도 표시한다(선은 항상 인쇄된다). */
export function CardDifferences({ rows }: { rows: DifferenceRow[] }) {
  if (rows.length === 0) return null
  return (
    <div className="mt-1.5">
      <p className="flex items-center gap-1.5 text-caption">
        <CircleAlert aria-hidden size={13} strokeWidth={2.25} className="shrink-0 text-check" />
        <StateText tone="check">다른 자료와 값 차이</StateText>
        <span className="ml-auto flex shrink-0 items-center gap-1 text-label text-ink-3">
          <span aria-hidden className="inline-block size-2.5 rounded-xs border border-rule bg-ground [print-color-adjust:exact] print:border-0 print:border-l-[3px] print:border-ink" />
          카드에 쓴 값
        </span>
      </p>
      <dl className="mt-1">
        {rows.map((row) => (
          <div key={row.field} className="grid grid-cols-[4.5rem_minmax(0,1fr)] gap-x-2 border-t border-rule py-1 first:border-t-0">
            <dt className="pt-0.5 text-caption font-semibold text-ink-2">{row.label}</dt>
            <dd className="min-w-0 space-y-0.5">
              <ValueLine line={row.used} used />
              {row.others.map((line, index) => (
                <ValueLine key={index} line={line} />
              ))}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  )
}

/** 값 한 줄과 그 아래 출처 한 줄 */
function ValueLine({ line, used = false }: { line: SourcedLine; used?: boolean }) {
  return (
    <div className={`relative rounded-xs px-1.5 py-0.5 print:border-l-[3px] ${used ? 'bg-ground [print-color-adjust:exact] print:border-ink' : 'print:border-transparent'}`}>
      <p className={`text-caption leading-snug break-words ${used ? 'font-semibold text-ink' : 'text-ink-2'}`}>
        {line.text ? <NumText text={line.text} mono={false} /> : <span className="font-normal text-ink-3">값 없음</span>}
        {used && <span className="sr-only"> (카드에 쓴 값)</span>}
      </p>
      {line.file && (
        <p title={line.title} className="truncate text-label leading-snug text-ink-3">
          {line.file}
          {line.at && ` · ${line.at}`}
        </p>
      )}
    </div>
  )
}
