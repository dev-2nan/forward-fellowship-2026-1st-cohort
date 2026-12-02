/* 분석 기록마다 1~3단계를 실제로 지나간 시각. 분석 백엔드의 기록에는 3단계(파일을 넣은 시각)만 남으므로,
   3단계에서 분석을 시작할 때 이 탭의 단계 시각을 기록 번호로 이 브라우저(localStorage)에 저장해 두고,
   분석 기록 화면에서 그 기록을 다시 열 때 꺼내 쓴다. 다른 PC · 다른 브라우저에서 분석한 기록이나 이 기능 전의 기록은 없다. */
import type { Current } from './current'

const PREFIX = 'record-stamps:'

type Stamps = Current['stamps']

export function saveRecordStamps(recordId: string, stamps: Stamps) {
  const { search, select, upload } = stamps
  try {
    localStorage.setItem(PREFIX + recordId, JSON.stringify({ search, select, upload }))
  } catch {
    // 저장하지 못하면(사생활 보호 모드 등) 다시 열 때 시각이 비어 보일 뿐이다
  }
}

export function loadRecordStamps(recordId: string): Stamps {
  try {
    const raw = localStorage.getItem(PREFIX + recordId)
    return raw ? (JSON.parse(raw) as Stamps) : {}
  } catch {
    return {}
  }
}

export function removeRecordStamps(recordId: string) {
  try {
    localStorage.removeItem(PREFIX + recordId)
  } catch {
    // 저장소에 접근할 수 없으면 무시한다
  }
}
