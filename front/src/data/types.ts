/* 화면이 주고받는 데이터의 형태. 백엔드 API 규약이 정해지기 전까지의 임시 정본이다.
   더미 데이터는 mock/ 에 있고, API가 붙으면 mock 만 바뀌고 이 파일은 그대로 둔다. */

export type Verdict = 'ok' | 'fail' | 'check' | 'missing'

export const VERDICT_LABEL: Record<Verdict, string> = {
  ok: '적합',
  fail: '부적합',
  check: '확인 필요',
  missing: '자료 없음',
}

export type SourceRef = {
  /** 분석 백엔드가 읽을 수 있는 형식. 받지 않는 형식(pptx 등)이면 비운다(형식 태그가 점선 "?"로 그린다) */
  format?: 'PDF' | 'HWP' | 'HWPX' | 'XLSX' | 'XLSM' | 'DOCX' | 'TXT'
  file: string
  at: string
}

/** 형식 태그(FormatTag)에 표시할 파일 형식. ZIP은 2단계 공고 첨부(수집기가 내려받아 자동 압축 해제)에서 쓴다 */
export type FormatTagKind = NonNullable<SourceRef['format']> | 'ZIP'

/* ── 1·2단계 공고 탐색 · 선택 (수집기 collector/ 가 주는 값) ───────────── */

/** 공고를 가져오는 곳. g2b: 나라장터 입찰공고정보서비스(API 키 필요). demo: 수집기의 가상 공고(키 없이 시연) */
export type NoticeSourceId = 'g2b' | 'demo'

/** 나라장터 업무구분. 기타는 산학협력단·병원·재단처럼 국가계약법 밖 기관의 공고 */
export const NOTICE_KINDS = ['용역', '물품', '공사', '외자', '기타'] as const
export type NoticeKind = (typeof NOTICE_KINDS)[number]

export type SearchQuery = {
  source: NoticeSourceId
  /** 하나라도 공고명에 있으면 찾는다 */
  include: string[]
  /** 하나라도 공고명에 있으면 뺀다 */
  exclude: string[]
  maxCount: number
  lookbackDays: number
  kinds: NoticeKind[]
}

export type NoticeAttachment = {
  name: string
  url: string
  /** 'e발주' = 공고 화면의 제안요청정보에서 온 첨부 */
  origin?: string
  /** 파일명을 모를 때 쓰는 문서 구분(예: 제안요청서) */
  doc?: string
}

/** 검색으로 찾은 공고 한 건. 사업금액 · 계약방법 · 공동수급은 목록 API에 없어 비어 있다(공고문에서 읽는다). */
export type FoundNotice = {
  source: string
  /** 공고번호-차수 (예: R26BK01865066-000) */
  noticeId: string
  title: string
  org: string
  postedAt?: string
  closeAt?: string
  /** 나라장터 공고 원문 주소 */
  url: string
  kind: string
  attachments: NoticeAttachment[]
  /** 이 공고를 찾게 한 포함 키워드 */
  matched: string[]
  /** 예시 공고(수집기에 연결하지 못해 저장해 둔 결과에서 온 것). 첨부를 실제로 받지 않는다 */
  sample?: boolean
}

export type SearchResult = {
  query: SearchQuery
  notices: FoundNotice[]
  /** 제외 키워드로 뺀 공고 수 */
  excluded: number
  warnings: string[]
  /** 수집기에 연결하지 못해 예시 결과를 보여 주는 중 */
  sample?: boolean
}

/** 수집기가 받아 둔 공고 파일 하나 */
export type ReceivedFile = { name: string; size: number }

export type DownloadResult = {
  folder: string
  saved: string[]
  skipped: string[]
  failed: { name: string; error: string }[]
  warning?: string
  files: ReceivedFile[]
}

/** 화면 머리(운송장 칸)에 찍는 공고. 비어 있는 값은 "공고문 확인 전"으로 드러낸다(지어 넣지 않는다) */
export type HeaderNotice = {
  numberPrefix?: string
  numberCode: string
  numberSuffix?: string
  title: string
  amount?: string
  amountNote?: string
  deadline?: string
  consortium?: string
}
