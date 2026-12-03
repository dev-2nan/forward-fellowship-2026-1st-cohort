import type { Meta, StoryObj } from '@storybook/react-vite'
import { ArrowRight, FileText, FolderOpen, RefreshCw } from 'lucide-react'
import { useState } from 'react'
import { Button } from './Button'
import { Callout } from './Callout'
import { FieldLabel } from './FieldLabel'
import { FieldRow } from './FieldRow'
import { FormatTag } from './FormatTag'
import { NumText } from './NumText'
import { StateText } from './StateText'
import { Tabs } from './Tabs'
import { TextField } from './TextField'

/* 기초 컴포넌트: 버튼, 입력칸, 탭, 라벨, 상태 글자, 숫자 글, 형식 태그, 안내 줄.
   shadcn/ui 대신 이 서식 언어에 맞춘 자체 컴포넌트다. */

function TabsDemo() {
  const [v, setV] = useState<'a' | 'b' | 'c'>('a')
  return (
    <div className="w-[480px]">
      <Tabs
        label="예시 탭"
        value={v}
        onChange={setV}
        items={[
          { key: 'a', label: '검증', count: 3 },
          { key: 'b', label: '비검증', count: 7 },
          { key: 'c', label: '지난 제안서' },
        ]}
      />
      <p className="mt-2 text-caption text-ink-3">탭을 누르거나, 탭에 포커스를 두고 ← → Home End 로 옮긴다.</p>
    </div>
  )
}

/** 밑줄 탭. 방향키로 이동하며 바로 고른다(WAI-ARIA 탭 패턴). */
export const 탭: Story = { render: () => <TabsDemo /> }

/** 11px 칸 라벨(default)과 한 단계 낮은 소제목(dim) */
export const 칸_라벨: Story = {
  render: () => (
    <div className="flex gap-8">
      <div>
        <FieldLabel>공고번호</FieldLabel>
        <div className="text-title font-semibold text-ink">단천산 제2026-93호</div>
      </div>
      <div>
        <FieldLabel tone="dim">공고 요구</FieldLabel>
        <div className="text-body text-ink">해당 사업과 관련이 있는 사업실적(최근 3년)을 제시</div>
      </div>
    </div>
  ),
}

/** 판정 도장보다 가벼운 항목 상태 글자 */
export const 상태_글자: Story = {
  render: () => (
    <div className="flex gap-4">
      <StateText tone="ok">증빙 있음</StateText>
      <StateText tone="check">값 충돌</StateText>
      <StateText tone="missing">자료 없음</StateText>
      <StateText tone="plain">참고용</StateText>
      <StateText tone="dim">작성할 것</StateText>
    </div>
  ),
}

/** 숫자만 고정폭. 한글까지 고정폭이면 글자 사이가 벌어진다 */
export const 숫자_글: Story = {
  render: () => (
    <div className="grid gap-2 text-title font-semibold text-ink">
      <span>
        <NumText text="24,000,000원 (부가세 별도) · 2025-11-03 ~ 2025-11-07" />
      </span>
      <span className="font-mono">24,000,000원 (부가세 별도) · 2025-11-03 ~ 2025-11-07</span>
      <span className="text-caption font-normal text-ink-3">위: NumText · 아래: 전체 고정폭(쓰지 않는다)</span>
    </div>
  ),
}

