/* 더미 데이터: "다른 자료와 값 차이"가 있는 인력 카드(UsefulCard) 예시. CardDifferences 스토리가 쓴다.
   실제 분석 기록(2026-12-03)의 인력 카드 하나를 줄인 것이다: 칸 모양 · 위치 글자는 실제 응답 그대로이고,
   사람 · 회사 · 파일 이름은 예시로 바꿨다("인력 예시 A", "(예시)"). */
import type { UsefulCard } from '../back/types'

const proposalD = '02_지난제안서/연구기관 제안서(예시).hwpx'
const proposalC = '02_지난제안서/대학 제안서(예시).hwpx'
const resume = '03_회사자료/인력/인력 예시 A 이력서.pdf'

/** 근거 하나: 파일 · 위치(실제 응답의 위치 칸 그대로) */
const evidence = (original_name: string, location: Record<string, unknown> & { text: string }, quote: string) => ({
  file_id: 'example', original_name, location, quote,
})

export const staffCardWithDifferences: UsefulCard = {
  card_id: 'staff-example-a',
  collection: '인적 정보',
  category: '추천 인력',
  origin: '⑦ 인적 정보',
  label: '인력 예시 A | 책임연구원 | 교육과정 설계, 교육 성과 분석 | 경력 총 13년',
  reasons: ['E25 정성 평가 근거'],
  card: {
    card_id: 'staff-example-a',
    name: '인력 예시 A',
    affiliation: { value: '회사 예시', evidence: [evidence(proposalD, { section: 4, paragraph: 16, table: 36, row: 0, column: 4, text: '구역 5 문단 17 표 37 1행 5열' }, '회사 예시')] },
    career: { value: '총 13년', evidence: [evidence(proposalD, { section: 2, paragraph: 10, table: 27, row: 4, column: 6, text: '구역 3 문단 11 표 28 5행 7열' }, '총 13년')] },
    education: { value: '석사(교육학), 학사(교육학)', evidence: [evidence(proposalD, { section: 4, paragraph: 16, table: 36, row: 1, column: 1, text: '구역 5 문단 17 표 37 2행 2열' }, '석사(교육학), 학사(교육학)')] },
    employment: { value: '상근', evidence: [evidence(proposalD, { section: 2, paragraph: 10, table: 27, row: 4, column: 7, text: '구역 3 문단 11 표 28 5행 8열' }, '상근')] },
    sources: [
      { file_id: 'example', original_name: proposalD, document_type: '지난 제안서', location: { section: 2, paragraph: 10, table: 27, row: 4, column: 1, text: '구역 3 문단 11 표 28 5행 2열' } },
      { file_id: 'example', original_name: proposalC, document_type: '지난 제안서', location: { section: 0, paragraph: 427, table: 39, row: 3, column: 1, text: '구역 1 문단 428 표 40 4행 2열' } },
      { file_id: 'example', original_name: resume, document_type: '이력서', location: { page: 1, table: 0, row: 1, column: 1, text: '1쪽 표 1 2행 2열' } },
    ],
    differences: [
      { field: 'affiliation', field_name: '소속', kind: '표기 차이', other_value: '회사 예시 교육연구소(R&D) 책임연구원', evidence: [evidence(proposalC, { section: 0, paragraph: 427, table: 39, row: 3, column: 2, text: '구역 1 문단 428 표 40 4행 3열' }, '')] },
      { field: 'affiliation', field_name: '소속', kind: '표기 차이', other_value: '회사 예시 교육연구소 책임연구원', evidence: [evidence(resume, { page: 1, table: 0, row: 2, column: 1, text: '1쪽 표 1 3행 2열' }, '')] },
      { field: 'career', field_name: '경력', kind: '표기 차이', other_value: '연구원 예시(2014~2019), 회사 예시 교육연구소(2020~), 교육학 석사', evidence: [evidence(proposalC, { section: 0, paragraph: 443, table: 40, row: 2, column: 2, text: '구역 1 문단 444 표 41 3행 3열' }, '')] },
      { field: 'career', field_name: '경력', kind: '표기 차이', other_value: '연구원 예시(2014~2019), 회사 예시(2020~)', evidence: [evidence(resume, { page: 1, table: 0, row: 5, column: 1, text: '1쪽 표 1 6행 2열' }, '')] },
      { field: 'education', field_name: '학력', kind: '표기 차이', other_value: '교육학 석사', evidence: [evidence(resume, { page: 1, table: 0, row: 3, column: 1, text: '1쪽 표 1 4행 2열' }, '')] },
      { field: 'employment', field_name: '근무 유형', kind: '표기 차이', other_value: '정규', evidence: [evidence(proposalC, { section: 0, paragraph: 427, table: 39, row: 3, column: 3, text: '구역 1 문단 428 표 40 4행 4열' }, '')] },
    ],
  },
}
