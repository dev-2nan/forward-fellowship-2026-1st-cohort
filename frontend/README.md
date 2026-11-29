# frontend

정부사업 공고 추적 업무 도구의 화면. 공고 요건마다 에이전트가 내린 판정의 근거와 출처를 보여 주고,
자료끼리 값이 다를 때 사람이 값을 승인한다. 지금은 디자인 시스템과 4단계(적합 판정) 화면까지 있다.

## 실행

```bash
npm install
npm run dev         # 앱: http://localhost:5173
                    # 디자인 시스템 문서: http://localhost:5173/design-system/index.html
npm run storybook   # 컴포넌트 카탈로그: http://localhost:6006
```

## 문서

| 보고 싶은 것 | 어디 |
|---|---|
| 디자인 시스템 한눈에 보기 | `design-system/index.html` (dev 서버에서 열기) |
| 컴포넌트를 상태별로 눌러 보기 | Storybook |
| 규칙의 정본과 그렇게 정한 이유 | `../DESIGN.md` |
| 제품의 목적과 원칙 | `../PRODUCT.md` |
| AI 에이전트용 작업 지침 | `AGENTS.md` (`CLAUDE.md` 가 가져온다) |

## 검사

```bash
npm run build   # 토큰 불일치 · 디자인 규칙 위반 · 타입 오류가 있으면 실패한다
npm run lint
```

토큰(색·글자 크기)은 `src/index.css` 의 `@theme` 에서만 바꾸고, `npm run tokens` 로 문서에 반영한다.

스택: React 19 · Vite · TypeScript · Tailwind CSS v4 · Storybook 10.