const meta = {
  title: '원자/기초 컨트롤',
  parameters: { backgrounds: { value: 'sheet' } },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

/** 주요 버튼은 화면마다 하나. 보조 버튼 경계는 control(3:1 이상). */
export const 버튼: Story = {
  render: () => (
    <div className="flex flex-col gap-4">
      <div className="flex items-center gap-3">
        <Button variant="primary" trailingIcon={<ArrowRight aria-hidden size={17} />}>
          참여 판단 보고서로
        </Button>
        <Button variant="primary" disabled trailingIcon={<ArrowRight aria-hidden size={17} />}>
          참여 판단 보고서로
        </Button>
      </div>
      <div className="flex items-center gap-3">
        <Button icon={<FileText aria-hidden size={16} />}>원문 열기</Button>
        <Button disabled icon={<FileText aria-hidden size={16} />}>
          원문 열기
        </Button>
      </div>
    </div>
  ),
}

export const 입력칸: Story = {
  render: () => (
    <div className="grid w-[360px] gap-4">
      <TextField label="값" mono defaultValue="2022-11-01 ~ 2023-08-31" />
      <TextField label="사유" placeholder="예: 발주처에 전화로 확인" hint="출처가 없는 값은 사유가 출처 대신 기록됩니다." />
      <TextField label="사유" error="사유를 입력하세요. 출처 대신 기록됩니다." />
      <TextField label="공고번호" mono disabled defaultValue="단천산 제2026-93호" />
    </div>
  ),
}

/** 입력칸 옆 보조 버튼(trailing)과 확인 문구(confirm). 설정 화면의 폴더 칸이 쓴다. 경로는 예시. */
export const 입력칸_옆_버튼: Story = {
  render: () => (
    <div className="grid w-[560px] gap-4">
      <TextField label="자료 폴더" mono placeholder="폴더를 고르거나 경로를 붙여 넣어 주세요" hint="회사 자료 원문이 들어 있는 폴더예요." trailing={<Button icon={<FolderOpen aria-hidden size={15} />}>폴더 고르기</Button>} />
      <TextField label="자료 폴더 · 회사 사내 자료 경로" mono defaultValue="C:\회사자료" hint="회사 사내 자료 원문이 들어 있는 상위 폴더예요." confirm="폴더 있음" trailing={<Button icon={<FolderOpen aria-hidden size={15} />}>폴더 고르기</Button>} />
      <TextField label="회사 자료 하위 폴더" mono prefix="자료 폴더 / 03_회사자료 /" defaultValue="실적증명" />
      <TextField label="자료 폴더" mono defaultValue="C:\없는폴더" error="이 경로에서 폴더를 찾지 못했어요. 경로를 다시 확인해 주세요." trailing={<Button icon={<FolderOpen aria-hidden size={15} />}>폴더 고르기</Button>} />
    </div>
  ),
}

export const 형식_태그: Story = {
  render: () => (
    <div className="flex h-5 gap-2">
      {(['HWP', 'HWPX', 'PDF', 'DOCX', 'XLSX', 'XLSM', 'TXT', 'ZIP'] as const).map((f) => (
        <FormatTag key={f} format={f} standalone />
      ))}
    </div>
  ),
}

/** 받지 않는 형식(pptx 등). 형식을 지어 붙이지 않고 점선 "?"(없음)로 그린다. */
export const 형식_태그_모르는_형식: Story = {
  render: () => (
    <div className="flex h-5 gap-2">
      <FormatTag standalone />
    </div>
  ),
}

/** 라벨 · 값 줄. 3단계 "읽어 낸 공고 정보"와 2단계 "고른 공고" 칸이 함께 쓴다. 값은 과제 자료의 예시 공고. */
export const 라벨_값_줄: Story = {
  render: () => (
    <dl className="w-[460px] border border-rule bg-sheet">
      <FieldRow label="공고번호">
        <span className="font-mono font-semibold">R26BK01865066-000</span>
      </FieldRow>
      <FieldRow label="공고기관">유한대학 산학협력단</FieldRow>
      <FieldRow label="공고일시">
        <span className="text-ink-3">공고일 없음</span>
      </FieldRow>
    </dl>
  ),
}

/** 빈 상태 · 시스템 오류 · 안내. 무엇이 비었는지와 다음에 할 일을 함께 적는다. 오류는 빨강이지만 도장 모양은 쓰지 않는다. */
export const 안내_줄: Story = {
  render: () => (
    <div className="grid w-[640px] gap-3">
      <Callout kind="empty" title="이 공고와 맞는 지난 제안서가 없습니다">
        교육 용역 제안서 2건을 찾았지만 리빙랩 운영 실적은 없습니다. 비어 있는 채로 보고서에 표시됩니다.
      </Callout>
      <Callout kind="error" title="제출서식.hwp를 읽지 못했습니다" action={<Button icon={<RefreshCw aria-hidden size={14} />}>다시 읽기</Button>}>
        암호가 걸린 파일입니다. 암호를 푼 파일을 다시 올리세요.
      </Callout>
      <Callout kind="note" title="판정은 AI가 내립니다">
        자료끼리 값이 다를 때만 사람이 값을 승인하고, 승인한 값으로 AI가 다시 판정합니다.
      </Callout>
    </div>
  ),
}
