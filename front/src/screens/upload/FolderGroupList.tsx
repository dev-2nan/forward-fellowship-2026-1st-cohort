import { Check, TriangleAlert } from 'lucide-react'
import { dateTime } from '../../app/format'
import type { FolderGroup } from '../../data/back/types'
import { pastLabel, readableCount } from './folderBatch'

type Props = {
  groups: FolderGroup[]
  /** 줄 이름 앞에서 뗄 폴더 이름(칸 머리에 이미 보이는 검토할 공고 폴더). 전체 이름은 마우스를 올리면 */
  prefix?: string
  selected: string[]
  disabled?: boolean
  onToggle: (name: string) => void
}

/** "06_성능테스트/공고 이름" → "공고 이름". 폴더 바로 아래 파일들(이름이 폴더 이름뿐)은 그렇게 적는다 */
const shortName = (name: string, prefix: string) => {
  if (!prefix) return name
  if (name === prefix) return '(폴더 바로 아래 파일)'
  return name.startsWith(`${prefix}/`) ? name.slice(prefix.length + 1) : name
}

function Box({ checked }: { checked: boolean }) {
  return (
    <span
      aria-hidden
      className={`grid size-4 shrink-0 place-items-center rounded-xs border transition-colors ${
        checked ? 'border-track bg-track text-sheet' : 'border-control bg-sheet'
      }`}
    >
      {checked && <Check size={11} strokeWidth={3} />}
    </span>
  )
}

/** 폴더 안 공고 묶음 체크 목록. NoticeLog · RecordLog 와 같은 선택 문법(track-soft + 1px 안쪽 주황 윤곽 + 2px 안쪽 잉크 포커스)을 쓴다. */
export function FolderGroupList({ groups, prefix = '', selected, disabled = false, onToggle }: Props) {
  return (
    <ul className="relative min-h-0 flex-1 overflow-y-auto border border-rule bg-sheet">
      {groups.map((g) => {
        const checked = selected.includes(g.name)
        const readable = readableCount(g)
        const empty = readable === 0
        const past = g.records ?? []
        const unsupported = g.unsupported ?? []
        return (
          <li key={g.name} className="border-b border-rule last:border-b-0">
            <button
              type="button"
              role="checkbox"
              aria-checked={checked}
              disabled={disabled || empty}
              onClick={() => onToggle(g.name)}
              className={`flex w-full items-start gap-2.5 px-3 py-2 text-left transition-colors focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-ink disabled:cursor-not-allowed disabled:opacity-45 ${
                checked ? 'bg-track-soft ring-1 ring-inset ring-track' : 'hover:bg-field'
              }`}
            >
              <span className="mt-0.5">
                <Box checked={checked} />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block truncate text-body-sm font-semibold text-ink" title={g.name}>
                  {shortName(g.name, prefix)}
                </span>
                <span className="mt-0.5 flex flex-wrap items-center gap-x-1 text-caption text-ink-3">
                  {empty ? (
                    <>
                      <span className="inline-flex items-center gap-1 font-semibold text-fail">
                        <TriangleAlert aria-hidden size={12} strokeWidth={2.25} />
                        읽을 파일 없음
                      </span>
                      {unsupported.length > 0 && (
                        <>
                          <span>·</span>
                          <span>
                            미지원 <span className="font-mono">{unsupported.length}</span>개
                          </span>
                        </>
                      )}
                    </>
                  ) : (
                    <>
                      <span>
                        {unsupported.length > 0 ? '읽을 파일' : '파일'} <span className="font-mono">{readable}</span>개
                      </span>
                      {unsupported.length > 0 && (
                        <>
                          <span>·</span>
                          <span>
                            미지원 <span className="font-mono">{unsupported.length}</span>개
                          </span>
                        </>
                      )}
                    </>
                  )}
                  <span>·</span>
                  <span className="font-mono">{dateTime(g.modified_at).slice(5)}</span>
                  {past.length > 0 && <span className="font-semibold text-ink-2">· {pastLabel(past.at(-1)?.status)}</span>}
                </span>
              </span>
            </button>
          </li>
        )
      })}
    </ul>
  )
}
