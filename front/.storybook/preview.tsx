import type { Preview } from '@storybook/react-vite'
import '../src/index.css'

const preview: Preview = {
  parameters: {
    layout: 'padded',
    backgrounds: {
      options: {
        ground: { name: '작업 영역 (ground)', value: '#f3f4f6' },
        sheet: { name: '흰 칸 (sheet)', value: '#ffffff' },
        head: { name: '공고 머리 (head)', value: '#f0eeea' },
      },
    },
    controls: {
      matchers: {
        color: /(background|color)$/i,
        date: /Date$/i,
      },
    },
    a11y: {
      // 'todo': 접근성 위반을 테스트 화면에만 표시. 'error'로 바꾸면 CI에서 실패 처리
      test: 'todo',
    },
  },
  initialGlobals: {
    backgrounds: { value: 'ground' },
  },
}

export default preview
