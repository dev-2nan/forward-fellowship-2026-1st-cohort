/* 더미 데이터: 5단계 판단 보고서의 탭 내용. API가 붙으면 이 파일을 API 호출로 바꾼다.
   값·문장·위치는 과제 자료의 실제 내용이다. 확인하지 못한 것은 확인하지 못했다고 적는다. */
import type { DocItem, PastItem, SourceRef, ValueItem } from '../types'

const notice = (at: string): SourceRef => ({ format: 'HWP', file: '입찰공고문', at })
const forms = (at: string): SourceRef => ({ format: 'HWP', file: '제출서식', at })
const certB: SourceRef = { format: 'PDF', file: '통신대기업B_실적증명서', at: '1쪽' }
const certF: SourceRef = { format: 'PDF', file: '산업협회F_실적증명서', at: '1쪽' }
const records = (at: string): SourceRef => ({ format: 'XLSX', file: '수행실적_정리_v3', at })
const propC = (at: string): SourceRef => ({ format: 'HWPX', file: '대학C_역량강화_제안서_최종', at })
const propD = (at: string): SourceRef => ({ format: 'HWPX', file: '연구기관D_전문인력양성_제안서_최종_수정2', at })

/* ── 검증 · 비검증 ─────────────────────────────────────────────── */

export const valueItems: ValueItem[] = [
  {
    id: 'V-01',
    title: '산업협회 F · 회원사 재직자 데이터 활용 교육',
    value: '24,000,000원 (부가세 별도) · 2025-11-03 ~ 2025-11-07',
    note: '실적증명서 원본 값. 엑셀 공공 시트의 26,400,000원은 이 금액에 부가세 10%를 더한 값과 같다.',
    sources: [certF, records('공공!F4')],
    reqIds: ['R-08'],
  },
  {
    id: 'V-02',
    title: '통신대기업 B · 계약 금액과 수료 인원',
    value: '65,000,000원 (부가세 별도) · 수료 210명',
    note: '실적증명서 원본 값. 수행 기간은 자료끼리 달라 따로 확인한다.',
    sources: [certB],
    reqIds: ['R-08'],
  },
  {
    id: 'V-03',
    title: '투입 가능 인력 이력서',
    value: '8건',
    note: '인력 폴더의 이력서 8건. 정다솔 석사 전공 표기 1건은 비검증으로 따로 둔다.',
    sources: [
      { format: 'PDF', file: '변승호_이력서_투입후보', at: '전체' },
      { format: 'PDF', file: '연서진_이력서', at: '전체' },
      { format: 'DOCX', file: '이력서_길태오(2025)', at: '전체' },
      { format: 'DOCX', file: '이력서_석다원', at: '전체' },
      { format: 'DOCX', file: '이력서_정다솔', at: '전체' },
      { format: 'HWPX', file: '이력서_하예린_최종', at: '전체' },
      { format: 'HWPX', file: '탁지안_강사프로필', at: '전체' },
      { format: 'HWPX', file: '표하람 이력서', at: '전체' },
    ],
    reqIds: ['R-09'],
  },
  {
    id: 'U-01',
    title: '통신대기업 B · 수행 기간',
    value: '엑셀 2023-11 ~ 2024-08 / 증명서 2022-11-01 ~ 2023-08-31',
    note: '증명서 기간이면 최근 3년(2023-11-02 이후) 실적에서 빠진다. 기간이 다르면 실적증명서를 우선한다(1차 인터뷰).',
    sources: [certB, records('기업!D2')],
    reqIds: ['R-08'],
    unverified: 'conflict',
    conflict: { reqId: 'R-08', field: '통신대기업 B 수행 기간' },
    todo: { task: '판정 화면에서 수행 기간 값 승인', owner: '사업운영팀' },
  },
  {
    id: 'U-02',
    title: '보유 커리큘럼 총 시간',
    value: '18시간 / 16시간 / 16시간',
    note: '커리큘럼 파일 3개가 서로 다르다. 최신 판을 정하는 기준이 아직 없어 권장 값이 없다.',
    sources: [
      { format: 'HWPX', file: '커리큘럼(교육기획팀 전달)', at: '과정표' },
      { format: 'XLSX', file: '커리큘럼_최종', at: '커리큘럼!D3:D7' },
      { format: 'XLSX', file: '커리큘럼_최종_수정', at: '커리큘럼!D3:D7' },
    ],
    reqIds: ['R-06'],
    unverified: 'conflict',
    conflict: { reqId: 'R-06', field: '보유 커리큘럼 총 시간' },
    todo: { task: '최신 커리큘럼 판 확인', owner: '교육기획팀' },
  },
  {
    id: 'U-03',
    title: '30시간 이상 교육 과정',
    value: '없음 (가장 긴 과정 18시간)',
    note: '공고는 총 30시간 이상을 요구한다. 보유 과정으로는 채울 수 없어 새로 설계해야 한다.',
    sources: [],
    reqIds: ['R-06'],
    unverified: 'missing',
    todo: { task: '30시간 이상 과정 새로 설계', owner: '교육기획팀' },
  },
  {
    id: 'U-04',
    title: '대학 대상 교육 실적',
    value: '10건',
    note: '엑셀 목록에만 있고 실적증명서가 없다. 정량 점수에는 넣지 않고 경험 소개로만 쓴다(1차 인터뷰).',
    sources: [records('대학!A2:E11')],
    reqIds: ['R-08'],
    unverified: 'no-proof',
    todo: { task: '계약서·세금계산서 보유 여부 확인', owner: '경영지원팀' },
  },
  {
    id: 'U-05',
    title: '정다솔 · 석사 전공',
    value: '산업공학 / 경영공학',
    note: '같은 이력서 안에서 전공 표기가 서로 다르다.',
    sources: [{ format: 'DOCX', file: '이력서_정다솔', at: '학력 표' }],
    reqIds: ['R-09'],
    unverified: 'mismatch',
    todo: { task: '전공 표기 확인', owner: '경영지원팀' },
  },
  {
    id: 'U-06',
    title: '부정당업자 제재 이력',
    note: '회사 자료와 지난 제안서 어디에도 없다.',
    sources: [],
    reqIds: ['R-01'],
    unverified: 'missing',
    todo: { task: '제재 이력 확인', owner: '경영지원팀' },
  },
  {
    id: 'U-07',
    title: '참여자 40명 모집 방안 (대학(원)생 · 시민)',
    note: '대학C 제안서의 "반별 25명"은 다른 공고의 조건이라 그대로 쓸 수 없다. 시민 모집 방안은 자료에 없다.',
    sources: [propC('Ⅳ-3 수요조사 및 반 편성')],
    reqIds: ['R-07'],
    unverified: 'missing',
    todo: { task: '시민 포함 40명 모집 방안 작성' },
  },
]

