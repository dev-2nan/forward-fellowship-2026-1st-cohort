/* 팀 설정(GET /settings)의 예시 응답. 2026-12-01 이 컴퓨터의 분석 백엔드가 실제로 준 fields 그대로다(바꾼 항목 없음 = 모두 기본값).
   화면이 백엔드에 붙기 전 스토리에서 쓴다. */
import type { SettingField, SettingProblem } from '../back/types'

export const sampleTeamFields = [
  {
    "key": "business_domains",
    "label": "사업 영역",
    "description": "회사의 사업 영역 키워드. 공고 주제가 맞는지 보는 기준이다 (부적합 → 비권장, 일부 적합 → 조건부 권장).",
    "input": "text_list",
    "choices": [],
    "list_mode": "replace_all",
    "minimum": null,
    "max_length": null,
    "default": [
      "AI 교육",
      "AI 컨설팅",
      "AX",
      "인공지능",
      "역량진단"
    ],
    "current": [
      "AI 교육",
      "AI 컨설팅",
      "AX",
      "인공지능",
      "역량진단"
    ],
    "changed": false,
    "effect": "다음 분석부터 판정에 씀 (LLM 판정을 새로 부름)"
  },
  {
    "key": "judgment_memo",
    "label": "판단 기준 메모",
    "description": "팀의 판단 기준을 글로 적으면 LLM 판정에 참고로 붙고, 보고서에 어떤 메모로 판정했는지 남는다. 비어 있으면 쓰지 않는다.",
    "input": "long_text",
    "choices": [],
    "list_mode": "",
    "minimum": null,
    "max_length": 1000,
    "default": "",
    "current": "",
    "changed": false,
    "effect": "다음 분석부터 판정에 씀 (LLM 판정을 새로 부름)"
  },
  {
    "key": "similar_performance_years",
    "label": "유사 실적 기간 (년)",
    "description": "공고 기준일부터 이 햇수 안에 끝난 실적만 유사 실적으로 본다.",
    "input": "number",
    "choices": [],
    "list_mode": "",
    "minimum": 1,
    "max_length": null,
    "default": 5,
    "current": 5,
    "changed": false,
    "effect": "다음 분석부터 판정에 씀"
  },
  {
    "key": "company_name",
    "label": "회사 이름",
    "description": "원본 증빙(실적증명서·인증서)의 보유자가 이 회사인지 확인할 때 쓴다.",
    "input": "text",
    "choices": [],
    "list_mode": "",
    "minimum": null,
    "max_length": null,
    "default": "러닝메이트랩",
    "current": "러닝메이트랩",
    "changed": false,
    "effect": "바꾸면 다음 처음 실행 확인·분석 때 자료 파일을 다시 처리함 (기초 정리가 다시 돔)"
  },
  {
    "key": "confidential_keywords",
    "label": "대외비 말",
    "description": "이 말이 파일 경로나 문서 앞부분에 있으면 그 파일은 읽지 않는다.",
    "input": "text_list",
    "choices": [],
    "list_mode": "replace_all",
    "minimum": null,
    "max_length": null,
    "default": [
      "대외비",
      "외부 공유 금지",
      "외부 공유를 금",
      "내부 검토용",
      "사외비"
    ],
    "current": [
      "대외비",
      "외부 공유 금지",
      "외부 공유를 금",
      "내부 검토용",
      "사외비"
    ],
    "changed": false,
    "effect": "바꾸면 다음 처음 실행 확인·분석 때 자료 파일을 다시 처리함 (기초 정리가 다시 돔)"
  },
  {
    "key": "input_folders",
    "label": "역할 폴더",
    "description": "자료 폴더 안에서 역할마다 쓰는 폴더 (자료 폴더 기준 경로, 하위 폴더도 됨).",
    "input": "role_folders",
    "choices": [
      {
        "value": "sample_notices",
        "label": "샘플 공고"
      },
      {
        "value": "past_proposals",
        "label": "지난 제안서"
      },
      {
        "value": "company_records",
        "label": "회사 자료"
      },
      {
        "value": "past_results",
        "label": "결과 자료"
      },
      {
        "value": "target_notices",
        "label": "검토할 공고 (성능 테스트)"
      }
    ],
    "list_mode": "per_key",
    "minimum": null,
    "max_length": null,
    "default": {
      "sample_notices": "01_예시공고",
      "company_records": "03_회사자료",
      "past_proposals": "02_지난제안서",
      "past_results": "04_결과자료",
      "target_notices": "06_성능테스트"
    },
    "current": {
      "sample_notices": "01_예시공고",
      "company_records": "03_회사자료",
      "past_proposals": "02_지난제안서",
      "past_results": "04_결과자료",
      "target_notices": "06_성능테스트"
    },
    "changed": false,
    "effect": "바꾸면 다음 처음 실행 확인·분석 때 자료 파일을 다시 처리함 (기초 정리가 다시 돔)"
  },
  {
    "key": "proof_folders",
    "label": "원본 증빙 폴더",
    "description": "회사 자료 폴더 안에서 이 폴더에 든 파일은 판정 없이 원본 증빙으로 인정한다 (회사 자료 기준 경로 → 종류).",
    "input": "proof_folders",
    "choices": [
      {
        "value": "실적증명서",
        "label": "실적증명서"
      },
      {
        "value": "인증·수상",
        "label": "인증·수상"
      }
    ],
    "list_mode": "replace_all",
    "minimum": null,
    "max_length": null,
    "default": {
      "실적증명": "실적증명서",
      "인증_수상": "인증·수상"
    },
    "current": {
      "실적증명": "실적증명서",
      "인증_수상": "인증·수상"
    },
    "changed": false,
    "effect": "바꾸면 다음 처음 실행 확인·분석 때 자료 파일을 다시 처리함 (기초 정리가 다시 돔)"
  },
  {
    "key": "evaluation_links",
    "label": "평가 연결 키워드",
    "description": "평가 항목 글자에 이 말이 있으면 그 카드 묶음을 근거로 잇는다.",
    "input": "keyword_groups",
    "choices": [
      {
        "value": "실적",
        "label": "실적"
      },
      {
        "value": "필수 정보",
        "label": "필수 정보"
      },
      {
        "value": "인증·수상",
        "label": "인증·수상"
      },
      {
        "value": "인적 정보",
        "label": "인적 정보"
      },
      {
        "value": "커리큘럼",
        "label": "커리큘럼"
      }
    ],
    "list_mode": "per_key",
    "minimum": null,
    "max_length": null,
    "default": {
      "실적": [
        "실적",
        "수행경험",
        "수행 경험",
        "유사사업",
        "유사 사업",
        "수행능력"
      ],
      "필수 정보": [
        "신용",
        "경영상태",
        "경영 상태",
        "재무",
        "매출",
        "자본",
        "부채",
        "기업규모"
      ],
      "인증·수상": [
        "인증",
        "가점",
        "수상",
        "표창",
        "특허",
        "직접생산"
      ],
      "인적 정보": [
        "인력",
        "강사",
        "전문가",
        "투입",
        "자격증",
        "기술자",
        "책임자"
      ],
      "커리큘럼": [
        "교육과정",
        "커리큘럼",
        "교과",
        "교육 내용"
      ]
    },
    "current": {
      "실적": [
        "실적",
        "수행경험",
        "수행 경험",
        "유사사업",
        "유사 사업",
        "수행능력"
      ],
      "필수 정보": [
        "신용",
        "경영상태",
        "경영 상태",
        "재무",
        "매출",
        "자본",
        "부채",
        "기업규모"
      ],
      "인증·수상": [
        "인증",
        "가점",
        "수상",
        "표창",
        "특허",
        "직접생산"
      ],
      "인적 정보": [
        "인력",
        "강사",
        "전문가",
        "투입",
        "자격증",
        "기술자",
        "책임자"
      ],
      "커리큘럼": [
        "교육과정",
        "커리큘럼",
        "교과",
        "교육 내용"
      ]
    },
    "changed": false,
    "effect": "다음 분석부터 판정에 씀"
  }
] as unknown as SettingField[]

/** 같은 응답의 problems. 자료 폴더 안에 검토할 공고 폴더가 아직 없다(오류가 아니라 알림) */
export const sampleTeamProblems: SettingProblem[] = [{"field": "input_folders", "message": "검토할 공고 (성능 테스트) 폴더가 없음: 06_성능테스트"}]
