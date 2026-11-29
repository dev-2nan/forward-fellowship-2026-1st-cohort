import type { Meta, StoryObj } from '@storybook/react-vite'
import { ArrowRight, FileText, RefreshCw } from 'lucide-react'
import { Button } from './Button'
import { Callout } from './Callout'
import { FormatTag } from './FormatTag'
import { TextField } from './TextField'

/* 기초 컴포넌트: 버튼, 입력칸, 형식 태그, 안내 줄. shadcn/ui 대신 이 서식 언어에 맞춘 자체 컴포넌트다. */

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

export const 형식_태그: Story = {
  render: () => (
    <div className="flex h-5 gap-2">
      {(['HWP', 'HWPX', 'PDF', 'DOCX', 'XLSX'] as const).map((f) => (
        <FormatTag key={f} format={f} standalone />
      ))}
    </div>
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
      <Callout kind="note" title="판정은 에이전트가 내립니다">
        자료끼리 값이 다를 때만 사람이 값을 승인하고, 승인한 값으로 에이전트가 다시 판정합니다.
      </Callout>
    </div>
  ),
}
