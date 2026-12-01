// 분석 백엔드(back/ bidkit)의 응답 모양을 TypeScript 타입으로 만든다.
// 정본은 back/handover/schemas/*.schema.json 이다(백엔드가 `python -m bidkit schema handover` 로 만든다).
//   node scripts/back-types.mjs          → src/data/back/types.ts 를 다시 쓴다
//   node scripts/back-types.mjs --check  → 지금 파일과 다르면 실패(exit 1)한다
// 외부 패키지 없이, 이 스키마들이 쓰는 문법(object · array · anyOf · enum · $ref · additionalProperties)만 다룬다.
// 모르는 문법이 나오면 조용히 넘기지 않고 멈춘다.
import { readdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const schemaDir = resolve(root, '../back/handover/schemas')
const outFile = resolve(root, 'src/data/back/types.ts')
const check = process.argv.includes('--check')

const CRLF = String.fromCharCode(13, 10)
const LF = String.fromCharCode(10)
const fail = (msg) => {
  console.error(`back-types: ${msg}`)
  process.exit(2)
}

// 1. 스키마를 모두 읽어 이름 → 정의로 모은다. 같은 이름이 내용이 다르게 두 번 나오면 멈춘다
const SKIP_TOP = new Set(['$schema', '$defs'])
const defs = new Map()
const topNames = []
// 같은 정의가 파일마다 키 순서만 다르게 나오므로, 키를 정렬해 비교한다
const canon = (v) =>
  Array.isArray(v) ? v.map(canon) : v && typeof v === 'object' ? Object.fromEntries(Object.keys(v).sort().map((k) => [k, canon(v[k])])) : v
const add = (name, schema, from) => {
  const prev = defs.get(name)
  if (prev && JSON.stringify(canon(prev.schema)) !== JSON.stringify(canon(schema))) fail(`'${name}' 정의가 ${prev.from} 과 ${from} 에서 다릅니다`)
  if (!prev) defs.set(name, { schema, from })
}
const files = readdirSync(schemaDir).filter((f) => f.endsWith('.schema.json')).sort()
if (files.length === 0) fail(`${schemaDir} 에 스키마가 없습니다`)
for (const file of files) {
  const doc = JSON.parse(readFileSync(resolve(schemaDir, file), 'utf8'))
  for (const [name, schema] of Object.entries(doc.$defs ?? {})) add(name, schema, file)
  if (!doc.title) fail(`${file} 에 title 이 없습니다`)
  add(doc.title, Object.fromEntries(Object.entries(doc).filter(([k]) => !SKIP_TOP.has(k))), file)
  topNames.push({ name: doc.title, file })
}

// 2. 정의 하나를 타입 글자로 바꾼다
const IGNORED = new Set(['title', 'description', 'default', 'readOnly', 'format', '$schema'])
const KNOWN = new Set([...IGNORED, 'type', 'properties', 'required', 'additionalProperties', 'items', 'anyOf', 'enum', '$ref'])
const key = (k) => (/^[A-Za-z_$][\w$]*$/.test(k) ? k : JSON.stringify(k))
const doc = (text, indent) => {
  if (!text) return ''
  const lines = text.trim().split(/\r?\n/)
  return lines.length === 1 ? `${indent}/** ${lines[0]} */${LF}` : `${indent}/**${LF}${lines.map((l) => `${indent} * ${l}`).join(LF)}${LF}${indent} */${LF}`
}

function type(s, indent) {
  for (const k of Object.keys(s)) if (!KNOWN.has(k)) fail(`모르는 문법 '${k}': ${JSON.stringify(s).slice(0, 120)}`)
  if (s.$ref) {
    const m = /^#\/\$defs\/(.+)$/.exec(s.$ref)
    if (!m || !defs.has(m[1])) fail(`풀 수 없는 $ref: ${s.$ref}`)
    return m[1]
  }
  if (s.enum) return s.enum.map((v) => JSON.stringify(v)).join(' | ')
  if (s.anyOf) return s.anyOf.map((x) => type(x, indent)).join(' | ')
  const t = s.type
  if (Array.isArray(t)) return t.map((x) => type({ ...s, type: x }, indent)).join(' | ')
  switch (t) {
    case 'string':
      return 'string'
    case 'integer':
    case 'number':
      return 'number'
    case 'boolean':
      return 'boolean'
    case 'null':
      return 'null'
    case 'array': {
      if (!s.items) return 'unknown[]'
      const inner = type(s.items, indent)
      return /[|&{]/.test(inner) ? `Array<${inner}>` : `${inner}[]`
    }
    case 'object':
    case undefined:
      return object(s, indent)
    default:
      return fail(`모르는 type '${t}'`)
  }
}

function object(s, indent) {
  const props = Object.entries(s.properties ?? {})
  const extra = s.additionalProperties
  const map = extra && typeof extra === 'object' ? `Record<string, ${type(extra, indent)}>` : extra === true ? 'Record<string, unknown>' : null
  if (props.length === 0) return map ?? (extra === false ? 'Record<string, never>' : 'Record<string, unknown>')
  const required = new Set(s.required ?? [])
  const inner = indent + '  '
  const body = props
    .map(([k, v]) => `${doc(v.description, inner)}${inner}${key(k)}${required.has(k) ? '' : '?'}: ${type(v, inner)}`)
    .join(LF)
  const shape = `{${LF}${body}${LF}${indent}}`
  return map ? `${shape} & ${map}` : shape
}

// 3. 파일로 쓴다. 이름 순서는 최상위 모양(파일 순) → 나머지 정의(이름 순)
const tops = new Set(topNames.map((t) => t.name))
const order = [...topNames.map((t) => t.name), ...[...defs.keys()].filter((n) => !tops.has(n)).sort()]
const head = [
  '/* 생성 파일: 손으로 고치지 않는다. `npm run types:back` 으로 다시 만든다(scripts/back-types.mjs).',
  '   정본: back/handover/schemas/*.schema.json (분석 백엔드 bidkit 의 응답 · 요청 모양).',
  '   칸의 뜻과 한글 값은 back/handover/README.md 5절, back/handover/values.md 를 본다.',
  '   값이 없는 칸은 응답에서 빠질 수 있어 required 가 아닌 칸은 모두 선택(?)이다. */',
  '',
].join(LF)
const parts = order.map((name) => {
  const { schema } = defs.get(name)
  const top = topNames.find((t) => t.name === name)
  const fromNote = top ? `최상위 모양 (${top.file})` : ''
  const comment = [schema.description?.trim(), fromNote].filter(Boolean).join(LF)
  return `${doc(comment, '')}export type ${name} = ${type(schema, '')}${LF}`
})
const text = head + LF + parts.join(LF)

const current = existsSync(outFile) ? readFileSync(outFile, 'utf8') : null
const out = text.split(LF).join(CRLF) // 이 레포의 파일은 CRLF 다
if (check) {
  if (current !== out) {
    console.error('back-types: src/data/back/types.ts 가 스키마와 다릅니다. npm run types:back 을 돌리세요.')
    process.exit(1)
  }
  console.log('back-types: 스키마와 같음')
} else {
  writeFileSync(outFile, out)
  console.log(`back-types: ${order.length}개 타입 → src/data/back/types.ts (스키마 ${files.length}개)`)
}
