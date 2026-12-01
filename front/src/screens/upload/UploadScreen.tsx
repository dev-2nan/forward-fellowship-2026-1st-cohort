import { ArrowRight } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { fileFormat, kb } from '../../app/format'
import { FileDrop, type UploadFile } from '../../components/FileDrop'
import { BarNum, BarSep, StepBar, StepFrame, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { FieldRow } from '../../components/ui/FieldRow'
import { NumText } from '../../components/ui/NumText'
import { SourceChip } from '../../components/ui/SourceChip'
import { notice, noticeFields, noticeFiles, requirements } from '../../data/mock/notice'
import { REQUIREMENT_GROUPS, type ReceivedFile } from '../../data/types'

/** 더미 동작: 새로 끌어 놓은 파일을 읽는 척하는 시간. API가 붙으면 실제 업로드·추출로 바뀐다 */
const FAKE_READ_MS = 1200

const UNSUPPORTED = '받지 않는 형식 · HWP, HWPX, PDF, DOCX, XLSX만'

type Props = {
  /** 2단계에서 수집기가 받아 둔 공고 파일. 있으면 예시 파일 대신 이 파일로 시작한다 */
  received?: ReceivedFile[]
  onNext?: () => void
}

/** 3단계 공고 파일 업로드. 왼쪽은 올린 파일과 추출 결과, 오른쪽은 에이전트가 입찰공고문에서 읽어 낸 공고 정보와 요건 수.
 *  새로 끌어 놓은 파일은 아직 실제로 읽지 않는다(백엔드 연결 전). 그 사실을 파일 줄에 적는다. */
export function UploadScreen({ received, onNext }: Props) {
  const [files, setFiles] = useState<UploadFile[]>(() =>
    received
      ? received.map((f): UploadFile => {
          // 직접 끌어 놓은 파일(add)과 같은 규칙: 받지 않는 형식(zip, pptx 등)은 완료가 아니라 오류로 둔다
          const format = fileFormat(f.name)
          return format
            ? { name: f.name, format, size: kb(f.size), state: 'done', note: '수집기에서 받음 · 추출은 백엔드 연결 후(더미)' }
            : { name: f.name, size: kb(f.size), state: 'error', note: UNSUPPORTED }
        })
      : noticeFiles.map((f) => ({ ...f })),
  )
  const timers = useRef<number[]>([])
  useEffect(() => () => timers.current.forEach(clearTimeout), [])

  const add = (picked: File[]) => {
    const next: UploadFile[] = picked.map((f) => {
      const format = fileFormat(f.name)
      return format
        ? { name: f.name, format, size: kb(f.size), state: 'reading' }
        : { name: f.name, size: kb(f.size), state: 'error', note: UNSUPPORTED }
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
          {received && (
            <Callout kind="note" title="2단계에서 받은 파일입니다">
              오른쪽 공고 정보와 4·5단계 판정 · 보고서는 아직 {notice.sampleLabel} 데이터입니다. 백엔드(bidkit)가 연결되면 이 파일에서 읽은 값으로 바뀝니다.
            </Callout>
          )}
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
          <FieldRow key={f.label} label={f.label}>
            <span className="font-semibold">{f.mono ? <NumText text={f.value} /> : f.value}</span>
            <span className="block max-w-full min-w-0 overflow-hidden">
              <SourceChip source={f.source} />
            </span>
          </FieldRow>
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
