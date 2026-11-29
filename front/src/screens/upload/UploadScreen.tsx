import { ArrowRight } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { FileDrop, type UploadFile } from '../../components/FileDrop'
import { BarNum, BarSep, StepBar, StepFrame, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { NumText } from '../../components/ui/NumText'
import { SourceChip } from '../../components/ui/SourceChip'
import { noticeFields, noticeFiles, requirements } from '../../data/mock/notice'
import { REQUIREMENT_GROUPS, type SourceRef } from '../../data/types'

const FORMATS: Record<string, SourceRef['format']> = { hwp: 'HWP', hwpx: 'HWPX', pdf: 'PDF', docx: 'DOCX', xlsx: 'XLSX' }

const kb = (bytes: number) => (bytes >= 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)}MB` : `${Math.max(1, Math.round(bytes / 1024))}KB`)

/** 더미 동작: 새로 끌어 놓은 파일을 읽는 척하는 시간. API가 붙으면 실제 업로드·추출로 바뀐다 */
const FAKE_READ_MS = 1200

type Props = { onNext?: () => void }

/** 3단계 공고 파일 업로드. 왼쪽은 올린 파일과 추출 결과, 오른쪽은 에이전트가 입찰공고문에서 읽어 낸 공고 정보와 요건 수.
 *  새로 끌어 놓은 파일은 아직 실제로 읽지 않는다(백엔드 연결 전). 그 사실을 파일 줄에 적는다. */
export function UploadScreen({ onNext }: Props) {
  const [files, setFiles] = useState<UploadFile[]>(() => noticeFiles.map((f) => ({ ...f })))
  const timers = useRef<number[]>([])
  useEffect(() => () => timers.current.forEach(clearTimeout), [])

  const add = (picked: File[]) => {
    const next: UploadFile[] = picked.map((f) => {
      const format = FORMATS[f.name.split('.').pop()?.toLowerCase() ?? '']
      return format
        ? { name: f.name, format, size: kb(f.size), state: 'reading' }
        : { name: f.name, size: kb(f.size), state: 'error', note: '받지 않는 형식 · HWP, HWPX, PDF, DOCX, XLSX만' }
    })
    setFiles((prev) => [...prev.filter((p) => !next.some((n) => n.name === p.name)), ...next])
    for (const f of next.filter((x) => x.state === 'reading')) {
      timers.current.push(
        window.setTimeout(() => {
          setFiles((prev) => prev.map((p) => (p.name === f.name ? { ...p, state: 'done', note: '더미 · 실제 추출은 백엔드 연결 후' } : p)))
        }, FAKE_READ_MS),
      )
    }
  }

  const reading = files.some((f) => f.state === 'reading')
  const failed = files.filter((f) => f.state === 'error')

  return (
    <StepFrame
      step="upload"
      note={`파일 ${files.length}개`}
      footer={
        <StepBar
          summary={
            <p>
              공고 파일 <BarNum>{files.length}</BarNum>개
              <BarSep />
              요건 <BarNum>{requirements.length}</BarNum>건 추출 · 회사 자료와 대조할 준비가 됐습니다
            </p>
          }
          actions={
            <Button variant="primary" disabled={reading} onClick={onNext} trailingIcon={<ArrowRight aria-hidden size={17} />}>
              적합 판정 시작
            </Button>
          }
        />
      }
    >
      <WorkArea layout="split">
        <div className="flex min-w-0 flex-col gap-3">
          <FileDrop files={files} onFiles={add} />
          {failed.map((f) => (
            <Callout key={f.name} kind="error" title={`${f.name}을(를) 읽지 못했습니다`}>
              {f.note}. 이 파일 없이도 판정은 진행되지만, 이 파일에서 나올 요건은 빠집니다.
            </Callout>
          ))}
        </div>
        <NoticeInfo />
      </WorkArea>
    </StepFrame>
  )
}

/** 에이전트가 입찰공고문에서 읽어 낸 공고 정보(라벨 · 값 · 출처)와 묶음별 추출 요건 수 */
function NoticeInfo() {
  return (
    <section aria-label="읽어 낸 공고 정보" className="flex min-h-0 flex-col self-start border border-rule bg-sheet">
      <header className="border-b border-rule px-5 py-3">
        <h2 className="text-headline font-bold text-ink">읽어 낸 공고 정보</h2>
        <p className="mt-0.5 text-caption text-ink-3">에이전트가 입찰공고문에서 읽은 값입니다. 위치를 눌러 원문과 대조하세요.</p>
      </header>
      <dl>
        {noticeFields.map((f) => (
          <div key={f.label} className="grid grid-cols-[88px_minmax(0,1fr)] gap-x-3 border-b border-rule px-5 py-2.5">
            <dt className="pt-0.5">
              <FieldLabel>{f.label}</FieldLabel>
            </dt>
            <dd className="flex min-w-0 flex-col items-start gap-1">
              <span className="text-body font-semibold text-ink">{f.mono ? <NumText text={f.value} /> : f.value}</span>
              <span className="block max-w-full min-w-0 overflow-hidden">
                <SourceChip source={f.source} />
              </span>
            </dd>
          </div>
        ))}
      </dl>
      <div className="bg-field px-5 py-3">
        <FieldLabel>추출한 요건</FieldLabel>
        <div className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-body text-ink">
          {REQUIREMENT_GROUPS.map((g) => (
            <span key={g}>
              {g} <span className="font-mono font-semibold">{requirements.filter((r) => r.group === g).length}</span>
            </span>
          ))}
          <span className="text-ink-2">
            · 합계 <span className="font-mono font-semibold text-ink">{requirements.length}</span>건
          </span>
        </div>
      </div>
    </section>
  )
}