/* ── 지난 제안서 ─────────────────────────────────────────────── */

/** 지난 대학 교육용역의 평가 의견. 이번 제안서에서 보완할 점 */
export const pastFeedback = {
  title: '2025 재학생 AI 역량강화 교육 용역(1차년도) · 3개 업체 중 2위',
  points: [
    ['수행 실적', '유사 실적은 있으나 대상·인원·성과가 구체적이지 않음'],
    ['교육 내용', '커리큘럼이 학과 특성을 반영하지 못함'],
    ['차별성', '타 업체와 구별되는 강점이 드러나지 않음'],
  ] as const,
  source: { format: 'PDF', file: '평가의견_대학교육용역', at: '1쪽' } as SourceRef,
}

export const pastItems: PastItem[] = [
  {
    id: 'P-01',
    use: 'reuse',
    quote: '회차 시작과 끝에 같은 문항으로 사전·사후 진단을 실시하여, 교육 효과를 학과별·학생 유형별 수치로 남김',
    note: '지난 평가 의견 "성과가 구체적이지 않음"에 답하는 문장. 이번 공고 대상(대학(원)생·시민)에 맞게 "학과별"을 고쳐 쓴다.',
    sources: [propC('Ⅰ-2 제안 방향')],
    reqIds: [],
  },
  {
    id: 'P-02',
    use: 'reuse',
    quote: '모든 회차에 사실 확인, 개인정보 입력 유의, 학습윤리 확인 단계를 넣음',
    note: 'AI 활용기획 과정에 그대로 쓸 수 있다.',
    sources: [propC('Ⅰ-2 제안 방향')],
    reqIds: [],
  },
  {
    id: 'P-03',
    use: 'reuse',
    quote: 'PM이 주차별 일정표를 기준으로 매주 진도를 점검함 · 모집 인원, 교안 진척, 방문 일정, 보고서 진척을 현황표 한 장으로 관리함',
    note: '같은 절의 "교육생 모집 미달" 위험 대응과 함께, 40명 모집 방안의 뼈대로 쓸 수 있다.',
    sources: [propD('Ⅲ-4 일정준수 및 진도관리 방안')],
    reqIds: ['R-07'],
  },
  {
    id: 'P-04',
    use: 'caution',
    quote: '임직원 AI 실무 역량 과정 · 통신 대기업 B · 2023.11~2024.08',
    note: '엑셀의 기간을 그대로 옮겼다. 실적증명서 기간은 2022-11-01 ~ 2023-08-31이다. 그대로 쓰면 증명서와 다르다.',
    sources: [propC('Ⅲ-1 유사사업 수행실적'), certB],
    reqIds: ['R-08'],
  },
  {
    id: 'P-05',
    use: 'caution',
    quote: '산업 협회 F 교육은 30명 규모 실습 반으로 운영하여 만족도 8.7/10을 받음',
    note: '"만족도 8.7/10"은 실적증명서와 실적 목록 어디에서도 찾을 수 없다. 원본을 확인하기 전에는 쓰지 않는다.',
    sources: [propC('Ⅲ-1 유사사업 수행실적'), certF],
    reqIds: ['R-08'],
  },
  {
    id: 'P-06',
    use: 'caution',
    quote: '반은 25명 내외로 편성하고, 같은 주제의 신청이 많으면 예산과 일정 범위 안에서 분반함',
    note: '대학C 공고의 조건이다. 이번 공고는 대학(원)생과 시민을 포함해 총 40명 이상이다.',
    sources: [propC('Ⅳ-3 수요조사 및 반 편성')],
    reqIds: ['R-07'],
  },
]

