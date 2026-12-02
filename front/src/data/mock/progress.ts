/* 더미 데이터: 분석 백엔드의 진행 알림(GET /records/{id}/progress) 예시. 스토리에서만 쓴다.
   단계 이름 · 문구 · 상태는 back/README.md "진행 문구" 절의 실제 출력이고, 시각과 기록 이름은 예시다. */
import type { ProgressEvent } from '../back/types'

const event = (stage: string, stage_name: string, stage_number: number, message: string, state: ProgressEvent['state'], time: string, count?: [number, number]): ProgressEvent => ({
  flow: '실행',
  group_id: '20261201-134049_e2b50e',
  group_name: '예시 공고',
  stage,
  stage_name,
  stage_number,
  stage_count: 9,
  current: count?.[0] ?? 0,
  total: count?.[1] ?? 0,
  message,
  state,
  time: `2026-12-01T${time}`,
})

/** 6단계(LLM 판정)를 기다리는 중 */
export const progressRunning: ProgressEvent[] = [
  event('evidence', '근거 준비', 1, '저장된 근거 사용 (환경세팅이 최신)', '저장된 결과 사용', '13:40:49'),
  event('read_files', '파일 읽기', 2, '파일 2개 가운데 2개 읽음', '완료', '13:40:52', [2, 2]),
  event('requirements', '요구 뽑기', 3, '공고 문서 2개에서 요구 810개', '완료', '13:40:58'),
  event('labels', '요구 분류', 4, '받음: 묶음 (1/3)', '완료', '13:41:20', [1, 3]),
  event('code_check', '코드 판정', 5, '자격 요구 211개 가운데 코드가 0개 정함, 평가 항목 125개 가운데 종류를 65개 정함', '완료', '13:41:21'),
  event('llm_judgment', 'LLM 판정', 6, 'LLM 응답 기다리는 중: 묶음 (약 37,213자)', '진행', '13:41:22', [0, 1]),
]

/** 끝까지 마친 상태 */
export const progressFinished: ProgressEvent[] = [
  ...progressRunning.slice(0, 5),
  event('llm_judgment', 'LLM 판정', 6, '받음: 묶음 (1/1)', '완료', '13:43:10', [1, 1]),
  event('verdict', '판정 규칙', 7, '판정: 비권장 (사업 영역 부적합)', '완료', '13:43:10'),
  event('useful_info', '활용 정보', 8, '검증된 문서 3, 비검증 문서 1, 지난 제안서 결과 피드백 2, 기본 필수 문서 15, 기타 정보 6', '완료', '13:43:11'),
  event('finished', '완료', 9, '판정: 비권장', '완료', '13:43:11'),
]
