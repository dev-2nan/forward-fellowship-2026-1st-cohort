import type { Meta, StoryObj } from '@storybook/react-vite'
import { AgentProgress } from './AgentProgress'
import { Button } from './ui/Button'
import { Callout } from './ui/Callout'
import { FileDrop } from './FileDrop'

/* 4단계 밖에서 쓰는 상태: 3단계 파일 업로드와, 에이전트가 판정하는 동안의 처리 화면.
   파일 이름과 단계는 과제 자료의 실제 이름이고, 크기와 시각은 시안용 예시다. */

const meta = {
  title: '유기체/단계 상태',
  parameters: { layout: 'padded' },
  decorators: [(Story) => <div className="w-[720px]">{Story()}</div>],
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

/** 파일이 하나도 없을 때. 끌어 놓을 자리는 실선이다(점선은 "자료 없음" 전용). */
export const 업로드_빈_상태: Story = {
  render: () => <FileDrop files={[]} />,
}

/** 읽는 중 · 완료 · 실패가 섞인 상태. 실패한 파일은 숨기지 않고 원인과 할 일을 적는다. */
export const 업로드_진행: Story = {
  render: () => (
    <div className="grid gap-3">
      <FileDrop
        files={[
          { name: '입찰공고문(유의서 포함).hwp', format: 'HWP', size: '412KB', state: 'done', note: '요건 5건 추출' },
          { name: '제안요청서.hwpx', format: 'HWPX', size: '1.2MB', state: 'reading' },
          { name: '제출서식.hwp', format: 'HWP', size: '96KB', state: 'error', note: '암호가 걸린 파일 · 암호를 풀고 다시 올리세요' },
        ]}
      />
      <Callout kind="error" title="제출서식.hwp를 읽지 못했습니다" action={<Button>다시 올리기</Button>}>
        이 파일 없이도 판정은 진행되지만, 제출 서류 요건이 "자료 없음"으로 남습니다.
      </Callout>
    </div>
  ),
}

/** 분석 백엔드에 올리기 전: 파일은 아직 읽지 않았고(올릴 준비), 줄마다 "빼기"로 목록에서 뺄 수 있다.
 *  받지 않는 형식은 오류로 남고 올리지 않는다. 크기는 시안용 예시다. */
export const 업로드_올릴_준비: Story = {
  render: () => (
    <FileDrop
      onRemove={() => {}}
      files={[
        { name: '입찰공고문(유의서 포함).hwp', format: 'HWP', size: '412KB', state: 'ready', note: '수집기에서 받음' },
        { name: '제안요청서.hwpx', format: 'HWPX', size: '1.2MB', state: 'ready', note: '직접 올림' },
        { name: '제출서식 모음.zip', size: '52KB', state: 'error', note: '받지 않는 형식 · HWP, HWPX, PDF, DOCX, XLSX, TXT만' },
      ]}
    />
  ),
}

/** 분석 백엔드에 올리는 동안: 파일을 더하거나 뺄 수 없다. */
export const 업로드_올리는_중: Story = {
  render: () => (
    <FileDrop
      disabled
      onRemove={() => {}}
      files={[
        { name: '입찰공고문(유의서 포함).hwp', format: 'HWP', size: '412KB', state: 'ready', note: '수집기에서 받음' },
        { name: '제안요청서.hwpx', format: 'HWPX', size: '1.2MB', state: 'ready', note: '직접 올림' },
      ]}
    />
  ),
}

/** 에이전트가 판정하는 동안. 셀 수 있는 것(요건 수)만 세고, 지어낸 퍼센트나 남은 시간은 보여 주지 않는다. */
export const 에이전트_처리_중: Story = {
  render: () => (
    <AgentProgress
      title="에이전트가 요건을 대조하는 중"
      progress={{ done: 5, total: 9, unit: '요건' }}
      steps={[
        { time: '14:02', label: '공고 파일 읽기', detail: '파일 3개', state: 'done' },
        { time: '14:03', label: '요건 추출', detail: '입찰공고문 · 제안요청서', state: 'done' },
        { time: '14:04', label: '회사 자료와 대조', detail: '회사 자료 34건', state: 'current' },
        { label: '자료 간 충돌 확인', state: 'waiting' },
        { label: '요건별 판정', state: 'waiting' },
      ]}
    />
  ),
}

/** 진행 정도를 셀 수 없는 단계에서는 막대를 그리지 않는다. */
export const 에이전트_처리_중_막대_없음: Story = {
  render: () => (
    <AgentProgress
      title="공고 파일을 읽는 중"
      steps={[
        { time: '14:02', label: '파일 받기', detail: '파일 3개', state: 'done' },
        { label: '텍스트 추출', detail: 'HWP · HWPX', state: 'current' },
        { label: '요건 추출', state: 'waiting' },
      ]}
    />
  ),
}

/** 끝난 단계마다 오른쪽에 걸린 시간(took), 다 끝나면 머리에 전체 시간(total). 시각과 시간은 시안용 예시. */
export const 에이전트_처리_끝_걸린_시간: Story = {
  render: () => (
    <AgentProgress
      title="회사 자료 기초 정리"
      finished
      total="1분 33초"
      steps={[
        { time: '14:02', label: '파일 읽기', detail: '파일 42개 가운데 42개 읽음', took: '21초', state: 'done' },
        { time: '14:02', label: '코드 정리', detail: '카드 286개', took: '4초', state: 'done' },
        { time: '14:03', label: 'LLM 정리', detail: '요청 3개', took: '1분 7초', state: 'done' },
        { time: '14:03', label: '카드 저장', detail: '카드 312개', took: '1초', state: 'done' },
      ]}
    />
  ),
}
