import type { Meta, StoryObj } from '@storybook/react-vite'
import type { ReactNode } from 'react'

/* 파운데이션: DESIGN.md와 index.css(@theme)의 값을 눈으로 확인하는 스토리.
   색 값은 CSS 변수에서 읽으므로 토큰을 바꾸면 여기도 바뀐다. */

const meta = {
  title: '파운데이션/토큰',
  parameters: { layout: 'padded' },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

type Swatch = { token: string; use: string }

const GROUPS: { title: string; note: string; items: Swatch[] }[] = [
  {
    title: '면과 잉크',
    note: '그림자 없이 명도 단계로 깊이를 만든다: 앱 바(band) → 공고 머리(head) → 작업 영역(ground) 위 흰 칸(sheet).',
    items: [
      { token: 'band', use: '앱 바. 화면에서 유일하게 어두운 띠' },
      { token: 'head', use: '공고 머리: 운송장 칸 + 진행 노선' },
      { token: 'ground', use: '작업 영역 바탕' },
      { token: 'sheet', use: '흰 칸: 목록, 근거 패널, 결정 바' },
      { token: 'field', use: '표 머리, 판정 이유 칸' },
      { token: 'rule', use: '1px 괘선' },
      { token: 'rule-strong', use: '보조 버튼 테두리' },
      { token: 'ink', use: '본문, 제목, 주요 버튼' },
      { token: 'ink-2', use: '보조 글자, 라벨' },
      { token: 'ink-3', use: '메타 정보(시각, 위치)' },
    ],
  },
  {
    title: '추적',
    note: '주황은 추적에만 쓴다: 진행 노선, 현재 위치, 선택한 줄. 판정 상태에는 쓰지 않는다.',
    items: [
      { token: 'track', use: '진행 노선, 점' },
      { token: 'track-ink', use: '현재 단계 이름, 선택한 R번호' },
      { token: 'track-soft', use: '선택한 줄 바탕' },
    ],
  },
  {
    title: '판정 상태',
    note: '상태는 색 + 아이콘 + 글자를 함께 쓴다. 부적합만 바탕을 채운다.',
    items: [
      { token: 'ok', use: '적합' },
      { token: 'fail', use: '부적합' },
      { token: 'fail-soft', use: '부적합 도장 바탕' },
      { token: 'check', use: '확인 필요' },
      { token: 'missing', use: '자료 없음 (점선)' },
      { token: 'missing-soft', use: '출처 없음 칩 바탕' },
    ],
  },
]

function Section({ title, note, children }: { title: string; note: string; children: ReactNode }) {
  return (
    <section className="mb-8">
      <h2 className="text-lg font-bold text-ink">{title}</h2>
      <p className="mt-1 mb-3 max-w-2xl text-sm text-ink-2">{note}</p>
      {children}
    </section>
  )
}

function ColorCard({ token, use }: Swatch) {
  const value = getComputedStyle(document.documentElement).getPropertyValue(`--color-${token}`).trim()
  return (
    <div className="border border-rule bg-sheet">
      <div className="h-16 border-b border-rule" style={{ background: `var(--color-${token})` }} />
      <div className="px-3 py-2">
        <div className="font-mono text-[13px] font-semibold text-ink">--color-{token}</div>
        <div className="font-mono text-xs text-ink-3">{value}</div>
        <div className="mt-1 text-xs text-ink-2">{use}</div>
      </div>
    </div>
  )
}

export const 색상: Story = {
  render: () => (
    <div>
      {GROUPS.map((g) => (
        <Section key={g.title} title={g.title} note={g.note}>
          <div className="grid grid-cols-[repeat(auto-fill,minmax(180px,1fr))] gap-3">
            {g.items.map((s) => (
              <ColorCard key={s.token} {...s} />
            ))}
          </div>
        </Section>
      ))}
    </div>
  ),
}

const TYPE = [
  { name: 'Headline', spec: '17px · 700', className: 'text-[17px] font-bold', sample: '시민체감형 지역문제 탐사·AI 활용기획 리빙랩 프로젝트 운영' },
  { name: 'Title', spec: '15px · 600', className: 'text-[15px] font-semibold', sample: '해당 사업 관련 사업실적 (최근 3년)' },
  { name: 'Body', spec: '14px · 500', className: 'text-sm font-medium', sample: '공동수급체(컨소시엄) 형태 참여 불허' },
  { name: 'Body-sm', spec: '13px · 400', className: 'text-[13px]', sample: '기간이 다르면 실적증명서를 우선합니다.' },
  { name: 'Caption', spec: '12px · 400', className: 'text-xs text-ink-2', sample: '근거 3건 · 에이전트 판정' },
  { name: 'Label', spec: '11px · 500', className: 'text-[11px] font-medium text-ink-2', sample: '공고번호' },
  { name: 'Mono · 공고번호', spec: 'JetBrains Mono 19px · 600', className: 'font-mono text-[19px] font-semibold', sample: '2026-93' },
  { name: 'Mono · 금액·시각', spec: 'JetBrains Mono 15px', className: 'font-mono text-[15px] font-semibold', sample: '47,200,000 · 2026-11-02 11:00' },
]

export const 글자: Story = {
  render: () => (
    <Section title="글자 체계" note="글은 Pretendard 하나. 번호·금액·시각은 JetBrains Mono, 숫자는 전역 고정폭(tnum).">
      <div className="border border-rule bg-sheet">
        {TYPE.map((t) => (
          <div key={t.name} className="grid grid-cols-[180px_1fr] items-baseline gap-4 border-b border-rule px-4 py-3 last:border-b-0">
            <div>
              <div className="text-[13px] font-semibold text-ink">{t.name}</div>
              <div className="font-mono text-xs text-ink-3">{t.spec}</div>
            </div>
            <div className={`text-ink ${t.className}`}>{t.sample}</div>
          </div>
        ))}
      </div>
    </Section>
  ),
}

export const 형태: Story = {
  render: () => (
    <Section title="모서리와 선" note="그림자는 쓰지 않는다. 모서리는 도장 0px, 출처 칩 2px, 버튼 4px. 진행 노선의 점만 원.">
      <div className="flex flex-wrap items-end gap-8">
        {[
          ['0px · 판정 도장', 'rounded-none'],
          ['2px · 출처 칩', 'rounded-xs'],
          ['4px · 버튼', 'rounded-sm'],
          ['원 · 노선 점', 'rounded-full'],
        ].map(([label, r]) => (
          <div key={label} className="grid justify-items-start gap-2">
            <div className={`size-16 border-2 border-ink bg-sheet ${r}`} />
            <span className="font-mono text-xs text-ink-2">{label}</span>
          </div>
        ))}
      </div>
    </Section>
  ),
}
