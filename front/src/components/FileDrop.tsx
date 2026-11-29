import { Check, LoaderCircle, TriangleAlert, Upload } from 'lucide-react'
import { useRef, useState } from 'react'
import type { SourceRef } from '../data/types'
import { Button } from './ui/Button'
import { FormatTag } from './ui/FormatTag'

export type UploadFile = {
  name: string
  /** 받지 않는 형식이면 비운다(형식을 지어 붙이지 않는다) */
  format?: SourceRef['format']
  size: string
  state: 'done' | 'reading' | 'error'
  /** 완료면 추출 결과, 오류면 원인과 할 일 */
  note?: string
}

const ACCEPT = ['HWP', 'HWPX', 'PDF', 'DOCX', 'XLSX'] as const

type Props = {
  files: UploadFile[]
  onFiles?: (files: File[]) => void
}

/** 3단계 공고 파일 업로드. 끌어 놓을 자리는 실선(점선은 "자료 없음" 전용)이고, 끌어 오는 동안만 주황으로 바뀐다.
 *  파일마다 텍스트 추출 결과를 남기고, 읽지 못한 파일은 숨기지 않고 원인을 적는다. */
export function FileDrop({ files, onFiles }: Props) {
  const input = useRef<HTMLInputElement>(null)
  const [over, setOver] = useState(false)

  return (
    <section aria-label="공고 파일 업로드" className="border border-rule bg-sheet">
      <div
        onDragOver={(e) => {
          e.preventDefault()
          setOver(true)
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => {
          e.preventDefault()
          setOver(false)
          onFiles?.(Array.from(e.dataTransfer.files))
        }}
        className={`m-4 flex flex-col items-center gap-2 border px-6 py-8 text-center transition-colors ${
          over ? 'border-track bg-track-soft' : 'border-control bg-field'
        }`}
      >
        <Upload aria-hidden size={20} strokeWidth={2} className={over ? 'text-track-ink' : 'text-ink-2'} />
        <p className="text-body font-semibold text-ink">입찰공고문 · 제안요청서 · 제출서식을 끌어 놓으세요</p>
        <div className="flex items-center gap-1.5 text-caption text-ink-3">
          받는 형식
          {ACCEPT.map((f) => (
            <FormatTag key={f} format={f} standalone />
          ))}
        </div>
        <Button className="mt-1" onClick={() => input.current?.click()}>
          파일 고르기
        </Button>
        <input
          ref={input}
          type="file"
          multiple
          accept=".hwp,.hwpx,.pdf,.docx,.xlsx"
          className="sr-only"
          tabIndex={-1}
          aria-hidden
          onChange={(e) => onFiles?.(Array.from(e.target.files ?? []))}
        />
      </div>

      {files.length > 0 && (
        <ul className="border-t border-rule">
          {files.map((f) => (
            <li
              key={f.name}
              className="grid grid-cols-[auto_minmax(0,1fr)_72px_minmax(0,1.2fr)] items-center gap-x-3 border-b border-rule px-4 py-2 last:border-b-0"
            >
              <span className="flex h-5">
                {f.format ? (
                  <FormatTag format={f.format} standalone />
                ) : (
                  <span className="grid h-5 place-items-center rounded-xs border border-dashed border-missing px-1.5 font-mono text-label text-missing">?</span>
                )}
              </span>
              <span className="truncate text-body font-medium text-ink" title={f.name}>
                {f.name}
              </span>
              <span className="text-right font-mono text-caption text-ink-3">{f.size}</span>
              <span
                className={`flex min-w-0 items-center gap-1.5 text-caption ${f.state === 'error' ? 'font-semibold text-fail' : 'text-ink-2'}`}
              >
                {f.state === 'done' && <Check aria-hidden size={14} strokeWidth={2.5} className="shrink-0" />}
                {f.state === 'reading' && <LoaderCircle aria-hidden size={14} strokeWidth={2.5} className="shrink-0 animate-spin text-track" />}
                {f.state === 'error' && <TriangleAlert aria-hidden size={14} strokeWidth={2.25} className="shrink-0" />}
                <span className="truncate">
                  {f.state === 'reading' ? '텍스트 추출 중' : f.note ?? (f.state === 'done' ? '추출 완료' : '읽지 못함')}
                </span>
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
