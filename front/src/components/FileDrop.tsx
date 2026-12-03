import { Check, FileUp, LoaderCircle, TriangleAlert, Upload } from 'lucide-react'
import { useRef, useState } from 'react'
import type { SourceRef } from '../data/types'
import { Button } from './ui/Button'
import { FormatTag } from './ui/FormatTag'

export type UploadFile = {
  name: string
  /** 받지 않는 형식이면 비운다(형식을 지어 붙이지 않는다) */
  format?: SourceRef['format']
  /** 미지원 형식일 때 점선 칩 안에 보여 줄 확장자(예: PPTX, ZIP) */
  unsupportedLabel?: string
  size: string
  /** ready: 올릴 준비(아직 읽지 않음) · reading: 읽는 중 · done: 읽음 · error: 읽지 못함 */
  state: 'ready' | 'done' | 'reading' | 'error'
  /** 완료면 추출 결과, 오류면 원인과 할 일, 올릴 준비면 어디서 온 파일인지 */
  note?: string
}

const ACCEPT = ['HWP', 'HWPX', 'PDF', 'DOCX', 'XLSX', 'XLSM', 'TXT'] as const

const STATE_TEXT: Record<Exclude<UploadFile['state'], 'reading'>, string> = { ready: '올릴 준비', done: '추출 완료', error: '읽지 못함' }

type Props = {
  files: UploadFile[]
  onFiles?: (files: File[]) => void
  /** 주면 파일 줄마다 "빼기"가 생긴다. 목록에 남은 파일만 분석에 올린다 */
  onRemove?: (name: string) => void
  /** 올리는 동안처럼 목록을 바꾸면 안 될 때 */
  disabled?: boolean
  /** 다른 칸(3단계 SourcePanel) 안에 넣을 때: 바깥 테두리 · 여백을 빼고, 파일이 있으면 끌어 놓을 자리를 한 줄로 줄이며,
   *  파일 목록이 칸 높이를 넘으면 목록 안에서만 스크롤한다(아래 공고 정보가 밀려나지 않게) */
  embedded?: boolean
}

/** 3단계 공고 파일 업로드. 끌어 놓을 자리는 실선(점선은 "자료 없음" 전용)이고, 끌어 오는 동안만 주황으로 바뀐다.
 *  파일마다 텍스트 추출 결과를 남기고, 읽지 못한 파일은 숨기지 않고 원인을 적는다. */
export function FileDrop({ files, onFiles, onRemove, disabled = false, embedded = false }: Props) {
  const input = useRef<HTMLInputElement>(null)
  const [over, setOver] = useState(false)
  const compact = embedded && files.length > 0

  return (
    <section aria-label="공고 파일 업로드" className={embedded ? 'flex min-h-0 flex-col gap-2' : 'border border-rule bg-sheet'}>
      <div
        onDragOver={(e) => {
          e.preventDefault()
          setOver(true)
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => {
          e.preventDefault()
          setOver(false)
          if (!disabled) onFiles?.(Array.from(e.dataTransfer.files))
        }}
        className={`flex shrink-0 border text-center transition-colors ${embedded ? '' : 'm-4'} ${
          compact ? 'flex-row items-center justify-center gap-3 px-4 py-2' : 'flex-col items-center gap-2 px-6 py-8'
        } ${over ? 'border-track bg-track-soft' : 'border-control bg-field'}`}
      >
        <Upload aria-hidden size={compact ? 16 : 20} strokeWidth={2} className={over ? 'text-track-ink' : 'text-ink-2'} />
        <p className={`${compact ? 'text-body-sm' : 'text-body'} font-semibold text-ink`}>
          {compact ? '파일을 더 끌어 놓거나' : '입찰공고문 · 제안요청서 · 제출서식을 끌어 놓으세요'}
        </p>
        {!compact && (
          <div className="flex items-center gap-1.5 text-caption text-ink-3">
            받는 형식
            {ACCEPT.map((f) => (
              <FormatTag key={f} format={f} standalone />
            ))}
          </div>
        )}
        <Button className={compact ? '' : 'mt-1'} size={compact ? 'sm' : undefined} disabled={disabled} onClick={() => input.current?.click()}>
          파일 고르기
        </Button>
        <input
          ref={input}
          type="file"
          multiple
          accept=".hwp,.hwpx,.pdf,.docx,.xlsx,.xlsm,.txt"
          className="sr-only"
          tabIndex={-1}
          aria-hidden
          onChange={(e) => {
            onFiles?.(Array.from(e.target.files ?? []))
            // 같은 파일을 뺀 뒤 다시 선택할 때도 onChange 가 동작하도록 값을 비운다
            e.currentTarget.value = ''
          }}
        />
      </div>

      {files.length > 0 && (
        <ul className={embedded ? 'min-h-0 overflow-y-auto border border-rule' : 'border-t border-rule'}>
          {files.map((f) => (
            <li
              key={f.name}
              className={`grid ${onRemove ? 'grid-cols-[auto_minmax(0,1fr)_72px_minmax(0,1.2fr)_auto]' : 'grid-cols-[auto_minmax(0,1fr)_72px_minmax(0,1.2fr)]'} items-center gap-x-3 border-b border-rule px-4 py-2 last:border-b-0`}
            >
              <span className="flex h-5">
                <FormatTag format={f.format} unsupportedLabel={f.unsupportedLabel} standalone />
              </span>
              <span className="truncate text-body font-medium text-ink" title={f.name}>
                {f.name}
              </span>
              <span className="text-right font-mono text-caption text-ink-3">{f.size}</span>
              <span
                className={`flex min-w-0 items-center gap-1.5 text-caption ${f.state === 'error' ? 'font-semibold text-fail' : 'text-ink-2'}`}
              >
                {f.state === 'ready' && <FileUp aria-hidden size={14} strokeWidth={2.25} className="shrink-0" />}
                {f.state === 'done' && <Check aria-hidden size={14} strokeWidth={2.5} className="shrink-0" />}
                {f.state === 'reading' && <LoaderCircle aria-hidden size={14} strokeWidth={2.5} className="shrink-0 animate-spin text-track" />}
                {f.state === 'error' && <TriangleAlert aria-hidden size={14} strokeWidth={2.25} className="shrink-0" />}
                <span className="truncate">
                  {f.state === 'reading' ? '텍스트 추출 중' : f.note ?? STATE_TEXT[f.state]}
                </span>
              </span>
              {onRemove && (
                // 줄 높이에 맞춘 밑줄 글자 버튼(근거 칸의 "아래 값 고르기"와 같은 모양)
                <button
                  type="button"
                  disabled={disabled}
                  onClick={() => onRemove(f.name)}
                  aria-label={`${f.name} 빼기`}
                  className="text-caption font-semibold text-ink-2 underline underline-offset-2 hover:text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-track disabled:cursor-not-allowed disabled:opacity-45"
                >
                  빼기
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
