// 디자인 규칙 위반 검사. 규칙 원문은 ../DESIGN.md, 요약은 ../AGENTS.md "반드시 지킬 규칙".
//   node scripts/design-lint.mjs   → 위반이 있으면 파일:줄과 함께 출력하고 실패(exit 1)한다
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { dirname, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const src = join(root, 'src')

// [이름, 정규식, 고치는 법]
const RULES = [
  ['hex 색', /#[0-9a-fA-F]{3,8}\b/, '토큰 클래스(bg-sheet, text-ink-2 …)를 쓴다'],
  ['임의 글자 크기', /\btext-\[\d+(?:\.\d+)?(?:px|rem)\]/, 'text-headline · text-title · text-body · text-body-sm · text-caption · text-label · text-code'],
  ['Tailwind 기본 글자 크기', /(?<![\w-])text-(?:xs|sm|base|lg|xl|[2-9]xl)\b/, '글자 토큰 이름을 쓴다'],
  ['그림자', /(?<![\w-])shadow(?:-[\w/[\]]+)?(?=[\s'"`}]|$)/, '그림자 대신 명도 단계와 1px 괘선'],
  ['큰 모서리', /(?<![\w-])rounded-(?:md|lg|xl|[2-3]xl)\b/, 'rounded-none · rounded-xs(2px) · rounded-sm(4px)'],
  ['약한 조작 경계', /(?<![\w-])border-rule-strong\b/, '버튼·입력칸 테두리는 border-control'],
]

const files = []
const walk = (dir) => {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name)
    if (statSync(p).isDirectory()) walk(p)
    else if (/\.(tsx|ts)$/.test(name)) files.push(p)
  }
}
walk(src)

let count = 0
for (const file of files) {
  const lines = readFileSync(file, 'utf8').split(/\r?\n/)
  lines.forEach((line, i) => {
    // 주석 줄과 "design-lint-disable-line" 이 붙은 줄은 건너뛴다
    const code = line.trim()
    if (code.startsWith('//') || code.startsWith('*') || code.startsWith('/*') || line.includes('design-lint-disable-line')) return
    for (const [name, re, fix] of RULES) {
      const m = line.match(re)
      if (!m) continue
      count++
      console.error(`${relative(root, file)}:${i + 1}  ${name} "${m[0]}" → ${fix}`)
    }
  })
}

if (count) {
  console.error(`\n디자인 규칙 위반 ${count}건. 예외가 꼭 필요하면 그 줄에 design-lint-disable-line 주석과 이유를 남긴다.`)
  process.exit(1)
}
console.log(`디자인 규칙 위반 없음 (파일 ${files.length}개)`)
