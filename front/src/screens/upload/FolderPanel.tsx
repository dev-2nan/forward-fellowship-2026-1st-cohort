import { LoaderCircle } from 'lucide-react'
import { useSettingsModal } from '../../app/settingsModal'
import { Callout } from '../../components/ui/Callout'
import { FolderGroupList } from './FolderGroupList'
import { SourcePanel } from './SourcePanel'
import type { FolderBatch } from './useFolderBatch'

type Props = {
  batch: FolderBatch
  active: boolean
  onSelect: () => void
  /** 공고를 체크하거나 뺄 때(화면이 이 칸을 고른다) */
  onTouch: () => void
  disabled?: boolean
}

/** 3단계 오른쪽 칸 "폴더의 공고 여러 건". 팀 설정의 검토할 공고 폴더(예: 06_성능테스트) 안의 하위 폴더 하나를 공고 하나로 보여 준다.
 *  어느 폴더를 읽는지는 머리 설명 문장에 폴더 이름으로(마우스를 올리면 전체 경로), 바꾸는 곳은 "팀 설정에서 바꾸기".
 *  시작 버튼은 없다: 하단 바의 주요 버튼이 이 칸이 골라졌을 때 고른 공고를 시작한다. 읽지 못한 이유는 목록 자리에(칸 높이 그대로). */
export function FolderPanel({ batch, active, onSelect, onTouch, disabled = false }: Props) {
  const { openSettings } = useSettingsModal()
  const { folderName, folderPath, groups, problem, selected } = batch
  const missing = problem?.kind === 'missing'
  const name = folderName || '검토할 공고 폴더'

  return (
    <SourcePanel
      name="upload-source"
      title="폴더의 공고 여러 건"
      active={active}
      onSelect={onSelect}
      disabled={disabled}
      status={
        <>
          선택 <span className="font-mono">{selected.length}</span>건
        </>
      }
      description={
        <p>
          <code
            title={folderPath || undefined}
            className={`rounded-xs border px-1 font-mono font-semibold ${missing ? 'border-fail text-fail' : 'border-rule bg-field text-ink'}`}
          >
            {name}
          </code>{' '}
          안의 하위 폴더를 하나씩 공고로 읽습니다 ·{' '}
          <button
            type="button"
            onClick={() => openSettings('team')}
            className="font-semibold text-ink-2 underline underline-offset-2 hover:text-ink"
          >
            팀 설정에서 바꾸기
          </button>
        </p>
      }
    >
      {problem ? (
        <Callout
          kind={problem.kind === 'error' ? 'error' : 'empty'}
          title={
            problem.kind === 'no-source'
              ? '자료 폴더를 아직 정하지 않았습니다'
              : problem.kind === 'missing'
                ? `자료 폴더 안에 ${name} 폴더가 없습니다`
                : '공고 폴더를 읽지 못했습니다'
          }
        >
          {problem.kind === 'no-source'
            ? '설정의 "내 컴퓨터 설정"에서 자료 폴더를 정해 주세요.'
            : problem.kind === 'missing'
              ? `폴더를 만들거나 팀 설정의 "검토할 공고 폴더" 이름을 고쳐 주세요.`
              : problem.message}
        </Callout>
      ) : groups === undefined ? (
        <p role="status" className="flex items-center gap-1.5 text-body-sm text-ink-2">
          <LoaderCircle aria-hidden size={14} className="animate-spin text-ink-3" />
          공고 폴더를 읽는 중
        </p>
      ) : groups.length === 0 ? (
        <Callout kind="empty" title="이 폴더에 분석할 공고가 없습니다">
          공고 파일을 넣은 하위 폴더를 {name} 안에 만들어 주세요. 앱 창으로 돌아오면 다시 읽습니다.
        </Callout>
      ) : (
        <>
          <div className="flex items-center justify-between gap-2 text-caption text-ink-2">
            <span>
              공고 <strong className="font-mono font-semibold text-ink">{groups.length}</strong>건 · 이미 분석한 공고는 처음에 빼 둠
            </span>
            {batch.selectable.length > 0 && (
              <button
                type="button"
                disabled={disabled}
                onClick={() => {
                  batch.toggleAll()
                  onTouch()
                }}
                className="shrink-0 font-semibold text-ink-2 underline underline-offset-2 hover:text-ink disabled:opacity-45"
              >
                {batch.allSelected ? '선택 모두 해제' : '모두 선택'}
              </button>
            )}
          </div>
          <FolderGroupList
            groups={groups}
            prefix={folderName}
            selected={selected}
            disabled={disabled}
            onToggle={(n) => {
              batch.toggle(n)
              onTouch()
            }}
          />
        </>
      )}
    </SourcePanel>
  )
}
