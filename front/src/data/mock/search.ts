/* 예시 데이터: 수집기(collector/)에 연결하지 못했을 때와 스토리에서 쓰는 1·2단계 공고.
   두 공고는 2026-11-30 수집기로 나라장터에서 실제로 찾아 받은 공고이며, 값은 공고정보.txt 와 받은 파일 그대로다.
   API(수집기)가 붙어 있으면 화면은 이 파일 대신 실제 검색 결과를 쓴다. */
import type { FoundNotice, ReceivedFile, SearchQuery } from '../types'

/** 예시 공고를 수집기로 찾아 받아 둔 날 (화면 안내 문구에 쓴다) */
export const sampleCapturedAt = '2026-11-30'

/** 검색 조건의 처음 값. 수집기에 저장한 기본 조건이 있으면 그 값으로 바뀐다(collector/storage.py 의 기본값과 같다) */
export const defaultQuery: SearchQuery = {
  source: 'g2b',
  include: ['AI 교육', 'AI 컨설팅', 'AX', '인공지능', 'AI 연수', 'AI 역량', '디지털 교육', '디지털 역량'],
  exclude: ['조류', '가축', '방역', '인플루엔자'],
  maxCount: 20,
  lookbackDays: 60,
  kinds: ['용역', '기타'],
}

const g2bFile = (no: string, seq: number) =>
  `https://www.g2b.go.kr/pn/pnp/pnpe/UntyAtchFile/downloadFile.do?bidPbancNo=${no}&bidPbancOrd=000&fileType=&fileSeq=${seq}&prcmBsneSeCd=03`
const g2bPage = (no: string) => `https://www.g2b.go.kr/link/PNPE027_01/single/?bidPbancNo=${no}&bidPbancOrd=000`

export const sampleNotices: FoundNotice[] = [
  {
    source: 'g2b',
    noticeId: 'R26BK01841095-000',
    title: 'AX 자율주행 공동조사 차량 구축 용역',
    org: '주식회사 아이리스테크놀로지',
    postedAt: '2026-11-19T11:33:06',
    closeAt: '2026-11-30T10:00:00',
    url: g2bPage('R26BK01841095'),
    kind: '용역',
    matched: ['AX'],
    attachments: [
      { name: '1. 입찰공고문_AX 자율주행 공동조사 차량 구축 용역.hwpx', url: g2bFile('R26BK01841095', 1) },
      { name: '2. 긴급입찰사유서_AX 자율주행 공동조사 차량 구축 용역.hwpx', url: g2bFile('R26BK01841095', 2) },
      { name: '3. 과업지시서_AX 자율주행 공동조사 차량 구축 용역.hwpx', url: g2bFile('R26BK01841095', 3) },
      { name: '4. 제안요청서_AX 자율주행 공동조사 차량 구축 용역.hwpx', url: g2bFile('R26BK01841095', 4) },
      { name: '1. 입찰공고문_AX 자율주행 공동조사 차량 구축 용역.pdf', url: g2bFile('R26BK01841095', 5) },
    ],
  },
  {
    source: 'g2b',
    noticeId: 'R26BK01865066-000',
    title: '【2026년 AID지원사업】AI전공 공통 교육과정 개발 입찰공고',
    org: '유한대학 산학협력단',
    postedAt: '2026-11-30T12:26:04',
    closeAt: '2026-12-15T13:00:00',
    url: g2bPage('R26BK01865066'),
    kind: '용역',
    matched: ['AI 교육'],
    attachments: [
      { name: '입찰공고문.hwpx', url: g2bFile('R26BK01865066', 1) },
      { name: '입찰공고문-AID사업.pdf', url: g2bFile('R26BK01865066', 2) },
      { name: 'AI 전공 공통 교육과정 개발 제안요청서.hwpx', url: g2bFile('R26BK01865066', 3) },
      { name: '스타빌_협력사_가이드북.pdf', url: g2bFile('R26BK01865066', 4) },
    ],
  },
]

/** 두 예시 공고를 받았을 때 저장된 파일(이름 · 바이트) */
export const sampleReceived: Record<string, ReceivedFile[]> = {
  'R26BK01841095-000': [
    { name: '1. 입찰공고문_AX 자율주행 공동조사 차량 구축 용역.hwpx', size: 74269 },
    { name: '1. 입찰공고문_AX 자율주행 공동조사 차량 구축 용역.pdf', size: 490304 },
    { name: '2. 긴급입찰사유서_AX 자율주행 공동조사 차량 구축 용역.hwpx', size: 64682 },
    { name: '3. 과업지시서_AX 자율주행 공동조사 차량 구축 용역.hwpx', size: 32521 },
    { name: '4. 제안요청서_AX 자율주행 공동조사 차량 구축 용역.hwpx', size: 37912 },
  ],
  'R26BK01865066-000': [
    { name: 'AI 전공 공통 교육과정 개발 제안요청서.hwpx', size: 173769 },
    { name: '스타빌_협력사_가이드북.pdf', size: 1792142 },
    { name: '입찰공고문-AID사업.pdf', size: 224189 },
    { name: '입찰공고문.hwpx', size: 91561 },
  ],
}
