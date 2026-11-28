import type { Meta, StoryObj } from '@storybook/react-vite'
import { SourceChip } from './SourceChip'

const meta = {
  title: '원자/SourceChip',
  component: SourceChip,
  parameters: { backgrounds: { value: 'sheet' } },
  args: { source: { format: 'PDF', file: '통신대기업B_실적증명서', at: '1쪽' } },
} satisfies Meta<typeof SourceChip>

export default meta
type Story = StoryObj<typeof meta>

export const PDF_쪽: Story = {}

export const XLSX_셀: Story = {
  args: { source: { format: 'XLSX', file: '수행실적_정리_v3', at: '대학!A2:E11' } },
}

export const HWP_조항: Story = {
  args: { source: { format: 'HWP', file: '입찰공고문', at: '4-1 9번' } },
}

/** 출처가 없으면 칩을 빼지 않고 "출처 없음"을 점선으로 보여 준다. */
export const 출처_없음: Story = {
  args: { source: undefined },
}

/** 좁은 칸에서는 파일명은 지키고 위치만 줄인다. */
export const 좁은_칸: Story = {
  render: (args) => (
    <div className="w-44 overflow-hidden border border-dashed border-rule-strong p-2">
      <SourceChip {...args} source={{ format: 'HWPX', file: '제안요청서', at: '작성 요령 · 일반현황' }} />
    </div>
  ),
}
