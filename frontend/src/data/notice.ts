/* 시안용 데이터.
   요건 문구와 회사 값은 과제 제공 자료(입찰공고문, 제안요청서, 회사 자료)의 실제 내용이다.
   처리 시각은 화면 시안을 위한 예시 값이다. */

export type Verdict = 'ok' | 'fail' | 'check' | 'missing'

export const VERDICT_LABEL: Record<Verdict, string> = {
  ok: '적합',
  fail: '부적합',
  check: '확인 필요',
  missing: '자료 없음',
}

export type SourceRef = {
  format: 'PDF' | 'HWP' | 'HWPX' | 'XLSX' | 'DOCX'
  file: string
  at: string
}

/** 자료끼리 값이 다를 때 사람이 고를 후보 하나. */
export type Candidate = {
  id: string
  value: string
  note: string
  source: SourceRef
}

/** 사람이 값을 승인한 기록. 판정을 확정하는 것이 아니라, 에이전트가 다시 판정할 때 쓸 값을 정한다. */
export type Approval = {
  value: string
  by: string
  at: string
  /** 후보에서 골랐으면 그 후보. 직접 입력이면 비어 있고 사유가 남는다 */
  candidateId?: string
  reason?: string
}

/** 값 충돌. 권장 후보는 정해진 규칙이 있을 때만 둔다. 규칙이 없으면 없다고 밝힌다. */
export type ValueConflict = {
  field: string
  candidates: Candidate[]
  recommendedId?: string
  /** 권장 근거가 된 규칙, 또는 권장 후보를 두지 않은 이유 */
  rule: string
  approval?: Approval
}

export type Evidence = {
  title: string
  detail: string
  value?: string
  state: 'accepted' | 'reference' | 'conflict' | 'none'
  source?: SourceRef
  conflict?: ValueConflict
}

export type HistoryEvent = {
  time: string
  action: string
  where: string
  pending?: boolean
}

export type Requirement = {
  id: string
  group: '참가 자격' | '제출 서류' | '과업 요건' | '평가 항목'
  title: string
  companyValue: string
  verdict: Verdict
  source: SourceRef
  quote: string
  evidence: Evidence[]
  reason: string
  history: HistoryEvent[]
}

export const notice = {
  numberPrefix: '단천산 제',
  numberCode: '2026-93',
  numberSuffix: '호',
  number: '단천산 제2026-93호',
  title: '시민체감형 지역문제 탐사·AI 활용기획 리빙랩 프로젝트 운영',
  owner: '단국대학교 천안캠퍼스 산학협력단',
  amount: '47,200,000',
  amountNote: '부가세 포함',
  deadline: '2026-11-02 11:00',
  method: '협상에 의한 계약',
  consortium: '불허',
  files: 3,
}

export type StepState = 'done' | 'current' | 'waiting'

export const steps: { key: string; label: string; time: string; state: StepState; note?: string }[] = [
  { key: 'search', label: '공고 탐색', time: '10-27 09:12', state: 'done' },
  { key: 'select', label: '공고 선택', time: '10-27 16:40', state: 'done' },
  { key: 'upload', label: '파일 업로드', time: '10-28 14:02', state: 'done', note: '파일 3개' },
  { key: 'judge', label: '적합 판정', time: '10-28 14:05', state: 'current', note: '근거 확인 중' },
  { key: 'result', label: '판단 보고서', time: '대기', state: 'waiting' },
]

const notice_hwp = (at: string): SourceRef => ({ format: 'HWP', file: '입찰공고문', at })
const rfp = (at: string): SourceRef => ({ format: 'HWPX', file: '제안요청서', at })

const baseHistory = (where: string, result: string): HistoryEvent[] => [
  { time: '14:02', action: '공고 파일 업로드', where: '파일 3개' },
  { time: '14:03', action: '요건 추출', where },
  { time: '14:05', action: '자료 대조', where: '회사 자료 34건' },
  { time: '14:05', action: `에이전트 판정 · ${result}`, where: '' },
]

