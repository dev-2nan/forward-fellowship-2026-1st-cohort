// 토큰 동기화. 정본은 src/index.css 의 @theme 이다.
//   node scripts/tokens.mjs          → design-system/ds.css 의 :root 와 DESIGN.md frontmatter 의 colors 를 다시 쓴다
//   node scripts/tokens.mjs --check  → 다르면 어디가 다른지 출력하고 실패(exit 1)한다
import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const paths = {
  theme: resolve(root, 'src/index.css'),
  ds: resolve(root, 'design-system/ds.css'),
  design: resolve(root, '../DESIGN.md'),
}
const check = process.argv.includes('--check')

// 이 레포의 파일은 CRLF 다. LF 로 읽어 처리하고, 쓸 때 원래 줄바꿈으로 되돌린다
const CRLF = String.fromCharCode(13, 10)
const LF = String.fromCharCode(10)
const read = (p) => {
  const raw = readFileSync(p, 'utf8')
  return { text: raw.split(CRLF).join(LF), eol: raw.includes(CRLF) ? CRLF : LF }
}
const must = (cond, msg) => {
  if (!cond) {
    console.error(msg)
    process.exit(2)
  }
}

// 1. 정본 읽기
const css = read(paths.theme).text
const theme = css.match(/@theme\s*\{([\s\S]*?)\n\}/)?.[1]
must(theme, 'index.css 에서 @theme 블록을 찾지 못했습니다')
const vars = [...theme.replace(/\/\*[\s\S]*?\*\//g, '').matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)].map(([, k, v]) => [k, v.trim()])
const colors = vars.filter(([k]) => k.startsWith('--color-'))
const text = vars.filter(([k]) => k.startsWith('--text-'))
const fonts = vars.filter(([k]) => k.startsWith('--font-'))
const radius = vars.filter(([k]) => k.startsWith('--radius-'))

const hexToRgb = (hex) => {
  const n = parseInt(hex.slice(1), 16)
  return `${(n >> 16) & 255} ${(n >> 8) & 255} ${n & 255}`
}
const ink = colors.find(([k]) => k === '--color-ink')[1]

// 2. ds.css 의 :root 블록 생성
const START = '/* tokens:start — scripts/tokens.mjs 가 src/index.css 에서 생성한다. 손으로 고치지 않는다. */'
const END = '/* tokens:end */'
const line = ([k, v]) => `  ${k}: ${v};`
const dsBlock = [
  START,
  ':root {',
  ...fonts.map(line),
  '',
  ...colors.map(line),
  '',
  `  --ink-20: rgb(${hexToRgb(ink)} / 0.2);`,
  `  --ink-45: rgb(${hexToRgb(ink)} / 0.45);`,
  '',
  ...text.map(line),
  '',
  ...radius.map(line),
  '}',
  END,
].join(LF)

const ds = read(paths.ds)
const dsOld = ds.text
const MARKED = /\/\* tokens:start[\s\S]*?\/\* tokens:end \*\//
const hasMarkers = MARKED.test(dsOld)
must(hasMarkers || /:root\s*\{/.test(dsOld), 'ds.css 에서 :root 블록을 찾지 못했습니다')
const dsNew = hasMarkers ? dsOld.replace(MARKED, dsBlock) : dsOld.replace(/:root\s*\{[\s\S]*?\n\}/, dsBlock)

// 3. DESIGN.md frontmatter 의 colors 블록 생성
const COLORS_BLOCK = /^colors:\n(?: {2}.+\n)+/m
const yamlColors = ['colors:', ...colors.map(([k, v]) => `  ${k.replace('--color-', '')}: "${v}"`)].join(LF)
const design = read(paths.design)
const designOld = design.text
must(COLORS_BLOCK.test(designOld), 'DESIGN.md frontmatter 에서 colors 블록을 찾지 못했습니다')
const designNew = designOld.replace(COLORS_BLOCK, `${yamlColors}${LF}`)

// 4. 쓰기 또는 검사
const targets = [
  [paths.ds, dsOld, dsNew, ds.eol],
  [paths.design, designOld, designNew, design.eol],
]
let drift = 0
for (const [file, before, after, eol] of targets) {
  if (before === after) continue
  drift++
  if (check) {
    const a = before.split(LF)
    const b = after.split(LF)
    const i = a.findIndex((l, n) => l !== b[n])
    console.error(`토큰 불일치: ${file}\n  ${i + 1}행 현재: ${a[i]}\n  ${i + 1}행 정본: ${b[i]}`)
  } else {
    writeFileSync(file, after.split(LF).join(eol))
    console.log(`갱신: ${file}`)
  }
}
if (check && drift) {
  console.error('\n`npm run tokens` 로 맞추세요.')
  process.exit(1)
}
if (!drift) console.log(`토큰 일치 (색 ${colors.length}개, 글자 ${text.filter(([k]) => !k.slice(2).includes('--')).length}단계)`)
