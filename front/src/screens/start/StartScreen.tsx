import { ArrowRight, History } from 'lucide-react'
import { STEPS } from '../../app/steps'
import { PageFrame } from '../../components/PageFrame'
import { StepBar, WorkArea } from '../../components/StepFrame'
import { Button } from '../../components/ui/Button'
import { Callout } from '../../components/ui/Callout'
import { FieldRow } from '../../components/ui/FieldRow'
import { FormatTag } from '../../components/ui/FormatTag'
import type { SourceRef } from '../../data/types'

const FORMATS: ReadonlyArray<SourceRef['format']> = ['HWP', 'HWPX', 'PDF', 'DOCX', 'XLSX']

type Props = {
  /** 1단계 공고 탐색으로 시작 */
  onSearch: () => void
  /** 1·2단계를 건너뛰고 3단계 파일 업로드로 바로 시작 */
  onUpload: () => void
  /** 지난 분석 기록으로 이동 */
  onHistory: () => void
}

/** 공고 분석 시작 선택 화면(#/start). 앱 바 "공고 분석"과 기본 진입 화면.
 *  나라장터에서 공고를 찾는 1단계 흐름과, 이미 보유한 파일을 바로 올리는 3단계 흐름을 나란히 두고 고른다. */
export function StartScreen({ onSearch, onUpload, onHistory }: Props) {
  return (
    <PageFrame
      title="공고 분석"
      description="어느 단계부터 시작할지 고르세요. 나라장터에서 공고를 찾아 시작하거나, 이미 갖고 있는 공고 파일을 바로 올려 판정할 수 있습니다."
      figure={{ label: '시작 방식', value: '1단계 · 3단계' }}
      footer={
        <StepBar
          summary={
            <p>
              이전에 분석하던 공고를 이어서 보려면 <strong className="font-semibold text-ink">분석 기록</strong>에서 열 수 있습니다.
            </p>
          }
          actions={
            <Button onClick={onHistory} icon={<History aria-hidden size={15} />}>
              분석 기록 보기
            </Button>
          }
        />
      }
    >
      <WorkArea layout="page" className="[scrollbar-gutter:stable]">
        <div className="flex w-full min-w-0 flex-col gap-3">
          <Callout kind="note" title="어느 방식으로 시작해도 판정과 보고서는 같습니다">
            1단계에서 찾아 받은 파일이나 3단계에서 직접 올린 파일 모두 같은 기준(팀 설정)으로 적합 판정을 내리고, 결과는 분석 기록에 함께 저장됩니다.
          </Callout>
          <div className="grid w-full min-w-0 grid-cols-2 gap-3">
          {/* 좌측: 1단계부터 시작 */}
          <article aria-labelledby="start-search-title" className="flex flex-col border border-rule bg-sheet">
            <header className="border-b border-rule px-5 py-4">
              <span className="inline-flex items-center gap-1.5 border border-rule bg-field px-2 py-0.5 font-mono text-label font-semibold text-ink-2">
                <span aria-hidden className="size-2 rounded-full bg-track" />
                1 → 5단계 전체 진행
              </span>
              <h2 id="start-search-title" className="mt-2 text-headline font-bold text-ink">
                1단계부터 시작 · 공고 탐색
              </h2>
              <p className="mt-0.5 text-body-sm text-ink-2">나라장터에서 키워드로 공고를 찾고 첨부파일까지 내려받을 때</p>
            </header>
            <MiniRoute startIndex={0} notes={['여기서 시작', '첨부 받기', '파일 연결', 'AI 분석', 'PDF 출력']} />
            <dl className="flex-1 px-5 py-2">
              <FieldRow label="이런 경우에 추천">이번 주 새로 뜬 공고를 조건으로 검색해 후보를 추린 뒤 분석하고 싶을 때</FieldRow>
              <FieldRow label="진행 내용">나라장터 공고 검색 → 원문 · 첨부 확인 및 내려받기 → 자동 파일 연결 → 적합 판정</FieldRow>
              <FieldRow label="필요한 준비">공고 수집기 실행 (API 키가 없으면 데모 공고로 흐름 확인 가능)</FieldRow>
            </dl>
            <div className="flex items-center justify-end border-t border-rule bg-field px-5 py-3">
              <Button variant="primary" onClick={onSearch} trailingIcon={<ArrowRight aria-hidden size={17} />}>
                1단계 공고 탐색 시작
              </Button>
            </div>
          </article>

          {/* 우측: 3단계부터 시작 */}
          <article aria-labelledby="start-upload-title" className="flex flex-col border border-rule bg-sheet">
            <header className="border-b border-rule px-5 py-4">
              <span className="inline-flex items-center gap-1.5 border border-rule bg-field px-2 py-0.5 font-mono text-label font-semibold text-ink-2">
                <span aria-hidden className="size-2 rounded-full bg-track" />
                3 → 5단계 바로 진행
              </span>
              <h2 id="start-upload-title" className="mt-2 text-headline font-bold text-ink">
                3단계부터 시작 · 파일 바로 업로드
              </h2>
              <p className="mt-0.5 text-body-sm text-ink-2">공고문 · 제안요청서 파일을 이미 PC에 갖고 있을 때</p>
            </header>
            <MiniRoute startIndex={2} notes={['건너뜀', '건너뜀', '여기서 시작', 'AI 분석', 'PDF 출력']} />
            <dl className="flex-1 px-5 py-2">
              <FieldRow label="이런 경우에 추천">메일 · 메신저로 받았거나 나라장터 외 경로에서 직접 내려받은 공고 파일을 바로 판정할 때</FieldRow>
              <FieldRow label="받는 파일 형식">
                <span className="inline-flex flex-wrap gap-1.5">
                  {FORMATS.map((f) => (
                    <FormatTag key={f} format={f} standalone />
                  ))}
                </span>
              </FieldRow>
              <FieldRow label="필요한 준비">
                <strong className="font-semibold text-ink">공고 수집기 없이 바로 시작</strong> (분석 백엔드 · 회사 자료 기초 정리만 준비되면 됨)
              </FieldRow>
            </dl>
            <div className="flex items-center justify-end border-t border-rule bg-field px-5 py-3">
              <Button onClick={onUpload} trailingIcon={<ArrowRight aria-hidden size={15} />}>
                3단계 파일 업로드 시작
              </Button>
            </div>
          </article>
          </div>
        </div>
      </WorkArea>
    </PageFrame>
  )
}

