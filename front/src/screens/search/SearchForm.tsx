import { LoaderCircle, Search } from 'lucide-react'
import { useState } from 'react'
import { useSettingsModal } from '../../app/settingsModal'
import { Button } from '../../components/ui/Button'
import { FieldLabel } from '../../components/ui/FieldLabel'
import { TextField } from '../../components/ui/TextField'
import { NOTICE_KINDS, type NoticeKind, type SearchQuery } from '../../data/types'
import { fromForm, type QueryForm, toForm } from './query'

/** 키 만료가 이 날수 안으로 다가오면 1단계에서 알린다 */
const KEY_WARN_DAYS = 30

const SOURCES: { id: SearchQuery['source']; label: string; hint: string }[] = [
  { id: 'g2b', label: '나라장터', hint: '진행중 입찰공고 · API 키 필요' },
  { id: 'demo', label: '데모 (가상 공고)', hint: '키 없이 시연 · 수집기의 가상 데이터' },
]

type Props = {
  initial: SearchQuery
  busy: boolean
  /** 나라장터 API 키가 수집기에 없으면 false. 모르면 undefined */
  hasKey?: boolean
  /** 키 만료까지 남은 날(만료일을 넣었을 때만) */
  keyDaysLeft?: number
  onSearch: (q: SearchQuery) => void
}

/** 검색 조건 칸: 플랫폼, 포함 · 제외 키워드, 검색 공고 수, 조회 기간, 업무구분. 값은 수집기(collector/)의 검색 조건과 같다. */
export function SearchForm({ initial, busy, hasKey, keyDaysLeft, onSearch }: Props) {
  const { openSettings } = useSettingsModal()
  const [form, setForm] = useState<QueryForm>(() => toForm(initial))
  const [errors, setErrors] = useState<ReturnType<typeof fromForm>['errors']>({})
  const set = <K extends keyof QueryForm>(key: K, value: QueryForm[K]) => setForm((prev) => ({ ...prev, [key]: value }))
  const toggleKind = (k: NoticeKind) => set('kinds', form.kinds.includes(k) ? form.kinds.filter((x) => x !== k) : [...form.kinds, k])

  const submit = () => {
    const r = fromForm(form)
    setErrors(r.errors)
    if (r.query) onSearch(r.query)
  }

  return (
    <section aria-label="검색 조건" className="flex min-h-0 flex-col self-start border border-rule bg-sheet">
      <header className="border-b border-rule px-5 py-3">
        <h2 className="text-headline font-bold text-ink">검색 조건</h2>
        <p className="mt-0.5 text-caption text-ink-3">진행중(마감 전) 공고만 찾습니다. 공고명에 키워드가 들어간 공고를 최근 것부터 찾습니다.</p>
      </header>
      <form
        className="flex flex-col gap-4 px-5 py-4"
        onSubmit={(e) => {
          e.preventDefault()
          submit()
        }}
      >
        <fieldset className="flex flex-col gap-1.5">
          <legend className="mb-1.5">
            <FieldLabel inline>플랫폼</FieldLabel>
          </legend>
          {SOURCES.map((s) => (
            <label key={s.id} className="flex cursor-pointer items-center gap-2 text-body text-ink">
              <input type="radio" name="source" className="size-4 accent-track" checked={form.source === s.id} onChange={() => set('source', s.id)} />
              <span className="font-semibold">{s.label}</span>
              <span className="text-caption text-ink-3">{s.hint}</span>
            </label>
          ))}
          {/* 키는 설정 › 공고 수집 탭에서 넣는다(수집기 자체 화면은 쓰지 않음) */}
          {form.source === 'g2b' && hasKey === false && (
            <div className="flex items-center gap-3">
              <p className="text-caption font-semibold text-fail">나라장터 API 키가 없습니다.</p>
              <Button onClick={() => openSettings('collect')}>설정에서 키 넣기</Button>
            </div>
          )}
          {form.source === 'g2b' && hasKey && keyDaysLeft !== undefined && keyDaysLeft <= KEY_WARN_DAYS && (
            <div className="flex items-center gap-3">
              <p className="text-caption font-semibold text-fail">
                {keyDaysLeft <= 0 ? '나라장터 API 키가 만료됐습니다.' : `나라장터 API 키 만료까지 ${keyDaysLeft}일 남았습니다.`}
              </p>
              <Button onClick={() => openSettings('collect')}>설정에서 확인</Button>
            </div>
          )}
        </fieldset>
        <TextField
          label="포함 키워드 (쉼표로 여러 개)"
          value={form.include}
          onChange={(e) => set('include', e.target.value)}
          hint="하나라도 공고명에 있으면 찾습니다. 띄어 쓴 단어는 모두 들어간 공고(예: AI 교육 → AI교육, AI 역량 교육)."
          error={errors.include}
        />
        <TextField
          label="제외 키워드 (쉼표로 여러 개)"
          value={form.exclude}
          onChange={(e) => set('exclude', e.target.value)}
          hint="하나라도 공고명에 있으면 뺍니다. 예: AI로 찾으면 걸리는 조류인플루엔자 공고"
        />
        <div className="grid grid-cols-2 gap-3">
          <TextField label="검색 공고 수" type="number" min={1} max={500} mono value={form.maxCount} onChange={(e) => set('maxCount', e.target.value)} error={errors.maxCount} />
          <TextField label="조회 기간(일)" type="number" min={1} max={365} mono value={form.lookbackDays} onChange={(e) => set('lookbackDays', e.target.value)} error={errors.lookbackDays} />
        </div>
        <fieldset>
          <legend className="mb-1.5">
            <FieldLabel inline>업무구분</FieldLabel>
          </legend>
          <div className="flex flex-wrap gap-x-4 gap-y-1.5">
            {NOTICE_KINDS.map((k) => (
              <label key={k} className="flex cursor-pointer items-center gap-1.5 text-body text-ink">
                <input type="checkbox" className="size-4 accent-track" checked={form.kinds.includes(k)} onChange={() => toggleKind(k)} />
                {k}
              </label>
            ))}
          </div>
          <p className={`mt-1 text-caption ${errors.kinds ? 'font-semibold text-fail' : 'text-ink-3'}`}>
            {errors.kinds ?? '기타: 대학 산학협력단 · 병원 · 재단 등 국가계약법 밖 기관. 교육 위탁용역이 꽤 있습니다.'}
          </p>
        </fieldset>
        <Button
          type="submit"
          disabled={busy}
          className="self-start"
          icon={busy ? <LoaderCircle aria-hidden size={16} className="animate-spin" /> : <Search aria-hidden size={16} />}
        >
          {busy ? '찾는 중' : '검색'}
        </Button>
      </form>
    </section>
  )
}
