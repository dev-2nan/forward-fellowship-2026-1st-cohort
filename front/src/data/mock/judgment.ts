/* 더미 데이터: 분석 백엔드(bidkit)의 판정 보고서(GET /records/{id}/report) 예시. 4 · 5단계 스토리와 백엔드 없이 연 화면이 쓴다.
   실제 분석(06_성능테스트/1, 2026-12-01)의 보고서를 줄인 것이다: 요구 20개 · 평가 11개 (원본 요구 650 · 평가 127).
   공고 쪽 값(요구 원문, 공고문 위치, 판정 규칙)은 공개 공고문 그대로이고, 회사 쪽 값(인력 · 발주처 · 실적 · 인증 · 회사 자료 파일)은
   예시로 바꿨다("(예시)", "인력 예시 A"). figure-591f543c92 처럼 내용 없는 카드 ID 는 "카드 내용 없음"을 보이려고 그대로 둔다.
   실제 응답에서 골라 값만 바꿨으므로 칸 모양은 실제 응답과 같다. */
import type { JudgmentReport } from '../back/types'

export const sampleReport: JudgmentReport = {
  "group_id": "20261201-082435_24290c",
  "group_name": "2027년 직업교육훈련 시스템 운영 프로그램 관리용역",
  "notice_date": "2026-11-28",
  "verdict": "비권장",
  "verdict_reasons": [
    {
      "rule": "사업 영역 부적합",
      "subject": "사업 영역",
      "notice_sources": [
        {
          "file_id": "03abbe9b5a1046299208bf9a44efb7fcbda1154841668914926e3130470ee636",
          "original_name": "2027년 직업교육훈련 시스템 운영 프로그램 관리용역/2027년 직업교육훈련 시스템 운영 프로그램 관리용역 입찰공고문.pdf",
          "document_type": "입찰공고문",
          "location": {
            "line": 3,
            "page": 1,
            "section": null,
            "paragraph": null,
            "table": null,
            "row": null,
            "column": null,
            "sheet": null,
            "cell": null,
            "text": "1쪽 3줄"
          },
          "quote": "① 사 업 명 : 2027년 직업교육훈련 시스템 운영 프로그램 관리용역",
          "personal_info": []
        },
        {
          "file_id": "03abbe9b5a1046299208bf9a44efb7fcbda1154841668914926e3130470ee636",
          "original_name": "2027년 직업교육훈련 시스템 운영 프로그램 관리용역/2027년 직업교육훈련 시스템 운영 프로그램 관리용역 입찰공고문.pdf",
          "document_type": "입찰공고문",
          "location": {
            "line": 4,
            "page": 1,
            "section": null,
            "paragraph": null,
            "table": null,
            "row": null,
            "column": null,
            "sheet": null,
            "cell": null,
            "text": "1쪽 4줄"
          },
          "quote": "② 사업기간 : 2027.1.1. ~ 2027.12.31. (12개월)",
          "personal_info": []
        },
        {
          "file_id": "03abbe9b5a1046299208bf9a44efb7fcbda1154841668914926e3130470ee636",
          "original_name": "2027년 직업교육훈련 시스템 운영 프로그램 관리용역/2027년 직업교육훈련 시스템 운영 프로그램 관리용역 입찰공고문.pdf",
          "document_type": "입찰공고문",
          "location": {
            "line": 5,
            "page": 1,
            "section": null,
            "paragraph": null,
            "table": null,
            "row": null,
            "column": null,
            "sheet": null,
            "cell": null,
            "text": "1쪽 5줄"
          },
          "quote": "③ 사업내용 : 첨부 ‘제안요청서’ 참조",
          "personal_info": []
        }
      ],
      "company_cards": [],
      "company_sources": [],
      "explanation": "중심 과업은 종합정보시스템(그룹웨어) 운영과 시스템인프라 유지보수입니다. 회사의 사업 영역(AI 교육, AI 컨설팅, AX, 인공지능, 역량진단)에 들지 않고, 비슷한 정보시스템 유지보수 실적도 없습니다. (주제 글자에 사업 영역 키워드 없음) (작업 폴더 설정의 사업 영역 키워드: AI 교육, AI 컨설팅, AX, 인공지능, 역량진단)",
      "decided_by": ""
    },
    {
      "rule": "자격 요구 미충족",
      "subject": "R20 ④ 공고일 기준 최근 3년 이내에 동종 정보시스템 또는 유지보수 수행준공실적이 2.5억 원 이상인 업체 (수",
      "notice_sources": [
        {
          "file_id": "03abbe9b5a1046299208bf9a44efb7fcbda1154841668914926e3130470ee636",
          "original_name": "2027년 직업교육훈련 시스템 운영 프로그램 관리용역/2027년 직업교육훈련 시스템 운영 프로그램 관리용역 입찰공고문.pdf",
          "document_type": "입찰공고문",
          "location": {
            "line": 7,
            "page": 2,
            "section": null,
            "paragraph": null,
            "table": null,
            "row": null,
            "column": null,
            "sheet": null,
            "cell": null,
            "text": "2쪽 7줄"
          },
          "quote": "④ 공고일 기준 최근 3년 이내에 동종 정보시스템 또는 유지보수",
          "personal_info": []
        }
      ],
      "company_cards": [
        "perf-fa0306cff6",
        "perf-bdfbed2bdc"
      ],
      "company_sources": [
        {
          "file_id": "example-perf-xlsx",
          "original_name": "03_회사자료/실적정리(예시).xlsx",
          "document_type": "실적 정리",
          "location": {
            "line": null,
            "page": null,
            "section": null,
            "paragraph": null,
            "table": null,
            "row": null,
            "column": null,
            "sheet": "공공",
            "cell": "C3",
            "text": "시트 공공 C3"
          }
        },
        {
          "file_id": "example-past-hwpx",
          "original_name": "02_지난제안서/지난제안서(예시).hwpx",
          "document_type": "지난 제안서",
          "location": {
            "line": null,
            "page": null,
            "section": null,
            "paragraph": null,
            "table": null,
            "row": null,
            "column": null,
            "sheet": null,
            "cell": null,
            "text": "구역 8 문단 14 표 49 5행 3열"
          }
        }
      ],
      "explanation": "최근 3년 안에 정보시스템 또는 유지보수 단일 실적 2.5억 원 이상은 없습니다. 가장 큰 최근 실적은 AI 도입 기술 자문(예시) 7,000만 원입니다.",
      "decided_by": "LLM:claude-sonnet-5-5"
    },
    {
      "rule": "자격 요구 미충족",
      "subject": "R187 5) 공고일 기준 최근3년 이내에 동종 정보시스템구축 또는 유지보수 수행준공실적이 2억 이상인 업체(수행실적",
      "notice_sources": [
        {
          "file_id": "66c648d3e73808579b7693919daf067bed20c15ebadd8dd123c281e34e24dad2",
          "original_name": "2027년 직업교육훈련 시스템 운영 프로그램 관리용역/2027년 직업교육훈련 시스템 운영 프로그램 관리용역 제안요청서.pdf",
          "document_type": "제안요청서",
          "location": {
            "line": 18,
            "page": 24,
            "section": null,
            "paragraph": null,
            "table": null,
            "row": null,
            "column": null,
            "sheet": null,
            "cell": null,
            "text": "24쪽 18줄"
          },
          "quote": "5) 공고일 기준 최근3년 이내에 동종 정보시스템구축 또는 유지보수 수행준공실적이 2억",
          "personal_info": []
        }
      ],
      "company_cards": [
        "perf-fa0306cff6"
      ],
      "company_sources": [
        {
          "file_id": "example-perf-xlsx",
          "original_name": "03_회사자료/실적정리(예시).xlsx",
          "document_type": "실적 정리",
          "location": {
            "line": null,
            "page": null,
            "section": null,
            "paragraph": null,
            "table": null,
            "row": null,
            "column": null,
            "sheet": "공공",
            "cell": "C3",
            "text": "시트 공공 C3"
          }
        },
        {
          "file_id": "example-past-hwpx",
          "original_name": "02_지난제안서/지난제안서(예시).hwpx",
          "document_type": "지난 제안서",
          "location": {
            "line": null,
            "page": null,
            "section": null,
            "paragraph": null,
            "table": null,
            "row": null,
            "column": null,
            "sheet": null,
            "cell": null,
            "text": "구역 8 문단 14 표 49 5행 3열"
          }
        }
      ],
      "explanation": "최근 3년 안에 동종 정보시스템 구축이나 유지보수 단일 실적 2억 원 이상이 없습니다.",
      "decided_by": "LLM:claude-sonnet-5-5"
    }
  ],
  "conditions": [],
  "topic": {
    "fit": "부적합",
    "domains": [],
    "reason": "중심 과업은 종합정보시스템(그룹웨어) 운영과 시스템인프라 유지보수입니다. 회사의 사업 영역(AI 교육, AI 컨설팅, AX, 인공지능, 역량진단)에 들지 않고, 비슷한 정보시스템 유지보수 실적도 없습니다. (주제 글자에 사업 영역 키워드 없음)",
    "decided_by": "LLM:claude-sonnet-5-5"
  },
  "requirements": [
    {
      "card_id": "requirement-0d0afe03e4",
      "number": "R20",
      "kind": "자격",
      "category": "참가 자격",
      "text": "④ 공고일 기준 최근 3년 이내에 동종 정보시스템 또는 유지보수 수행준공실적이 2.5억 원 이상인 업체 (수행실적은 단일계약실적임)",
      "status": "미충족",
      "decided_by": "LLM:claude-sonnet-5-5",
      "card_ids": [
        "perf-fa0306cff6",
        "perf-bdfbed2bdc"
      ],
      "reason": "최근 3년 안에 정보시스템 또는 유지보수 단일 실적 2.5억 원 이상은 없습니다. 가장 큰 최근 실적은 AI 도입 기술 자문(예시) 7,000만 원입니다."
    },
    {
      "card_id": "requirement-905509e2ee",
      "number": "R187",
      "kind": "자격",
      "category": "참가 자격",
      "text": "5) 공고일 기준 최근3년 이내에 동종 정보시스템구축 또는 유지보수 수행준공실적이 2억 이상인 업체(수행실적은 단일계약 기준임)로 실적증명서를 제출한 업체",
      "status": "미충족",
      "decided_by": "LLM:claude-sonnet-5-5",
      "card_ids": [
        "perf-fa0306cff6"
      ],
      "reason": "최근 3년 안에 동종 정보시스템 구축이나 유지보수 단일 실적 2억 원 이상이 없습니다."
    },
    {
      "card_id": "requirement-f46ba50dee",
      "number": "R16",
      "kind": "자격",
      "category": "참가 자격",
      "text": "① 지방자치단체를 당사자로 하는 계약에 관한 법률 시행령 제13조 및 동법 시행규칙 제14조 규정에 의한 자격을 구비한 업체로서 소프트웨어 진흥법에 의한 소프트웨어사업자 (컴퓨터관련서비스사업)로 등록된 업체",
      "status": "확인 필요",
      "decided_by": "LLM:claude-sonnet-5-5",
      "card_ids": [
        "figure-591f543c92"
      ],
      "reason": "업종에 응용 소프트웨어 개발 및 공급업은 있지만, 소프트웨어사업자(컴퓨터관련서비스) 등록 여부는 카드로 알 수 없습니다."
    },
    {
      "card_id": "requirement-85fe03dc6f",
      "number": "R18",
      "kind": "자격",
      "category": "참가 자격",
      "text": "② 입찰공고일 전일부터 입찰일(낙찰자는 계약체결일)까지 주된 영업소가 서울특별시에 소재한 업체이어야 합니다.",
      "status": "확인 필요",
      "decided_by": "LLM:claude-sonnet-5-5",
      "card_ids": [
        "figure-ef4403031e"
      ],
      "reason": "소재지 카드가 '[주소]'로 비어 있어 주된 영업소가 서울인지 알 수 없습니다."
    },
    {
      "card_id": "requirement-44691fd591",
      "number": "R19",
      "kind": "자격",
      "category": "참가 자격",
      "text": "③ 중소기업청 고시 “중소기업자간 경쟁제품 직접생산 확인기준”에 의거 「직접생산 확인증명서」를 소지한 업체 (경쟁제품명 : 전산업무(소프트웨어)개발, 세부품명 : 소프트웨어 유지 및 지원서비스(세부품명번호 10자리 8111229901)로 증명서에 명기)",
      "status": "확인 필요",
      "decided_by": "LLM:claude-sonnet-5-5",
      "card_ids": [],
      "reason": "직접생산 확인증명서(소프트웨어 유지 및 지원서비스)를 보유하는지 카드로 알 수 없습니다."
    },
    {
      "card_id": "requirement-e0ec671063",
      "number": "R21",
      "kind": "자격",
      "category": "참가 자격",
      "text": "⑤ 설치기기 및 솔루션 제공자로부터 기술지원 확약서를 제출한 업체",
      "status": "확인 필요",
      "decided_by": "LLM:claude-sonnet-5-5",
      "card_ids": [],
      "reason": "설치기기 및 솔루션 제공사의 기술지원 확약서를 받을 수 있는지 카드로 알 수 없습니다."
    },
    {
      "card_id": "requirement-daffcfe511",
      "number": "R27",
      "kind": "자격",
      "category": "제출 서류",
      "text": "④ 소프트웨어 사업자신고서 사본 1부(원본 대조필 명기 후 날인)",
      "status": "확인 필요",
      "decided_by": "LLM:claude-sonnet-5-5",
      "card_ids": [],
      "reason": "소프트웨어 사업자신고서가 있는지 카드로 알 수 없습니다."
    },
    {
      "card_id": "requirement-665876e1e7",
      "number": "R28",
      "kind": "자격",
      "category": "제출 서류",
      "text": "⑤ 직접생산 확인증명서 1부",
      "status": "확인 필요",
      "decided_by": "LLM:claude-sonnet-5-5",
      "card_ids": [],
      "reason": "직접생산 확인증명서가 있는지 카드로 알 수 없습니다."
    },
    {
      "card_id": "requirement-3a2b1aa000",
      "number": "R250",
      "kind": "자격",
      "category": "참가 자격",
      "text": "3) 참여인력(제안서 인력)은 입찰 공고일 현재 제안업체 (공동수급체 포함) 구성원의 자사인력으로 구성하여야 한다.",
      "status": "확인 필요",
      "decided_by": "LLM:claude-sonnet-5-5",
      "card_ids": [],
      "reason": "참여인력을 자사 인력으로만 구성해야 합니다. 정보시스템 운영·유지보수 경력 인력이 카드에 없어 구성 가능한지 알 수 없습니다."
    },
    {
      "card_id": "requirement-fb3952871a",
      "number": "R8",
      "kind": "자격",
      "category": "제출 서류",
      "text": "○ 장 소 : 서울특별시 기술교육원 동부캠퍼스 총무팀 (담당 : 정승모 대리 02)440-5513) (서울특별시 강동구 고덕로 183)",
      "status": "제출 준비",
      "decided_by": "LLM:claude-sonnet-5-5",
      "card_ids": [],
      "reason": "제안서와 가격입찰서를 동부캠퍼스 총무팀에 제출하는 절차입니다."
    },
    {
      "card_id": "requirement-20620338fd",
      "number": "R9",
      "kind": "자격",
      "category": "제출 서류",
      "text": "※ 발주부서(동부캠퍼스 총무팀)에 제안서 및 가격입찰서를 제출 완료한 업체만 입찰참가 등록서류 제출가능 (접수증 지참)",
      "status": "제출 준비",
      "decided_by": "LLM:claude-sonnet-5-5",
      "card_ids": [],
      "reason": "제안서와 가격입찰서를 먼저 제출해 접수증을 받아야 입찰참가 등록을 할 수 있습니다."
    },
    {
      "card_id": "requirement-38ba690211",
      "number": "R22",
      "kind": "자격",
      "category": "제출 서류",
      "text": "5. 입찰참가 등록신청 구비서류 : 순서대로 총무팀 정승모 대리 제출",
      "status": "제출 준비",
      "decided_by": "LLM:claude-sonnet-5-5",
      "card_ids": [],
      "reason": "입찰참가 등록 서류를 순서대로 제출하는 일입니다."
    },
    {
      "card_id": "requirement-54d14600c1",
      "number": "R23",
      "kind": "자격",
      "category": "제출 서류",
      "text": "① 입찰참가신청서【서식 제10호】 및 접수증(발주부서 발급) 1부",
      "status": "제출 준비",
      "decided_by": "LLM:claude-sonnet-5-5",
      "card_ids": [],
      "reason": "입찰참가신청서와 접수증을 작성해 제출합니다."
    },
    {
      "card_id": "requirement-b57ac84b7e",
      "number": "R24",
      "kind": "자격",
      "category": "제출 서류",
      "text": "② 사업자등록증 사본 1부(원본 대조필 명기 후 날인)",
      "status": "제출 준비",
      "decided_by": "LLM:claude-sonnet-5-5",
      "card_ids": [],
      "reason": "사업자등록증 사본에 원본 대조필을 적고 날인해 제출합니다."
    },
    {
      "card_id": "requirement-de9069f084",
      "number": "R15",
      "kind": "자격",
      "category": "참가 자격",
      "text": "3. 입찰참가자격 : 아래의 자격을 모두 갖춘 자",
      "status": "해당 없음",
      "decided_by": "LLM:claude-sonnet-5-5",
      "card_ids": [],
      "reason": "아래 자격을 모두 갖춰야 한다는 총괄 조항입니다."
    },
    {
      "card_id": "requirement-14ecd673ad",
      "number": "R17",
      "kind": "자격",
      "category": "참가 자격",
      "text": "※ 본 사업은 「소프트웨어 진흥법」 제48조 제2항 관련 「중소 소프트웨어사업자의 사업 참여 지원에 관한 지침」 별표1 대기업인 소프트웨어사업자가 참여할 수 있는 사업금액의 하한 (과학기술정보통신부고시 제2026-67호)에 의거 대기업 참여제한 사업임.",
      "status": "해당 없음",
      "decided_by": "LLM:claude-sonnet-5-5",
      "card_ids": [
        "figure-2ba8976f7a",
        "figure-d223cb1bd0"
      ],
      "reason": "대기업이 참여할 수 없다는 제한입니다. 직원 42명, 매출 31억 원이라 대기업으로 보이지 않습니다."
    },
    {
      "card_id": "requirement-6150b2cdd8",
      "number": "R1",
      "kind": "기타",
      "category": "사업 개요",
      "text": "① 사 업 명 : 2027년 직업교육훈련 시스템 운영 프로그램 관리용역",
      "status": "해당 없음",
      "decided_by": "코드",
      "card_ids": [],
      "reason": ""
    },
    {
      "card_id": "requirement-1527b5be40",
      "number": "R2",
      "kind": "기타",
      "category": "사업 개요",
      "text": "② 사업기간 : 2027.1.1. ~ 2027.12.31. (12개월)",
      "status": "해당 없음",
      "decided_by": "코드",
      "card_ids": [],
      "reason": ""
    },
    {
      "card_id": "requirement-982722f675",
      "number": "R3",
      "kind": "기타",
      "category": "사업 개요",
      "text": "③ 사업내용 : 첨부 ‘제안요청서’ 참조",
      "status": "해당 없음",
      "decided_by": "코드",
      "card_ids": [],
      "reason": ""
    },
    {
      "card_id": "requirement-03d12e4a3f",
      "number": "R4",
      "kind": "기타",
      "category": "일정",
      "text": "④ 사업설명회 : 제안요청서로 갈음",
      "status": "해당 없음",
      "decided_by": "코드",
      "card_ids": [],
      "reason": ""
    }
  ],
  "evaluations": [
    {
      "card_id": "requirement-24a0b214bf",
      "number": "E23",
      "text": "평가부문: 기술 능력 평가 (90점) 정량적 평가 (20점) | 평가항목: 보유인력 기술상태 ∘ 사업 참여인력의 기술상태를 기술 등급으로 평가 | 배점기준: 6 | 평가자: 사업 담당자",
      "type": "정량",
      "original_type": "",
      "type_decided_by": "코드",
      "other_reason": "",
      "links": [
        "인적 정보"
      ],
      "card_ids": [
        "staff-a1dcabd538",
        "staff-c4593e57ce",
        "staff-aa24560e61"
      ],
      "reason": "참여인력의 SW기술자 기술등급 증빙이 필요합니다. 카드의 인력은 교육·데이터 분석 중심이라 정보시스템 운영 기술자 등급을 인정받을지 알 수 없습니다.",
      "max_points": 6.0,
      "expected_points": 0.0,
      "strengths": [],
      "gaps": [],
      "questions": [],
      "past_opinions": [],
      "feedback_ids": [],
      "repeated_in": []
    },
    {
      "card_id": "requirement-0e41d34687",
      "number": "E25",
      "text": "평가부문: 기술 능력 평가 (90점) 정량적 평가 (20점) | 평가항목: 경영상태 ∘ 기업신용평가 등급확인서 | 배점기준: 6 | 평가자: 사업 담당자",
      "type": "정량",
      "original_type": "",
      "type_decided_by": "코드",
      "other_reason": "",
      "links": [
        "필수 정보"
      ],
      "card_ids": [
        "figure-374ceb125c"
      ],
      "reason": "신용평가등급 B0(예시)는 평점표의 B+/B0/B- 구간(4.80점)에 해당합니다.",
      "max_points": 6.0,
      "expected_points": 4.8,
      "strengths": [],
      "gaps": [],
      "questions": [],
      "past_opinions": [],
      "feedback_ids": [],
      "repeated_in": []
    },
    {
      "card_id": "requirement-28d4cb8d44",
      "number": "E26",
      "text": "평가부문: 기술 능력 평가 (90점) 정량적 평가 (20점) | 평가항목: 신인도 ∘ 기술(품질)인증 보유 | 배점기준: 1 | 평가자: 사업 담당자",
      "type": "정량",
      "original_type": "",
      "type_decided_by": "코드",
      "other_reason": "",
      "links": [
        "인증·수상"
      ],
      "card_ids": [
        "cert-29ffaf67a8"
      ],
      "reason": "품질경영 인증(예시)은 신제품·신기술·특허·GS·성능인증 등 인정 목록에 들지 않습니다.",
      "max_points": 1.0,
      "expected_points": 0.0,
      "strengths": [],
      "gaps": [],
      "questions": [],
      "past_opinions": [],
      "feedback_ids": [],
      "repeated_in": []
    },
    {
      "card_id": "requirement-0f6a092bf9",
      "number": "E27",
      "text": "평가부문: 기술 능력 평가 (90점) 정량적 평가 (20점) | 평가항목: 신인도 ∘ 혁신형 중소기업 | 배점기준: 1 | 평가자: 사업 담당자",
      "type": "정량",
      "original_type": "",
      "type_decided_by": "코드",
      "other_reason": "",
      "links": [
        "인증·수상"
      ],
      "card_ids": [
        "cert-c87e29f798"
      ],
      "reason": "유효기간 안의 벤처기업확인서가 있어 혁신형 중소기업 점수를 받을 수 있습니다.",
      "max_points": 1.0,
      "expected_points": 1.0,
      "strengths": [],
      "gaps": [],
      "questions": [],
      "past_opinions": [],
      "feedback_ids": [],
      "repeated_in": []
    },
    {
      "card_id": "requirement-d87b8933b5",
      "number": "E33",
      "text": "평가부문: 기술 능력 평가 (90점) 정성적 평가 (70점) | 평가항목: 사업에 대한 이해 ∘ 대상 업무 이해도 및 유사사업 경험 | 배점기준: 20 | 평가자: 평가 위원회 위원",
      "type": "정성",
      "original_type": "",
      "type_decided_by": "코드",
      "other_reason": "",
      "links": [
        "실적"
      ],
      "card_ids": [
        "perf-fa0306cff6"
      ],
      "reason": "대상 업무 이해도와 유사사업 경험이 약합니다.",
      "max_points": null,
      "expected_points": null,
      "strengths": [
        "AI 도입 기술 자문, 학습 플랫폼 운영 등 일부 IT 관련 경험이 있습니다."
      ],
      "gaps": [
        "공고 대상인 정보시스템(그룹웨어·종합정보시스템) 운영·유지보수 실적이 없습니다.",
        "Windows Server 2008, C#, Delphi, MS-SQL 2005 환경 경험이 카드에 없습니다."
      ],
      "questions": [
        "유사 공공기관 정보시스템 운영 실적이 따로 있습니까?"
      ],
      "past_opinions": [],
      "feedback_ids": [],
      "repeated_in": []
    },
    {
      "card_id": "requirement-15aa634884",
      "number": "E34",
      "text": "평가부문: 기술 능력 평가 (90점) 정성적 평가 (70점) | 평가항목: 사업에 대한 이해 - 목표 및 내용의 이해도 | 배점기준: (6) | 평가자: 평가 위원회 위원",
      "type": "정성",
      "original_type": "",
      "type_decided_by": "코드",
      "other_reason": "",
      "links": [
        "진입 요구 조건",
        "커리큘럼",
        "인적 정보"
      ],
      "card_ids": [
        "staff-a1dcabd538"
      ],
      "reason": "교육 사업 경험은 있으나 시스템 운영 용역에 대한 이해 근거가 부족합니다.",
      "max_points": null,
      "expected_points": null,
      "strengths": [
        "공공기관·대학 사업 수행 경험이 있습니다."
      ],
      "gaps": [
        "정보시스템 운영 관리 용역의 목표와 내용을 다룬 대응 사례가 없습니다."
      ],
      "questions": [
        "이 사업 범위(MAR, MHR, PSR)를 소화할 인력과 파트너가 확보되어 있습니까?"
      ],
      "past_opinions": [
        "수행 실적의 사업 범위가 이번 과업과 달라 이해도가 낮다는 의견 (예시)"
      ],
      "feedback_ids": [],
      "repeated_in": []
    },
    {
      "card_id": "requirement-d3c85a3991",
      "number": "E36",
      "text": "평가부문: 기술 능력 평가 (90점) 정성적 평가 (70점) | 평가항목: 사업에 대한 이해 - 제안서 작성의 성실성 및 제안요청서와의 부합성 | 배점기준: (4) | 평가자: 평가 위원회 위원",
      "type": "정성",
      "original_type": "",
      "type_decided_by": "코드",
      "other_reason": "",
      "links": [
        "진입 요구 조건",
        "커리큘럼",
        "인적 정보"
      ],
      "card_ids": [
        "curriculum-2572f58b98"
      ],
      "reason": "제안요청서와의 부합성은 작성할 때 확인해야 합니다.",
      "max_points": null,
      "expected_points": null,
      "strengths": [
        "공고 요구사항에 대응하는 사례 정리 경험이 있습니다."
      ],
      "gaps": [
        "이 공고의 요구사항에 대한 대응 사례가 없습니다."
      ],
      "questions": [],
      "past_opinions": [],
      "feedback_ids": [],
      "repeated_in": []
    },
    {
      "card_id": "requirement-f1f6dd05fa",
      "number": "E13",
      "text": "- 입찰가격평가 : 10점 m 종합평가점수산출",
      "type": "가격",
      "original_type": "",
      "type_decided_by": "코드",
      "other_reason": "",
      "links": [],
      "card_ids": [],
      "reason": "",
      "max_points": null,
      "expected_points": null,
      "strengths": [],
      "gaps": [],
      "questions": [],
      "past_opinions": [],
      "feedback_ids": [],
      "repeated_in": []
    },
    {
      "card_id": "requirement-dfe4362ba3",
      "number": "E24",
      "text": "평가부문: 기술 능력 평가 (90점) 정량적 평가 (20점) | 평가항목: 사업수행경험 (실적) ∘ 입찰공고일 기준 최근 3년간 동종 사업실적 | 배점기준: 6 | 평가자: 사업 담당자",
      "type": "기타",
      "original_type": "정량",
      "type_decided_by": "코드",
      "other_reason": "환경세팅의 근거 카드와 잇지 못함",
      "links": [
        "실적"
      ],
      "card_ids": [],
      "reason": "최근 3년 안에 2.5억 원 이상 동종 단일 실적이 없어 점수를 받기 어렵습니다.",
      "max_points": 6.0,
      "expected_points": 0.0,
      "strengths": [],
      "gaps": [],
      "questions": [],
      "past_opinions": [],
      "feedback_ids": [],
      "repeated_in": []
    },
    {
      "card_id": "requirement-02b194feba",
      "number": "E1",
      "text": "① 입찰참가자로부터 제안서를 제출 받아 「지방자치단체 입찰시 낙찰자 결정 기준」 [시행 2026. 11. 2.] [행정안전부 예규 제393호, 2026. 10. 30., 일부개정] 에 의거 제안서 평가위원회를 구성 ‧ 평가하여 협상적격자 선정 및 협상순위를 결정하고, 협상절차를 통하여 낙찰자 결정",
      "type": "안내",
      "original_type": "",
      "type_decided_by": "LLM:claude-sonnet-5-5",
      "other_reason": "",
      "links": [],
      "card_ids": [],
      "reason": "평가 절차와 낙찰자 결정 방식 안내입니다.",
      "max_points": null,
      "expected_points": null,
      "strengths": [],
      "gaps": [],
      "questions": [],
      "past_opinions": [],
      "feedback_ids": [],
      "repeated_in": []
    },
    {
      "card_id": "requirement-45b278380d",
      "number": "E2",
      "text": "다. 낙찰자 결정방식 : 협상에 의한 계약",
      "type": "안내",
      "original_type": "",
      "type_decided_by": "LLM:claude-sonnet-5-5",
      "other_reason": "",
      "links": [],
      "card_ids": [],
      "reason": "낙찰자 결정방식 안내입니다.",
      "max_points": null,
      "expected_points": null,
      "strengths": [],
      "gaps": [],
      "questions": [],
      "past_opinions": [],
      "feedback_ids": [],
      "repeated_in": []
    }
  ],
  "quantitative_expected": 5.8,
  "quantitative_max": 14.0,
  "similar_performance": [],
  "useful": {
    "검증된 문서": [
      {
        "card_id": "cert-29ffaf67a8",
        "collection": "인증·수상",
        "category": "검증된 문서",
        "origin": "① 원본 증빙",
        "label": "인증·수상 | 원본 증빙 | 인증 | 품질경영 인증서(예시) | 유효기간 ~ 2026-05-14 | 출처: 인증·수상",
        "reasons": [
          "E26 정량 평가 근거"
        ],
        "card": {
          "card_id": "cert-29ffaf67a8",
          "sources": [
            {
              "file_id": "example-cert-1",
              "original_name": "03_회사자료/인증_수상/품질인증서(예시).pdf",
              "document_type": "인증·수상",
              "location": {
                "line": 1,
                "page": 1,
                "section": null,
                "paragraph": null,
                "table": null,
                "row": null,
                "column": null,
                "sheet": null,
                "cell": null,
                "text": "1쪽 1줄"
              }
            }
          ]
        }
      },
      {
        "card_id": "cert-c87e29f798",
        "collection": "인증·수상",
        "category": "검증된 문서",
        "origin": "① 원본 증빙",
        "label": "인증·수상 | 원본 증빙 | 확인 | 벤처기업확인서(예시) | 유효기간 2025-09-22 ~ 2028-09-21 | 출처: 인증·수상",
        "reasons": [
          "E27 정량 평가 근거",
          "LLM 추천: 벤처기업확인서로 혁신형 중소기업 신인도 점수를 받을 수 있습니다."
        ],
        "card": {
          "card_id": "cert-c87e29f798",
          "sources": [
            {
              "file_id": "example-cert-2",
              "original_name": "03_회사자료/인증_수상/벤처기업확인서(예시).pdf",
              "document_type": "인증·수상",
              "location": {
                "line": 1,
                "page": 1,
                "section": null,
                "paragraph": null,
                "table": null,
                "row": null,
                "column": null,
                "sheet": null,
                "cell": null,
                "text": "1쪽 1줄"
              }
            }
          ]
        }
      }
    ],
    "비검증 문서": [
      {
        "card_id": "perf-fa0306cff6",
        "collection": "실적",
        "category": "비검증 문서",
        "origin": "② 엑셀 정리",
        "label": "실적 | 엑셀 정리 | 발주처 예시기관 A | AI 도입 기술 자문(예시) | 기간 2025-03 ~ 2025-09 | 금액 70,000,000원 (예시) | 출처: 실적 정리, 지난 제안서",
        "reasons": [
          "E33 정성 평가 근거"
        ],
        "card": {
          "card_id": "perf-fa0306cff6",
          "sources": [
            {
              "file_id": "example-perf-xlsx",
              "original_name": "03_회사자료/실적정리(예시).xlsx",
              "document_type": "실적 정리",
              "location": {
                "line": null,
                "page": null,
                "section": null,
                "paragraph": null,
                "table": null,
                "row": null,
                "column": null,
                "sheet": "공공",
                "cell": "C3",
                "text": "시트 공공 C3"
              }
            },
            {
              "file_id": "example-past-hwpx",
              "original_name": "02_지난제안서/지난제안서(예시).hwpx",
              "document_type": "지난 제안서",
              "location": {
                "line": null,
                "page": null,
                "section": null,
                "paragraph": null,
                "table": null,
                "row": null,
                "column": null,
                "sheet": null,
                "cell": null,
                "text": "구역 8 문단 14 표 49 5행 3열"
              }
            }
          ]
        }
      }
    ],
    "지난 제안서 결과 피드백": [
      {
        "card_id": "result-81b828a806",
        "collection": "결과 피드백",
        "category": "지난 제안서 결과 피드백",
        "origin": "⑧ 결과 피드백",
        "label": "결과 피드백 | 탈락 | 2025-09-02 | 플랫폼 고도화 사업(예시) 평가 결과 | 평가 항목: 수행 실적, 기술 방안, 사업 관리",
        "reasons": [
          "E34 같은 이름의 지난 평가의견",
          "LLM 추천: 수행 실적 · 기술 방안 항목으로 탈락한 피드백이라 이번 평가 항목과 겹칩니다."
        ],
        "card": {
          "card_id": "result-81b828a806",
          "sources": [
            {
              "file_id": "example-result",
              "original_name": "04_결과자료/평가의견(예시).pdf",
              "document_type": "평가의견",
              "location": {
                "line": 3,
                "page": 1,
                "section": null,
                "paragraph": null,
                "table": null,
                "row": null,
                "column": null,
                "sheet": null,
                "cell": null,
                "text": "1쪽 3줄"
              }
            }
          ]
        }
      }
    ],
    "기본 필수 문서": [
      {
        "card_id": "staff-a1dcabd538",
        "collection": "인적 정보",
        "category": "기본 필수 문서",
        "origin": "⑦ 인적 정보",
        "label": "인적 정보 | 인력 예시 A | 이사 | 교육과정 설계, 데이터 분석 | 경력 총 17년 | 출처: 이력서",
        "reasons": [
          "E23 정량 평가 근거"
        ],
        "card": {
          "card_id": "staff-a1dcabd538",
          "sources": [
            {
              "file_id": "example-staff-a1dcabd538",
              "original_name": "03_회사자료/인력/이력서_인력A(예시).docx",
              "document_type": "이력서",
              "location": {
                "line": null,
                "page": null,
                "section": null,
                "paragraph": 2,
                "table": null,
                "row": null,
                "column": null,
                "sheet": null,
                "cell": null,
                "text": "문단 3"
              }
            }
          ]
        }
      },
      {
        "card_id": "staff-c4593e57ce",
        "collection": "인적 정보",
        "category": "기본 필수 문서",
        "origin": "⑦ 인적 정보",
        "label": "인적 정보 | 인력 예시 B | 이사 | 교육과정 설계, 데이터 분석 | 경력 총 15년 | 출처: 이력서",
        "reasons": [
          "E23 정량 평가 근거"
        ],
        "card": {
          "card_id": "staff-c4593e57ce",
          "sources": [
            {
              "file_id": "example-staff-c4593e57ce",
              "original_name": "03_회사자료/인력/이력서_인력B(예시).docx",
              "document_type": "이력서",
              "location": {
                "line": null,
                "page": null,
                "section": null,
                "paragraph": 2,
                "table": null,
                "row": null,
                "column": null,
                "sheet": null,
                "cell": null,
                "text": "문단 3"
              }
            }
          ]
        }
      },
      {
        "card_id": "staff-aa24560e61",
        "collection": "인적 정보",
        "category": "기본 필수 문서",
        "origin": "⑦ 인적 정보",
        "label": "인적 정보 | 인력 예시 C | 책임연구원 | 교육과정 설계, 데이터 분석 | 경력 총 13년 | 출처: 이력서",
        "reasons": [
          "E23 정량 평가 근거"
        ],
        "card": {
          "card_id": "staff-aa24560e61",
          "sources": [
            {
              "file_id": "example-staff-aa24560e61",
              "original_name": "03_회사자료/인력/이력서_인력C(예시).docx",
              "document_type": "이력서",
              "location": {
                "line": null,
                "page": null,
                "section": null,
                "paragraph": 2,
                "table": null,
                "row": null,
                "column": null,
                "sheet": null,
                "cell": null,
                "text": "문단 3"
              }
            }
          ]
        }
      },
      {
        "card_id": "figure-374ceb125c",
        "collection": "필수 정보",
        "category": "기본 필수 문서",
        "origin": "④ 필수 정보",
        "label": "필수 정보 | 신용평가등급: B0 (예시) | 기준 2026-10-16",
        "reasons": [
          "E25 정량 평가 근거"
        ],
        "card": {
          "card_id": "figure-374ceb125c",
          "sources": [
            {
              "file_id": "example-intro",
              "original_name": "03_회사자료/회사소개서(예시).pdf",
              "document_type": "회사소개서",
              "location": {
                "line": 5,
                "page": 2,
                "section": null,
                "paragraph": null,
                "table": null,
                "row": null,
                "column": null,
                "sheet": null,
                "cell": null,
                "text": "2쪽 5줄"
              }
            }
          ]
        }
      },
      {
        "card_id": "curriculum-2572f58b98",
        "collection": "커리큘럼",
        "category": "기본 필수 문서",
        "origin": "⑤ 커리큘럼",
        "label": "커리큘럼 | 최신판 | 재직자 AI 실무 과정(예시) | 개정 2025-11 | 6회차 | 18시간",
        "reasons": [
          "E36 정성 평가 근거"
        ],
        "card": {
          "card_id": "curriculum-2572f58b98",
          "sources": [
            {
              "file_id": "example-curr",
              "original_name": "03_회사자료/커리큘럼/커리큘럼(예시).xlsx",
              "document_type": "커리큘럼",
              "location": {
                "line": null,
                "page": null,
                "section": null,
                "paragraph": null,
                "table": null,
                "row": null,
                "column": null,
                "sheet": "과정",
                "cell": "A1",
                "text": "시트 과정 A1"
              }
            }
          ]
        }
      }
    ],
    "기타 정보": [
      {
        "card_id": "requirement-6d910d6161",
        "collection": "진입 요구 조건",
        "category": "기타 정보",
        "origin": "⑥ 대응 사례",
        "label": "대응 사례 | 투입 인력의 교체나 보완 → 2영업일 이내에 같은 수준의 인력으로 대체안을 제출함",
        "reasons": [
          "E34 정성 평가 근거",
          "LLM 추천: 인력 교체 대응 기준을 사업관리 항목의 인력투입 계획에 쓸 수 있습니다."
        ],
        "card": {
          "card_id": "requirement-6d910d6161",
          "sources": [
            {
              "file_id": "example-past-hwpx",
              "original_name": "02_지난제안서/지난제안서(예시).hwpx",
              "document_type": "지난 제안서",
              "location": {
                "line": null,
                "page": null,
                "section": 0,
                "paragraph": 436,
                "table": null,
                "row": null,
                "column": null,
                "sheet": null,
                "cell": null,
                "text": "구역 1 문단 437"
              }
            }
          ]
        }
      }
    ]
  },
  "feedback_all": [
    {
      "card_id": "result-81b828a806",
      "collection": "결과 피드백",
      "category": "지난 제안서 결과 피드백",
      "origin": "⑧ 결과 피드백",
      "label": "결과 피드백 | 탈락 | 2025-09-02 | 플랫폼 고도화 사업(예시) 평가 결과 | 평가 항목: 수행 실적, 기술 방안, 사업 관리",
      "reasons": [
        "E34 같은 이름의 지난 평가의견",
        "LLM 추천: 수행 실적 · 기술 방안 항목으로 탈락한 피드백이라 이번 평가 항목과 겹칩니다."
      ],
      "card": {
        "card_id": "result-81b828a806",
        "sources": [
          {
            "file_id": "example-result",
            "original_name": "04_결과자료/평가의견(예시).pdf",
            "document_type": "평가의견",
            "location": {
              "line": 3,
              "page": 1,
              "section": null,
              "paragraph": null,
              "table": null,
              "row": null,
              "column": null,
              "sheet": null,
              "cell": null,
              "text": "1쪽 3줄"
            }
          }
        ]
      }
    }
  ],
  "judgment_memo": "",
  "llm": {
    "pending": [],
    "refused": [],
    "calls": [
      "requirements 입찰공고문.pdf (1/3): 완료",
      "requirements 입찰공고문.pdf (2/3): 완료",
      "requirements 입찰공고문.pdf (3/3): 완료",
      "judgment 입찰공고문.pdf: 완료"
    ]
  },
  "problems": [
    "E28 예상 점수가 배점 밖이라 쓰지 않음",
    "E32 예상 점수가 배점 밖이라 쓰지 않음"
  ],
  "environment_built_at": "2026-12-01T08:24:07",
  "environment_notes": [],
  "timing": {
    "started_at": "2026-12-01T08:24:35",
    "finished_at": "2026-12-01T08:29:47",
    "seconds": 312,
    "stages": [
      {
        "stage": "evidence",
        "stage_name": "근거 준비",
        "started_at": "2026-12-01T08:24:35",
        "finished_at": "2026-12-01T08:24:35",
        "seconds": 0,
        "reused": true
      },
      {
        "stage": "read_files",
        "stage_name": "파일 읽기",
        "started_at": "2026-12-01T08:24:35",
        "finished_at": "2026-12-01T08:24:46",
        "seconds": 11,
        "reused": false
      },
      {
        "stage": "requirements",
        "stage_name": "요구 뽑기",
        "started_at": "2026-12-01T08:24:46",
        "finished_at": "2026-12-01T08:24:46",
        "seconds": 0,
        "reused": false
      },
      {
        "stage": "labels",
        "stage_name": "요구 분류",
        "started_at": "2026-12-01T08:24:46",
        "finished_at": "2026-12-01T08:27:42",
        "seconds": 176,
        "reused": false
      },
      {
        "stage": "code_check",
        "stage_name": "코드 판정",
        "started_at": "2026-12-01T08:27:42",
        "finished_at": "2026-12-01T08:27:42",
        "seconds": 0,
        "reused": false
      },
      {
        "stage": "llm_judgment",
        "stage_name": "LLM 판정",
        "started_at": "2026-12-01T08:27:42",
        "finished_at": "2026-12-01T08:29:47",
        "seconds": 125,
        "reused": false
      },
      {
        "stage": "verdict",
        "stage_name": "판정 규칙",
        "started_at": "2026-12-01T08:29:47",
        "finished_at": "2026-12-01T08:29:47",
        "seconds": 0,
        "reused": false
      },
      {
        "stage": "useful_info",
        "stage_name": "활용 정보",
        "started_at": "2026-12-01T08:29:47",
        "finished_at": "2026-12-01T08:29:47",
        "seconds": 0,
        "reused": false
      }
    ]
  },
  "created_at": "2026-12-01T08:29:47"
}