/** 카드 안 미니 5단계 노선. TrackBar 와 같은 점 · 선 문법으로 어느 단계부터 시작하는지 보여 준다 */
function MiniRoute({ startIndex, notes }: { startIndex: number; notes: readonly string[] }) {
  return (
    <ol aria-label="진행 단계 안내" className="grid grid-cols-5 border-b border-rule bg-head px-5 py-3">
      {STEPS.map((s, i) => {
        const isStart = i === startIndex
        const isSkipped = i < startIndex
        const first = i === 0
        const last = i === STEPS.length - 1
        return (
          <li key={s.key} className="min-w-0">
            <div className="flex h-3 items-center" aria-hidden>
              <span className={`-ml-2.5 h-[3px] w-2.5 ${first ? '' : 'bg-ink/20'}`} />
              <span
                className={`size-2.5 shrink-0 rounded-full border-2 ${
                  isStart ? 'border-track bg-track' : isSkipped ? 'border-dashed border-missing bg-transparent' : 'border-ink/45 bg-transparent'
                }`}
              />
              <span className={`-mr-2.5 h-[3px] flex-1 ${last ? '' : 'bg-ink/20'}`} />
            </div>
            <div className="mt-1.5 flex items-center gap-1 text-caption font-semibold">
              <span className={`font-mono ${isSkipped ? 'text-ink-3' : 'text-ink-2'}`}>{i + 1}</span>
              <span className={isStart ? 'text-track-ink' : isSkipped ? 'text-ink-3' : 'text-ink'}>{s.label}</span>
            </div>
            <p className="mt-0.5 text-label text-ink-3">{notes[i]}</p>
          </li>
        )
      })}
    </ol>
  )
}
