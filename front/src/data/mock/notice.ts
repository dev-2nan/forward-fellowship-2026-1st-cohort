/* 더미 데이터: 화면 머리(WaybillHeader)와 진행 노선(StepFrame)의 예시 공고(단천산 제2026-93호, 과제 자료 01_예시공고)와 예시 시각.
   앱에서는 고른 공고(CurrentContext)가 있으면 쓰지 않는다. 스토리와 디자인 시스템 문서가 쓴다.
   4 · 5단계의 판정 예시는 judgment.ts 에 있다. */
import type { StepStamps } from '../../app/steps'

export const notice = {
  numberPrefix: '단천산 제',
  numberCode: '2026-93',
  numberSuffix: '호',
  number: '단천산 제2026-93호',
  /** 예시라고 밝힐 때 쓰는 이름 */
  sampleLabel: '예시 공고(단천산 제2026-93호)',
  title: '시민체감형 지역문제 탐사·AI 활용기획 리빙랩 프로젝트 운영',
  owner: '단국대학교 천안캠퍼스 산학협력단',
  amount: '47,200,000',
  amountNote: '부가세 포함',
  deadline: '2026-11-02 11:00',
  method: '협상에 의한 계약',
  consortium: '불허',
  files: 3,
}

/** 각 단계에 도달했을 때 진행 노선에 찍히는 시각과 메모(예시) */
export const stepStamps: StepStamps = {
  search: { time: '10-27 09:12' },
  select: { time: '10-27 16:40' },
  upload: { time: '10-28 14:02', note: '파일 3개' },
  judge: { time: '10-28 14:05', note: '근거 확인 중' },
  result: { time: '10-28 14:10', note: '보고서 작성' },
}