export const requirements: Requirement[] = [
  {
    id: 'R-01',
    group: '참가 자격',
    title: '국가계약법상 자격요건, 부정당업자 제재 없음',
    companyValue: '제재 이력 자료 없음',
    verdict: 'missing',
    source: notice_hwp('2-가'),
    quote: '국가를 당사자로 하는 계약에 관한 법률 시행령 제12조 … 자격요건을 갖추고 동법 시행령 제76조의 규정에 의한 부정당업자로 제재받고 있지 않은 업체',
    evidence: [
      { title: '부정당업자 제재 여부', detail: '제공된 회사 자료에서 확인할 수 없음', state: 'none' },
    ],
    reason: '경영지원팀에 제재 이력 확인을 요청해야 합니다.',
    history: baseHistory('입찰공고문', '자료 없음'),
  },
  {
    id: 'R-02',
    group: '참가 자격',
    title: '공동수급체(컨소시엄) 형태 참여 불허',
    companyValue: '단독 참여',
    verdict: 'ok',
    source: notice_hwp('2-나'),
    quote: '입찰등록 및 제안서 제출을 필한 업체[공동수급체(컨소시움) 형태의 참여는 불허]',
    evidence: [
      { title: '러닝메이트랩 단독 참여', detail: '파트너 없이 참여 가능한 과업 범위', state: 'accepted' },
    ],
    reason: '단독 참여 조건과 충돌하는 자료가 없습니다.',
    history: baseHistory('입찰공고문', '적합'),
  },
  {
    id: 'R-03',
    group: '제출 서류',
    title: '신용평가등급 확인서 (정량평가 10점)',
    companyValue: '제공 자료에 없음',
    verdict: 'missing',
    source: notice_hwp('4-1 9번'),
    quote: '참가자격 및 정량평가 증빙서류 – 신용평가등급 확인서 1부',
    evidence: [
      { title: '신용평가등급 확인서', detail: '회사 자료와 지난 제안서 어디에도 없음. 등급에 따라 10~7점', state: 'none' },
    ],
    reason: '정량 10점이 걸린 서류입니다. 경영지원팀에 최근년도 확인서를 요청하세요.',
    history: baseHistory('입찰공고문', '자료 없음'),
  },
  {
    id: 'R-04',
    group: '제출 서류',
    title: '사업자등록증·법인등기부등본, 국세·지방세 완납증명서',
    companyValue: '경영지원팀 보관',
    verdict: 'check',
    source: notice_hwp('4-1 5·6번'),
    quote: '사업자등록증 및 법인등기부등본 각 1부 / 국세 및 지방세 완납증명서 각 1부',
    evidence: [
      { title: '행정 서류 4종', detail: '경영지원팀이 보관. 사업운영팀 공유 자료에는 없음', state: 'reference' },
    ],
    reason: '보유는 확인됐지만 발급 요청이 필요합니다. 영업일 기준 약 1일.',
    history: baseHistory('입찰공고문', '확인 필요'),
  },
  {
    id: 'R-05',
    group: '제출 서류',
    title: '실적증명서는 입찰 기준일 6개월 이내 발급분',
    companyValue: '증명서 2건 발급일 미기재',
    verdict: 'missing',
    source: notice_hwp('4-2 나'),
    quote: '실적증명서는 입찰참가 기준일로부터 6개월 이내 발급된 서류를 제출하는 것을 원칙으로 한다.',
    evidence: [
      { title: '산업협회F_실적증명서', detail: '발급일 표기 없음', state: 'none', source: { format: 'PDF', file: '산업협회F_실적증명서', at: '1쪽' } },
      { title: '통신대기업B_실적증명서', detail: '발급일 표기 없음', state: 'none', source: { format: 'PDF', file: '통신대기업B_실적증명서', at: '1쪽' } },
    ],
    reason: '발급일을 확인할 수 없어 재발급이 필요할 수 있습니다. 발급에 1주일 걸리는 기관도 있습니다.',
    history: baseHistory('입찰공고문', '자료 없음'),
  },
  {
    id: 'R-06',
    group: '과업 요건',
    title: '총 30시간 이상 프로그램 기획 및 운영',
    companyValue: '보유 커리큘럼 최대 18시간',
    verdict: 'fail',
    source: rfp('세부 과업 나'),
    quote: '총 30시간 이상 프로그램 기획 및 운영',
    evidence: [
      { title: '커리큘럼(교육기획팀 전달)', detail: 'AI 에이전트 실습 포함, 2025.11 개정', value: '18시간', state: 'accepted', source: { format: 'HWPX', file: '커리큘럼(교육기획팀 전달)', at: '과정표' } },
      {
        title: '커리큘럼_최종 / _최종_수정',
        detail: '두 파일 모두 16시간이지만 회차별 시간이 서로 다름',
        value: '16시간',
        state: 'conflict',
        source: { format: 'XLSX', file: '커리큘럼_최종_수정', at: '커리큘럼!D3:D7' },
        conflict: {
          field: '보유 커리큘럼 총 시간',
          rule: '최신 커리큘럼을 정하는 기준이 아직 없어 권장 후보를 두지 않았습니다.',
          candidates: [
            {
              id: 'cur-hwpx',
              value: '18시간',
              note: '6회차 · 2025-11 개정 · 교육기획팀 전달본',
              source: { format: 'HWPX', file: '커리큘럼(교육기획팀 전달)', at: '과정표' },
            },
            {
              id: 'cur-final',
              value: '16시간',
              note: '5회차 · 3·3·4·4·2시간',
              source: { format: 'XLSX', file: '커리큘럼_최종', at: '커리큘럼!D3:D7' },
            },
            {
              id: 'cur-final2',
              value: '16시간',
              note: '5회차 · 3·3·3·4·3시간',
              source: { format: 'XLSX', file: '커리큘럼_최종_수정', at: '커리큘럼!D3:D7' },
            },
          ],
        },
      },
    ],
    reason: '가장 긴 과정도 12시간 모자랍니다. 30시간 편성을 새로 설계해야 합니다.',
    history: baseHistory('제안요청서', '부적합'),
  },
  {
    id: 'R-07',
    group: '과업 요건',
    title: '참여 규모 총 40명 이상 (대학(원)생, 시민)',
    companyValue: '모집 계획 필요',
    verdict: 'check',
    source: rfp('참여 규모'),
    quote: '총 40명 이상 / 대학(원)생, 스마트도시 및 지역문제 해결에 관심많은 일반 시민 등 포함',
    evidence: [
      { title: '대학C 역량강화 제안서', detail: '반별 25명 조건은 다른 공고의 조건이라 그대로 쓸 수 없음', state: 'reference', source: { format: 'HWPX', file: '대학C_역량강화_제안서_최종', at: 'Ⅲ' } },
    ],
    reason: '시민 포함 40명 모집 방안을 제안서에 새로 적어야 합니다.',
    history: baseHistory('제안요청서', '확인 필요'),
  },
  {
    id: 'R-08',
    group: '평가 항목',
    title: '해당 사업 관련 사업실적 (최근 3년)',
    companyValue: '인정 1건 · 확인 필요 1건',
    verdict: 'check',
    source: rfp('작성 요령 · 일반현황'),
    quote: '해당 사업과 관련이 있는 사업실적(최근 3년)을 제시',
    evidence: [
      {
        title: '산업협회 F · 회원사 재직자 데이터 활용 교육',
        detail: '실적증명서 있음 · 2025-11-03 ~ 2025-11-07',
        value: '24,000,000원',
        state: 'accepted',
        source: { format: 'PDF', file: '산업협회F_실적증명서', at: '1쪽' },
      },
      {
        title: '통신대기업 B · 임직원 AI 실무 역량 과정',
        detail: '엑셀 2023-11 ~ 2024-08 · 증명서 2022-11-01 ~ 2023-08-31. 증명서 기준이면 최근 3년(2023-11-02 이후) 밖',
        value: '65,000,000원',
        state: 'conflict',
        source: { format: 'PDF', file: '통신대기업B_실적증명서', at: '1쪽' },
        conflict: {
          field: '통신대기업 B 수행 기간',
          recommendedId: 'b-cert',
          rule: '기간이 서로 다르면 실적증명서를 우선합니다 (1차 인터뷰, 11-23).',
          candidates: [
            {
              id: 'b-cert',
              value: '2022-11-01 ~ 2023-08-31',
              note: '발주처가 발급한 실적증명서',
              source: { format: 'PDF', file: '통신대기업B_실적증명서', at: '1쪽' },
            },
            {
              id: 'b-xlsx',
              value: '2023-11 ~ 2024-08',
              note: '경영지원팀이 정리한 실적 목록',
              source: { format: 'XLSX', file: '수행실적_정리_v3', at: '기업!D2' },
            },
          ],
        },
      },
      {
        title: '대학 대상 교육 10건',
        detail: '실적증명서 없음. 정량 점수에는 못 쓰고 경험 소개로만',
        state: 'reference',
        source: { format: 'XLSX', file: '수행실적_정리_v3', at: '대학!A2:E11' },
      },
    ],
    reason: '기간이 다르면 실적증명서를 우선합니다(11/23 인터뷰). 증명서 기간이면 통신대기업 B는 최근 3년 실적에서 빠집니다.',
    history: baseHistory('제안요청서', '확인 필요'),
  },
  {
    id: 'R-09',
    group: '평가 항목',
    title: '수행 조직 및 인력의 적절성 (강사 프로필)',
    companyValue: '이력서 8건',
    verdict: 'ok',
    source: rfp('평가기준표'),
    quote: '수행 조직 및 인력의 적절성 / 강사 프로필 및 수행 인력 배정 계획',
    evidence: [
      { title: '강사·인력 이력서 8건', detail: '정다솔 이력서 1건은 석사 전공 표기가 서로 다름(산업공학 / 경영공학)', state: 'accepted', source: { format: 'DOCX', file: '이력서_정다솔', at: '학력 표' } },
    ],
    reason: '투입 인력은 충분합니다. 전공 표기 1건은 제안서에 쓰기 전에 확인하세요.',
    history: baseHistory('제안요청서', '적합'),
  },
]

export const groups = ['참가 자격', '제출 서류', '과업 요건', '평가 항목'] as const

/** 에이전트가 판정을 내린 시각(시안용 예시). */
export const JUDGED_AT = '10-28 14:05'
