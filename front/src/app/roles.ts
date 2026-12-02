/* 백엔드 역할 폴더의 화면 표시 이름. 여러 화면(설정 · 팀 설정 · 분석 시작 확인)이 함께 쓴다. */

/** 역할 폴더의 화면 표시 이름. 백엔드 기본 이름에 붙은 개발/테스트 표기를 화면에서는 정리한다 */
export const ROLE_LABEL: Record<string, string> = {
  target_notices: '검토할 공고',
}

/** 백엔드 확인 · 경고 문구 속 역할 이름("검토할 공고 (성능 테스트)")을 화면 표시 이름("검토할 공고")으로 맞춘다 */
export const cleanRoleText = (text: string) => text.replaceAll('검토할 공고 (성능 테스트)', '검토할 공고')