/* ── 필수서류 ─────────────────────────────────────────────── */

/** 입찰공고문 4-1 "입찰등록 시 제출서류"와 4-2 유의사항 */
export const docItems: DocItem[] = [
  { no: '1', title: '입찰참가신청서 1부', state: 'form', note: '본 기관 소정양식. 제출서식에 있다.', sources: [notice('4-1 1번'), forms('입찰참가신청서')], reqIds: [] },
  {
    no: '2',
    title: '이행(입찰)보증보험증권 1부 (5%)',
    state: 'missing',
    note: '회사 자료에 없다. 피보험자는 단국대학교 천안캠퍼스 산학협력단.',
    sources: [notice('4-1 2번')],
    reqIds: [],
    todo: { task: '보증보험증권 발급' },
  },
  { no: '3', title: '입찰참가대리인 재직증명서 1부', state: 'missing', note: '대표자가 직접 등록하면 생략한다. 누가 등록할지 정해지지 않았다.', sources: [notice('4-1 3번')], reqIds: [] },
  { no: '4', title: '인감증명서 및 사용인감계 각 1부', state: 'missing', note: '회사 자료에 없다. 인감을 지참한다.', sources: [notice('4-1 4번')], reqIds: [], todo: { task: '인감증명서 발급' } },
  {
    no: '5',
    title: '사업자등록증 및 법인등기부등본 각 1부',
    state: 'issue',
    note: '경영지원팀이 보관한다. 영업일 기준 약 1일.',
    sources: [notice('4-1 5번')],
    reqIds: ['R-04'],
    todo: { task: '발급 요청', owner: '경영지원팀' },
  },
  {
    no: '6',
    title: '국세 및 지방세 완납증명서 각 1부',
    state: 'issue',
    note: '경영지원팀이 보관한다.',
    sources: [notice('4-1 6번')],
    reqIds: ['R-04'],
    todo: { task: '발급 요청', owner: '경영지원팀' },
  },
  {
    no: '7',
    title: '서약서 및 청렴계약이행서약서 각 1부',
    state: 'form',
    note: '청렴계약 이행 서약서는 제출서식에 있다. "서약서"는 제출서식에서 찾지 못했다.',
    sources: [notice('4-1 7번'), forms('청렴계약 이행 서약서')],
    reqIds: [],
    todo: { task: '"서약서" 서식 위치를 발주처에 확인' },
  },
  { no: '8', title: '개인정보수집 및 활용동의서 1부', state: 'form', note: '본 기관 소정양식. 제출서식에 있다.', sources: [notice('4-1 8번'), forms('개인정보 수집 및 활용 동의서')], reqIds: [] },
  {
    no: '9',
    title: '신용평가등급 확인서 1부',
    state: 'missing',
    note: '정량평가 10점이 걸린 서류. 회사 자료와 지난 제안서 어디에도 없다.',
    sources: [notice('4-1 9번')],
    reqIds: ['R-03'],
    todo: { task: '최근년도 확인서 발급 요청', owner: '경영지원팀' },
  },
  { no: '10', title: '제안서 7부 + USB 1개', state: 'write', note: '제안요청서의 목차와 규격을 따른다.', sources: [notice('4-1 10번')], reqIds: [] },
  {
    no: '11',
    title: '가격입찰서 및 견적서(산출내역서) 각 1부',
    state: 'form',
    note: '가격입찰서는 제출서식에 있고 견적서를 붙인다. 부가세 포함 금액으로 적는다.',
    sources: [notice('4-1 11번'), forms('가격입찰서')],
    reqIds: [],
    todo: { task: '견적서(산출내역서) 작성' },
  },
  {
    no: '실적',
    title: '실적증명서 (입찰 기준일 6개월 이내 발급)',
    state: 'issue',
    note: '보유한 증명서 2건에 발급일이 적혀 있지 않다. 발급에 1주일 걸리는 기관도 있다.',
    sources: [notice('4-2 나'), certF, certB],
    reqIds: ['R-05'],
    todo: { task: '발급일 확인, 6개월 넘으면 재발급 요청' },
  },
]
