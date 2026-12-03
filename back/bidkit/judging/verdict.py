"""진입 판정: 공고 묶음 하나의 요구 카드와 환경세팅 카드로 권장 / 조건부 권장 / 비권장을 정한다.

흐름 (progress의 실행 단계 가운데 코드 판정 ~ 활용 정보):
1. 코드 판정: 요구를 자격 / 평가 / 기타로 나누고(config judgment), 코드로 비교할 수 있는 자격 요구는 바로 상태를 정한다.
   - 신용등급 조건 ↔ 필수 정보 "신용평가등급" (등급 순서는 config judgment.credit_grades)
   - 매출액·자본금 금액 조건 ↔ 필수 정보 "매출액", "자본금"
   - 인증·등록 요구 ↔ 인증·수상 카드 이름이 요구 글자에 있음 (공고 기준일에 유효한 것만)
   평가 요구는 평가 항목으로: 종류(가격 / 정량 / 정성, 위 단계 제목과 항목 글자의 키워드)와
   이을 근거 카드 묶음(config judgment.evaluation_links)을 코드가 먼저 정하고, 정성 항목에는 같은 이름의 지난 평가의견을 붙인다.
2. LLM 판정 (C, 묶음마다 새로 한 번): 코드가 못 정한 자격 요구, 평가 항목, 공고 주제, 회사 카드 요약만 보낸다
   (원문·다른 묶음·앞 단계 대화는 보내지 않음, 개인정보는 가리고 사람 이름은 빼서 카드 ID로만).
   받는 것: 요구마다 상태와 근거 카드, 평가 항목마다 종류(코드가 못 정한 것)·근거 카드·정량 예상 점수·정성 강점과 부족한 점,
   유사 실적, 활용할 카드. 없는 카드 ID는 쓰지 않고 문제로 남긴다.
3. 판정 규칙 (코드): config judgment 설명의 규칙. 충족이 증명인지 미증명인지는 근거 카드의 등급으로 코드가 정한다.
   평가 항목은 판정을 바꾸지 않는다. 종류를 못 정했거나 이을 근거 카드가 없는 평가 항목은 기타로 보낸다.
4. 활용 정보: 근거로 쓰인 카드와 LLM이 고른 카드를 6칸으로 (검증된 문서 → 비검증 문서 → 지난 제안서 → 기본 필수 문서 → 추천 인력 → 기타).
"""
from __future__ import annotations

import datetime
import functools
import re
from collections.abc import Callable
from pathlib import Path

from ..card_builder.common import (
    BID_RESULTS,
    CERTIFICATION,
    CURRICULA,
    FIGURES,
    PERFORMANCE,
    REQUIREMENTS,
    STAFF,
    card_origin,
    card_summary,
)
from ..config import Rules
from ..llm_client import (
    LLMProvider,
    LLMRequest,
    cache_key,
    content_hash,
    load_cached,
    run_requests,
)
from ..reading.block_tools import (
    STANDALONE_DATE_PATTERN,
    compact,
    has_any_word,
    mask_with_evidence,
    parse_amount,
    parse_period,
)
from ..schemas import (
    CODE,
    CODE_CHECK,
    LLM_JUDGMENT,
    USEFUL_INFO,
    VERDICT,
    CardPick,
    CardSource,
    Document,
    EvaluationItem,
    EvaluationJudgment,
    Evidence,
    Grade,
    GroupJudgment,
    JudgmentReport,
    LLMUsage,
    Period,
    ReasonItem,
    Reporter,
    RequirementCard,
    RequirementResult,
    RequirementStatus,
    State,
    TopicFit,
    TopicJudgment,
    UsefulCard,
    Verdict,
    timestamp,
)

JUDGMENT_TASK = "judgment"
JUDGMENT_VERSION = 9
QUALIFICATION = "자격"
EVALUATION = "평가"
OTHER = "기타"
PRICE, QUANTITATIVE, QUALITATIVE, NOTICE = "가격", "정량", "정성", "안내"
# 활용 정보 6개 분류 (원래 8가지 분류가 아니라 제안서를 쓸 때 어떻게 쓰는지로 나눔. 분류는 코드가, 선별은 판정 C 안에서)
# 기본 필수 문서는 회사 단위 서류(수치·커리큘럼), 추천 인력은 사람별 이력(투입 인력 후보)
BUCKETS = ["검증된 문서", "비검증 문서", "지난 제안서 결과 피드백", "기본 필수 문서", "추천 인력", "기타 정보"]
VERIFIED, UNVERIFIED, FEEDBACK, BASICS, STAFF_INFO, OTHER_INFO = BUCKETS
SIMILAR_REASON = "공고와 비슷한 실적"   # 유사 실적으로 고른 카드의 이유 (LLM이 이유를 주면 뒤에 붙음)


# ---------------------------------------------------------------- 회사 카드

class CompanyCards:
    """환경세팅 카드 묶음을 카드 ID로 찾고, 등급·칸·화면 글자를 정한다."""

    def __init__(self, cards_by_collection: dict[str, list]) -> None:
        """cards_by_collection은 card_builder.load_all_cards의 결과."""
        self.by_collection = cards_by_collection
        self.collection_of: dict[str, str] = {}
        self.by_id: dict[str, object] = {}
        for collection, cards in cards_by_collection.items():
            for card in cards:
                card_id = card.card_id
                if card_id and (collection != REQUIREMENTS or card.kind == "대응 사례"):
                    self.collection_of[card_id] = collection
                    self.by_id[card_id] = card

    @functools.cached_property
    def llm_text(self) -> str:
        """LLM에 보낼 회사 카드 요약 ("[카드 ID] 요약" 줄들, 사람 이름 빼고 개인정보 가림). 한 번만 만든다."""
        return "\n".join(f"[{card_id}] {card_summary(collection, self.by_id[card_id], for_llm=True)}"
                         for card_id, collection in self.collection_of.items())

    def bucket(self, card_id: str) -> str:
        """활용 정보 칸."""
        collection, card = self.collection_of[card_id], self.by_id[card_id]
        if collection in (PERFORMANCE, CERTIFICATION):
            return VERIFIED if card.grade is Grade.ORIGINAL else UNVERIFIED   # 원본 증빙 두 폴더(실적증명, 인증_수상)
        if collection == BID_RESULTS:
            return FEEDBACK
        if collection in (FIGURES, CURRICULA):
            return BASICS
        if collection == STAFF:
            return STAFF_INFO
        return OTHER_INFO   # 지난 제안서의 대응 사례 등

    def proven(self, card_id: str) -> bool:
        """충족·증명의 근거가 되는 카드인지 (검증된 문서, 기본 필수 문서, 추천 인력)."""
        return self.bucket(card_id) in (VERIFIED, BASICS, STAFF_INFO)

    def label(self, card_id: str) -> str:
        """보고서의 카드 제목줄: 카드 내용만 (분류·등급·출처는 category, origin, card.sources 칸에 따로 있음).
        LLM에 보내는 글자는 llm_text."""
        return card_summary(self.collection_of[card_id], self.by_id[card_id], short=True)

    def use(self, card_id: str, reason: str = "") -> UsefulCard:
        """활용 정보 카드 하나 (카드 내용 전체를 함께 담음)."""
        collection, card = self.collection_of[card_id], self.by_id[card_id]
        return UsefulCard(card_id=card_id, collection=collection, category=self.bucket(card_id),
                          origin=card_origin(collection, card), label=self.label(card_id),
                          reasons=[reason] if reason else [], card=card.model_dump(mode="json", exclude_defaults=True))

    def sources(self, card_ids: list[str]) -> list[CardSource]:
        """카드들의 출처 (같은 파일·위치는 하나만)."""
        found: dict[tuple, CardSource] = {}
        for card_id in card_ids:
            for source in getattr(self.by_id.get(card_id), "sources", []):
                found.setdefault((source.original_name, source.location.text if source.location else ""), source)
        return list(found.values())

    def figure(self, item: str):
        """필수 정보 카드 하나 (항목 이름으로). 없으면 None."""
        return next((card for card in self.by_collection.get(FIGURES, []) if card.item == item), None)


# ---------------------------------------------------------------- 1. 코드 판정

def find_notice_date(documents: list[Document], rules: Rules) -> datetime.date | None:
    """공고 기준일: 표 밖의 날짜만 있는 줄(공고문 끝의 "2026. 11. 26." 같은 공고 날짜), 없으면 공고일 말(notice_date_words)이
    든 줄의 날짜. 입찰공고문을 먼저 본다 (과업지시서·제안요청서의 날짜는 사업 기간일 수 있음).

    파일명의 연도(예: "2027년 … 공고문")는 사업 연도일 수 있어 쓰지 않는다. 못 찾으면 None (유효기간 비교를 하지 않음).
    """
    documents = sorted(documents, key=lambda document: document.file.document_type != "입찰공고문")
    for document in documents:
        for block in document.blocks:
            if block.kind == "cell":   # 표 칸의 날짜는 입찰 일정일 수 있다
                continue
            period = parse_period(block.text) if STANDALONE_DATE_PATTERN.match(block.text) else None
            if period and period.precision == "day":
                return period.start
    for document in documents:
        for block in document.blocks:
            if has_any_word(block.text, rules.judgment.notice_date_words):
                period = parse_period(block.text)
                if period and period.precision == "day":
                    return period.start
    return None


def requirement_kind(card: RequirementCard, rules: Rules) -> str:
    """자격 / 평가 / 기타 (요구 종류로)."""
    category = card.category.value or ""
    if category in rules.judgment.qualification_categories:
        return QUALIFICATION
    if category in rules.judgment.evaluation_categories:
        return EVALUATION
    return OTHER


def evaluation_type(card: RequirementCard, rules: Rules) -> str | None:
    """평가 항목 종류 (가격 / 정량 / 정성): 항목 글자를 먼저, 그다음 위 단계 제목을 가까운 것부터. 못 정하면 None."""
    for text in [card.requirement.value or ""] + list(reversed(card.path)):
        for type_name, words in rules.judgment.evaluation_types.items():
            if has_any_word(text, words):
                return type_name
    return None


def evaluation_links(text: str, type_name: str | None, rules: Rules) -> list[str]:
    """평가 항목과 이을 근거 카드 묶음 (글자의 키워드, 정성인데 없으면 기본 묶음, 가격은 없음)."""
    if type_name == PRICE:
        return []
    links = [collection for collection, words in rules.judgment.evaluation_links.items()
             if has_any_word(text, words)]
    if not links and type_name == QUALITATIVE:
        links = list(rules.judgment.qualitative_default_links)
    return links


def past_opinions(text: str, company: CompanyCards) -> list[tuple[str, str]]:
    """평가 항목과 같은 이름의 지난 평가의견 (평가 항목 이름이 항목 글자에 있으면). (결과 피드백 ID, "사업 · 항목: 의견")."""
    target = compact(text)
    found = []
    for result in company.by_collection.get(BID_RESULTS, []):
        for opinion in result.opinions:
            item = compact(opinion.item)
            if len(item) >= 2 and item in target and opinion.opinion.value:
                found.append((result.card_id,
                              f"{result.subject.value or result.project_key} · {opinion.item}: {opinion.opinion.value}"))
    return found


EVALUATION_NAME_PATTERNS = [r"▪\s*([^|]+)", r"(?:평가\s*항목|평가\s*고려\s*사항|심\s*사\s*항\s*목)\s*:\s*([^|]+)"]


def evaluation_key(text: str) -> str:
    """같은 평가 항목인지 볼 열쇠: 표 행의 평가 항목 이름(▪ 뒤, "평가항목:" 뒤), 없으면 글자 전체 (띄어쓰기 무시).

    예: "분야: 2. 과업수행능력 | 평가항목: ▪ 과업에 대한 이해도 | 배점: 10"과
    "구분: 주관적 평가 | 평가고려 사항: ▪ 과업에 대한 이해도 | 배점 탁월: 10"은 같은 항목이다.
    """
    for pattern in EVALUATION_NAME_PATTERNS:
        match = re.search(pattern, text)
        if match and compact(match.group(1)):
            return "name:" + compact(match.group(1))
    return "text:" + compact(text)


def code_evaluation(card: RequirementCard, number: str, company: CompanyCards, rules: Rules) -> EvaluationItem:
    """평가 항목의 코드 판정: 종류, 이을 근거 묶음, 지난 평가의견 (근거 카드는 LLM이 고름)."""
    text = card.requirement.value or ""
    type_name = evaluation_type(card, rules)
    links = evaluation_links(text, type_name, rules)
    opinions = past_opinions(text, company) if type_name in (QUALITATIVE, None) else []
    return EvaluationItem(
        card_id=card.card_id, number=number, text=text, type=type_name or OTHER,
        notice_sources=card.requirement.evidence,
        other_reason="" if type_name else "종류(가격 / 정량 / 정성)를 정하지 못함",
        links=links, past_opinions=[opinion for _, opinion in opinions],
        feedback_ids=list(dict.fromkeys(result_id for result_id, _ in opinions)),
    )


def link_or_other(item: EvaluationItem, company: CompanyCards, answered: bool) -> EvaluationItem:
    """정량·정성인데 이은 근거가 없으면 기타로 보낸다. LLM 답이 있으면 근거 카드로, 없으면 이을 묶음에 카드가 있는지로 본다."""
    if item.type not in (QUANTITATIVE, QUALITATIVE):
        return item
    linked = bool(item.card_ids) if answered else any(company.by_collection.get(link) for link in item.links)
    if linked:
        return item
    return item.model_copy(update={"type": OTHER, "original_type": item.type,
                                   "other_reason": "환경세팅의 근거 카드와 잇지 못함"})


def credit_rank(text: str, rules: Rules) -> int | None:
    """글자 속 신용등급의 순위 (0이 가장 높음). 설정의 등급 목록에 없으면 None."""
    upper = compact(text).upper()
    for grade in sorted(rules.judgment.credit_grades, key=len, reverse=True):
        if grade.upper() in upper:
            return rules.judgment.credit_grades.index(grade)
    return None


def code_check(
    card: RequirementCard, company: CompanyCards, rules: Rules, notice_date: datetime.date | None,
) -> tuple[RequirementStatus, list[str], str] | None:
    """코드로 정할 수 있는 요구면 (상태, 근거 카드 ID, 이유). 정하지 못하면 None (LLM에 맡김)."""
    text = card.requirement.value or ""
    # 신용등급·금액 비교는 자격 요구에만 한다 (평가 기준의 배점표에도 "CCC+ 이하" 같은 등급이 있으므로)
    conditions = card.conditions if requirement_kind(card, rules) == QUALIFICATION else []
    for condition in conditions:
        if condition.kind == "등급" and "신용" in card.subjects and condition.comparator == "이상":
            figure = company.figure("신용평가등급")
            company_rank = credit_rank(figure.value.value or "", rules) if figure else None
            required_rank = credit_rank(condition.grade, rules)
            if company_rank is None or required_rank is None:
                return None
            status = RequirementStatus.MET_PROVEN if company_rank <= required_rank else RequirementStatus.NOT_MET
            return status, [figure.card_id], f"회사 신용평가등급 {figure.value.value}, 요구 {condition.grade} {condition.comparator}"
        if condition.kind == "금액" and condition.comparator == "이상":
            item = next((name for name in ("매출액", "자본금") if name in compact(text)), None)
            figure = company.figure(item) if item else None
            amount = parse_amount(figure.value.value or "", rules) if figure else None
            if amount is None or condition.value is None:
                continue
            status = RequirementStatus.MET_PROVEN if amount.won >= condition.value else RequirementStatus.NOT_MET
            return status, [figure.card_id], f"회사 {item} {figure.value.value}, 요구 {condition.quote}"
    if "인증" in card.subjects or "기업 요건" in card.subjects:
        matched = [held for held in company.by_collection.get(CERTIFICATION, []) if certification_in_text(held, text)]
        valid = [held for held in matched if is_valid_on(held, notice_date)]
        if valid:
            proven = [held for held in valid if held.grade is Grade.ORIGINAL]
            status = RequirementStatus.MET_PROVEN if proven else RequirementStatus.MET_UNPROVEN
            return status, [held.card_id for held in (proven or valid)], "요구한 인증·등록을 보유"
        if matched:
            return RequirementStatus.NOT_MET, [held.card_id for held in matched], "보유한 인증·등록이 공고 기준일에 유효하지 않음"
    return None


def certification_in_text(card, text: str) -> bool:
    """인증·수상 카드의 제목이나 이름(4자 이상)이 요구 글자에 있는지."""
    target = compact(text)
    names = [compact(value.value) for value in (card.title, card.name) if value.value]
    return any(len(name) >= 4 and name in target for name in names)


def is_valid_on(card, notice_date: datetime.date | None) -> bool:
    """공고 기준일에 유효한지 (유효기간이 없거나 기준일을 모르면 유효로 본다)."""
    validity = card.validity.value
    return validity is None or notice_date is None or validity.end >= notice_date


# ---------------------------------------------------------------- 2. LLM 판정 (C)

MEMO_HEADING = "## 팀 판단 기준 (팀이 쓴 참고 메모. 위의 답 모양과 상태 이름은 그대로 지킨다)"
JUDGMENT_INSTRUCTION = """당신은 회사가 이 입찰 공고에 들어갈 수 있는지 판단하는 일을 돕는다. 최종 판정은 하지 않는다.
입력은 "## 공고 주제", "## 판단할 요구"("[R번호] 자격 | 요구 종류 | 요구 글자"),
"## 평가 항목"("[E번호] 종류 | 이을 근거: 카드 묶음들 | 항목 글자") 세 부분이다.
회사 카드("[카드 ID] 요약")는 이 지시문 끝의 "## 회사 카드"에 있다.
회사 카드 말고 다른 지식으로 회사를 추측하지 않는다.
- requirements: 판단할 요구마다 하나. number는 요구 번호(예: R3).
  status: 충족(회사 카드가 요구를 채움) / 미충족(회사 카드에 그 정보가 있는데 기준에 못 미침) /
  확인 필요(회사가 미리 갖춰야 할 자격·업종 등록·확인서·실적인데 회사 카드로 알 수 없음) /
  제출 준비(회사 자료로 판단할 것이 아니라 제출 때 할 일: 서약서·서식 작성, 전자입찰 등록·신원확인, 기한 안 제출) /
  해당 없음(안내, "아래 자격을 모두 갖춘 자" 같은 총괄 조항, 어떤 경우에 해당할 때만 지는 의무나 감점).
  card_ids: 근거 회사 카드 ID (충족·미충족이면 꼭 있어야 함). reason: 한두 문장.
- evaluations: 평가 항목마다 하나. number는 항목 번호(예: E2).
  type: 가격(입찰 가격 점수) / 정량(숫자 기준으로 점수가 정해짐: 실적 건수·금액, 신용등급, 인증 가점 등) /
  정성(평가위원이 판단함) / 안내(점수를 매기는 항목이 아닌 줄: 평가 절차·방식, 산식, 주석, 소계·합계, 등급 점수표의 머리).
  종류가 "미정"이면 고르고, 정해져 있어도 점수 항목이 아니면 안내로 쓴다.
  card_ids: 이 항목의 근거가 되는 회사 카드 ID ("이을 근거"의 카드 묶음에서 먼저 찾는다, 없으면 빈 목록).
  정량: max_points(배점), expected_points(근거 카드로 받을 것으로 보이는 점수, 배점 이하). 배점을 모르면 비운다.
  정성: strengths(강점), gaps(부족한 점), questions(사람이 확인할 질문), 각각 짧은 문장 목록.
  reason: 한두 문장.
- topic_fit: 공고 주제(사업명·사업 개요·과업 내용)가 지시문 끝의 "## 회사 사업 영역"에 맞는지.
  적합(공고의 중심 과업이 사업 영역에 든다) /
  일부 적합(일부 과업만 든다, 또는 중심 과업은 영역 밖이지만 회사에 그 과업과 비슷한 실적·역량이 있다.
  예: 법정의무교육 이러닝 운영인데 회사에 이러닝 운영 실적이 있음) /
  부적합(중심 과업이 사업 영역 밖이고, 그 과업과 비슷한 회사 실적도 없다. 예: 정보시스템 유지보수, 시설 공사).
  부적합이면 similar_performance는 비어 있어야 한다.
  topic_domains: 맞는 사업 영역 (목록의 글자 그대로). topic_reason: 한두 문장.
- similar_performance: 공고 주제와 비슷한 실적 카드 ID와 이유 (비슷한 것이 없으면 빈 목록).
- useful_cards: 이 공고의 제안서를 쓸 때 활용할 회사 카드 ID와 이유 (요구의 근거로 이미 쓴 카드는 빼도 된다).
  평가 기준(특히 정성)과 관련 있는 것만 고르고 개수 제한은 없다. 이 공고와 관련된 지난 결과·평가의견(결과 피드백 카드)도 고른다."""


def domain_matches(text: str, domains: list[str]) -> list[str]:
    """글자에 든 사업 영역 키워드. 영문만인 짧은 키워드(AX 등)는 단어로 떨어져 있을 때만 ("TAX" 속의 AX는 아님)."""
    found = []
    for domain in domains:
        if re.fullmatch(r"[A-Za-z0-9 ]+", domain):
            if re.search(rf"(?<![A-Za-z]){re.escape(domain.strip())}(?![A-Za-z])", text, flags=re.IGNORECASE):
                found.append(domain)
        elif has_any_word(text, [domain]):
            found.append(domain)
    return found


def decide_topic_fit(
    cards: list[RequirementCard], answer: GroupJudgment | None, rules: Rules, model: str,
    similar: list[UsefulCard] | None = None,
) -> TopicJudgment:
    """공고 주제의 사업 영역 적합성 (적합성, 맞는 영역, 이유, 정한 방법).

    LLM 답이 있으면 그것을 쓴다 (영역은 설정의 목록에 있는 것만). 없으면 주제 글자에 영역 키워드가 있으면 적합,
    없으면 확인 필요. 키워드가 맞은 것은 이유에 함께 남긴다.
    부적합이라도 유사 실적(similar, 기간까지 거른 것)이 있으면 일부 적합으로 둔다:
    중심 과업이 영역 밖이어도 회사가 해 본 일이면 바로 비권장이 아니라 조건부로 본다 (경계 공고에서 판정이 흔들리지 않게).
    """
    domains = rules.judgment.business_domains
    topic = " ".join(card.requirement.value or "" for card in cards
                     if card.kind == "요구" and card.category.value in rules.judgment.topic_categories)
    matched = domain_matches(topic, domains)
    keyword_note = f"주제 글자의 사업 영역 키워드: {', '.join(matched)}" if matched else "주제 글자에 사업 영역 키워드 없음"
    if answer is not None and answer.topic_fit:
        chosen = [domain for domain in answer.topic_domains if domain in domains]
        reason = f"{answer.topic_reason} ({keyword_note})"
        if answer.topic_fit == TopicFit.UNFIT and similar:
            labels = ", ".join(use.label for use in similar)
            return TopicJudgment(fit=TopicFit.PARTIAL, domains=chosen,
                                 reason=f"{reason}. 중심 과업은 사업 영역 밖이지만 유사 실적이 있어 일부 적합: {labels}",
                                 decided_by=f"LLM:{model}+{CODE}")
        return TopicJudgment(fit=answer.topic_fit, domains=chosen, reason=reason, decided_by=f"LLM:{model}")
    if matched:
        return TopicJudgment(fit=TopicFit.FIT, domains=matched, reason=keyword_note, decided_by=CODE)
    return TopicJudgment(fit=TopicFit.UNKNOWN, reason=keyword_note, decided_by=CODE)


def topic_text(cards: list[RequirementCard], rules: Rules) -> str:
    """공고 주제: 사업 개요·과업 내용 요구의 글자 (상한까지, 개인정보 가림)."""
    lines, total = [], 0
    for card in cards:
        if card.category.value not in rules.judgment.topic_categories or not card.requirement.value:
            continue
        line = mask_with_evidence(card.requirement.value, card.requirement.evidence)
        if total + len(line) > rules.judgment.topic_max_chars:
            break
        lines.append(f"- {line}")
        total += len(line)
    return "\n".join(lines) or "- (사업 개요·과업 내용을 찾지 못함)"


def judgment_request(
    group_name: str, open_results: list[RequirementResult], evaluations: list[EvaluationItem],
    cards: list[RequirementCard], company: CompanyCards, rules: Rules,
) -> LLMRequest:
    """C 요청 하나 (묶음마다). 판단할 요구가 없어도 평가 항목·유사 실적·활용 카드를 위해 보낸다.

    회사 카드 요약은 공고와 상관없이 같으므로 지시문 끝에 둔다 (지시문은 프롬프트 캐시에 걸리는 앞부분이다).
    공고마다 다른 것(주제, 요구, 평가 항목)만 보낼 글자에 넣는다.
    """
    by_id = {card.card_id: card for card in cards}

    def masked(card_id: str, text: str) -> str:
        """요구 글자 (개인정보 가림)."""
        return mask_with_evidence(text, by_id[card_id].requirement.evidence)

    requirement_lines = [f"[{result.number}] {result.kind} | {result.category or '-'} | {masked(result.card_id, result.text)}"
                         for result in open_results]
    evaluation_lines = [
        f"[{item.number}] {item.type if item.type != OTHER else '미정'} | 이을 근거: {', '.join(item.links) or '-'} | "
        f"{masked(item.card_id, item.text)}"
        for item in evaluations if item.type != PRICE
    ]
    text = (f"## 공고 주제\n{topic_text(cards, rules)}\n\n"
            f"## 판단할 요구\n{chr(10).join(requirement_lines) or '- (없음)'}\n\n"
            f"## 평가 항목\n{chr(10).join(evaluation_lines) or '- (없음)'}")
    domains = ", ".join(rules.judgment.business_domains)
    instruction = f"{JUDGMENT_INSTRUCTION}\n\n## 회사 사업 영역\n{domains}\n\n## 회사 카드\n{company.llm_text}"
    if rules.judgment.judgment_memo:   # 비어 있으면 붙이지 않는다 (지시문이 같아 저장된 결과를 그대로 씀)
        instruction += f"\n\n{MEMO_HEADING}\n{rules.judgment.judgment_memo}"
    model = rules.llm.models[JUDGMENT_TASK]
    key = cache_key(JUDGMENT_TASK, JUDGMENT_VERSION, model, content_hash(instruction, text))
    return LLMRequest(JUDGMENT_TASK, group_name, key, instruction, text, GroupJudgment)


def apply_llm_judgment(
    results: list[RequirementResult], answer: GroupJudgment, company: CompanyCards, model: str,
) -> tuple[list[RequirementResult], list[CardPick], list[CardPick], list[str]]:
    """LLM 답을 반영한다. 돌려주는 값: (요구 판정들, 유사 실적, 활용 카드, 문제들).

    - 없는 카드 ID는 빼고 문제로 남긴다. 충족·미충족인데 남은 근거가 없으면 확인 필요로 둔다.
    - 충족이 증명인지 미증명인지는 근거 카드의 칸으로 코드가 정한다 (LLM이 등급을 과장하지 못하게).
    - 유사 실적은 실적 카드만 받는다.
    """
    problems = []

    def known(card_ids: list[str], where: str) -> list[str]:
        """있는 카드 ID만."""
        unknown = [card_id for card_id in card_ids if card_id not in company.by_id]
        if unknown:
            problems.append(f"AI가 없는 카드를 댐 ({where}): {', '.join(unknown)}")
        return [card_id for card_id in card_ids if card_id in company.by_id]

    by_number = {answer_item.number: answer_item for answer_item in answer.requirements}
    updated = []
    for result in results:
        item = by_number.get(result.number)
        if (result.decided_by == CODE and result.status is not RequirementStatus.NEEDS_CHECK) or item is None:
            updated.append(result)
            continue
        card_ids = known(item.card_ids, result.number)
        if item.status == "충족" and card_ids:
            proven = any(company.proven(card_id) for card_id in card_ids)
            status = RequirementStatus.MET_PROVEN if proven else RequirementStatus.MET_UNPROVEN
        elif item.status == "미충족" and card_ids:
            status = RequirementStatus.NOT_MET
        elif item.status == "해당 없음":
            status = RequirementStatus.NOT_APPLICABLE
        elif item.status == "제출 준비":
            status = RequirementStatus.PREPARE
        else:
            status = RequirementStatus.NEEDS_CHECK
        updated.append(result.model_copy(update={
            "status": status, "card_ids": card_ids, "reason": item.reason, "decided_by": f"LLM:{model}",
        }))
    similar = []
    for pick in answer.similar_performance:
        if known([pick.card_id], "유사 실적") and company.collection_of[pick.card_id] == PERFORMANCE:
            similar.append(pick)
        elif pick.card_id in company.by_id:
            problems.append(f"유사 실적으로 실적 카드가 아닌 것을 댐: {company.label(pick.card_id)}")
    useful = [pick for pick in answer.useful_cards if known([pick.card_id], "활용 카드")]
    return updated, similar, useful, problems


def apply_llm_evaluations(
    items: list[EvaluationItem], answers: list[EvaluationJudgment], company: CompanyCards, model: str,
) -> tuple[list[EvaluationItem], list[str]]:
    """평가 항목에 LLM 답을 반영한다 (없는 카드는 빼고, 코드가 정한 종류는 바꾸지 않고, 예상 점수는 배점 안인 것만)."""
    by_number = {answer.number: answer for answer in answers}
    problems, updated = [], []
    for item in items:
        answer = by_number.get(item.number)
        if answer is None or item.type == PRICE:
            updated.append(item)
            continue
        unknown = [card_id for card_id in answer.card_ids if card_id not in company.by_id]
        if unknown:
            problems.append(f"AI가 없는 카드를 댐 ({item.number}): {', '.join(unknown)}")
        card_ids = [card_id for card_id in answer.card_ids if card_id in company.by_id]
        update: dict = {"card_ids": card_ids, "reason": answer.reason,
                        "links": list(dict.fromkeys(item.links + [company.collection_of[card_id] for card_id in card_ids]))}
        if answer.type == NOTICE or (item.type == OTHER and answer.type):
            # 점수 항목이 아닌 줄(안내)은 코드가 종류를 정했어도 LLM 판단을 따른다 (위 제목의 말만 보고 정성으로 본 줄 등)
            update.update({"type": answer.type, "type_decided_by": f"LLM:{model}", "other_reason": ""})
        type_name = update.get("type", item.type)
        if type_name == QUANTITATIVE:
            points_ok = (answer.max_points is not None and answer.expected_points is not None
                         and 0 <= answer.expected_points <= answer.max_points)
            if points_ok:
                update.update({"max_points": answer.max_points, "expected_points": answer.expected_points})
            elif answer.expected_points is not None:
                problems.append(f"{item.number} 예상 점수가 배점 밖이라 쓰지 않음")
        if type_name == QUALITATIVE:
            update.update({"strengths": answer.strengths, "gaps": answer.gaps, "questions": answer.questions})
        updated.append(item.model_copy(update=update))
    return updated, problems


def recent_enough(card, notice_date: datetime.date | None, rules: Rules) -> bool:
    """공고 기준일로부터 similar_performance_years 안에 끝난 실적인지 (기간이나 기준일을 모르면 넣는다)."""
    period: Period | None = card.period.value
    if period is None or notice_date is None:
        return True
    target_year = notice_date.year - rules.judgment.similar_performance_years
    try:
        limit = notice_date.replace(year=target_year)
    except ValueError:
        limit = datetime.date(target_year, 2, 28)
    return period.end >= limit


# ---------------------------------------------------------------- 3. 판정 규칙

def notice_sources(cards: list[RequirementCard], limit: int = 3) -> list[Evidence]:
    """공고 쪽 근거: 요구 카드마다 첫 원문 블록 (파일, 위치, 원문)."""
    return [card.requirement.evidence[0] for card in cards if card.requirement.evidence][:limit]


def requirement_reason(rule: str, result: RequirementResult, notice_cards: dict[str, RequirementCard],
                       company: CompanyCards) -> ReasonItem:
    """요구 하나에 대한 이유 항목 (공고 원문 위치와 회사 카드의 출처)."""
    card = notice_cards.get(result.card_id)
    return ReasonItem(rule=rule, subject=f"{result.number} {result.text[:60]}",
                      notice_sources=notice_sources([card]) if card else [],
                      company_cards=result.card_ids, company_sources=company.sources(result.card_ids),
                      explanation=result.reason, decided_by=result.decided_by)


def decide_verdict(
    results: list[RequirementResult], similar: list[UsefulCard], company: CompanyCards,
    topic_fit: TopicFit = TopicFit.FIT, topic_reason: str = "",
    notice_cards: dict[str, RequirementCard] | None = None, topic_cards: list[RequirementCard] | None = None,
    business_domains: list[str] | None = None,
) -> tuple[Verdict, list[ReasonItem], list[ReasonItem]]:
    """판정, 판정 이유, 조건부 권장일 때 할 일. 이유 항목마다 공고 쪽·회사 쪽 근거 출처를 붙인다.

    비권장: 자격 요구 미충족이 있거나, 공고 주제가 회사 사업 영역에 부적합.
    조건부 권장: 자격 요구에 미증명·확인 필요, 증명된 유사 실적 없음, 또는 사업 영역 일부 적합·확인 필요.
    권장: 그 밖 (자격 요구가 모두 충족·증명(또는 해당 없음·제출 준비)이고 증명된 유사 실적이 있음).
    """
    notice_cards = notice_cards or {}
    qualifications = [result for result in results if result.kind == QUALIFICATION]
    not_met = [result for result in qualifications if result.status is RequirementStatus.NOT_MET]
    topic = ReasonItem(rule=f"사업 영역 {topic_fit}", subject="사업 영역", notice_sources=notice_sources(topic_cards or []),
                       explanation=f"{topic_reason} (작업 폴더 설정의 사업 영역 키워드: {', '.join(business_domains or [])})")
    performance_count = len(company.by_collection.get(PERFORMANCE, []))

    if not_met or topic_fit is TopicFit.UNFIT:
        reasons = [topic] if topic_fit is TopicFit.UNFIT else []
        reasons += [requirement_reason("자격 요구 미충족", result, notice_cards, company) for result in not_met]
        return Verdict.NOT_RECOMMENDED, reasons, []

    conditions = [topic] if topic_fit in (TopicFit.PARTIAL, TopicFit.UNKNOWN) else []
    for result in qualifications:
        if result.status is RequirementStatus.MET_UNPROVEN:
            conditions.append(requirement_reason("증빙 필요 (근거가 원본 증빙이 아님)", result, notice_cards, company))
        elif result.status is RequirementStatus.NEEDS_CHECK:
            conditions.append(requirement_reason("확인 필요", result, notice_cards, company))
    proven_similar = [use for use in similar if company.proven(use.card_id)]
    if not similar:
        conditions.append(ReasonItem(rule="유사 실적 없음", subject="유사 실적", notice_sources=notice_sources(topic_cards or []),
                                     explanation=f"실적 카드 {performance_count}건 가운데 공고 주제와 비슷한 것을 찾지 못함"))
    elif not proven_similar:
        ids = [use.card_id for use in similar]
        conditions.append(ReasonItem(rule="유사 실적 증빙 필요", subject="유사 실적", company_cards=ids,
                                     company_sources=company.sources(ids),
                                     explanation="비슷한 실적이 모두 원본 증빙 없음 (엑셀·지난 제안서·기타 문서에만 있음)"))
    if conditions:
        return Verdict.CONDITIONAL, conditions, conditions

    met = [result for result in qualifications if result.status is RequirementStatus.MET_PROVEN]
    met_ids = list(dict.fromkeys(card_id for result in met for card_id in result.card_ids))
    proven_ids = [use.card_id for use in proven_similar]
    reasons = [
        ReasonItem(rule="자격 요구 모두 충족·증명", subject=f"자격 요구 {len(met)}개",
                   notice_sources=notice_sources([notice_cards[r.card_id] for r in met if r.card_id in notice_cards]),
                   company_cards=met_ids, company_sources=company.sources(met_ids),
                   explanation="나머지 자격 요구는 해당 없음이거나 제출 때 할 일"),
        ReasonItem(rule="증명된 유사 실적", subject=f"유사 실적 {len(proven_ids)}건", company_cards=proven_ids,
                   company_sources=company.sources(proven_ids), explanation="원본 증빙이 있는 비슷한 실적"),
        topic,
    ]
    return Verdict.RECOMMENDED, reasons, []


# ---------------------------------------------------------------- 4. 활용 정보

def useful_info(
    results: list[RequirementResult], similar: list[UsefulCard], picks: list[CardPick], company: CompanyCards,
    evaluations: list[EvaluationItem] | None = None,
) -> dict[str, list[UsefulCard]]:
    """활용 정보 6개 분류 (판정과 상관없이). 이 공고에 이어진 카드만 고른다: 자격 요구·평가 항목의 근거, 같은 이름의
    지난 평가의견, 유사 실적, LLM이 고른 카드(이유와 함께). 분류는 코드가 카드 묶음·등급으로 정한다 (분류 안은 처음 쓰인 순서)."""
    uses: dict[str, UsefulCard] = {}

    def add(card_id: str, reason: str) -> None:
        """카드 하나를 이유와 함께 더한다."""
        if card_id in uses:
            if reason not in uses[card_id].reasons:
                uses[card_id].reasons.append(reason)
        else:
            uses[card_id] = company.use(card_id, reason)

    for result in results:
        for card_id in result.card_ids:
            if result.status in (RequirementStatus.MET_PROVEN, RequirementStatus.MET_UNPROVEN):
                add(card_id, f"{result.number} 근거")
    for item in evaluations or []:
        for card_id in item.card_ids:
            add(card_id, f"{item.number} {item.type if item.type != OTHER else item.original_type} 평가 근거")
        for result_id in item.feedback_ids:
            if result_id in company.by_id:
                add(result_id, f"{item.number} 같은 이름의 지난 평가의견")
    for use in similar:
        why = next((reason for reason in use.reasons if reason != SIMILAR_REASON), "")
        add(use.card_id, f"{SIMILAR_REASON}: {why}" if why else SIMILAR_REASON)
    for pick in picks:
        add(pick.card_id, f"AI 추천: {pick.reason}" if pick.reason else "AI 추천")
    return {bucket: [use for use in uses.values() if use.category == bucket] for bucket in BUCKETS}


# ---------------------------------------------------------------- 묶음 하나 판정 (코드 판정 ~ 활용 정보)

def judge_group(
    group_id: str, group_name: str, cards: list[RequirementCard], notice_date: datetime.date | None,
    company: CompanyCards, rules: Rules, llm_store_dir: Path | str,
    provider_for: Callable[[str], LLMProvider] | None, report: Reporter, environment_built_at: str = "",
    refresh: bool = False, usage: list[str] | None = None,
) -> JudgmentReport:
    """공고 묶음 하나를 판정한다 (요구 카드는 요구 종류까지 붙은 것).

    refresh면 저장된 C 결과를 무시하고 다시 부른다. usage에는 LLM을 어떻게 썼는지 덧붙인다.
    """
    requirement_cards = [card for card in cards if card.kind == "요구"]
    results, open_results, evaluations = [], [], []
    first_by_key: dict[str, int] = {}
    for card in requirement_cards:
        kind = requirement_kind(card, rules)
        if kind == EVALUATION:
            key = evaluation_key(card.requirement.value or "")
            if key in first_by_key:   # 같은 평가 항목이 공고의 다른 곳에 또 나옴: 하나로 두고 나온 곳만 적는다
                first = first_by_key[key]
                evaluations[first] = evaluations[first].model_copy(update={
                    "repeated_in": evaluations[first].repeated_in + [card.requirement.value or ""]})
                continue
            first_by_key[key] = len(evaluations)
            evaluations.append(code_evaluation(card, f"E{len(evaluations) + 1}", company, rules))
            continue
        result = RequirementResult(card_id=card.card_id, number=f"R{len(results) + 1}", kind=kind,
                                   category=card.category.value or "", text=card.requirement.value or "",
                                   notice_sources=card.requirement.evidence, status=RequirementStatus.NOT_APPLICABLE)
        if kind == QUALIFICATION:
            checked = code_check(card, company, rules, notice_date)
            if checked:
                status, card_ids, reason = checked
                result = result.model_copy(update={"status": status, "card_ids": card_ids, "reason": reason})
            else:
                result = result.model_copy(update={"status": RequirementStatus.NEEDS_CHECK, "reason": "AI 판정 전"})
                open_results.append(result)
        results.append(result)
    qualifications = sum(result.kind == QUALIFICATION for result in results)
    typed = sum(item.type != OTHER for item in evaluations)
    report.done(CODE_CHECK, f"자격 요구 {qualifications}개 가운데 코드가 {qualifications - len(open_results)}개 정함, "
                            f"평가 항목 {len(evaluations)}개 가운데 종류를 {typed}개 정함")

    request = judgment_request(group_name, open_results, evaluations, cards, company, rules)
    _, judgment_refused = run_requests(llm_store_dir, [request], provider_for, report, LLM_JUDGMENT, refresh=refresh, usage=usage)
    answer = load_cached(llm_store_dir, request.key, GroupJudgment)
    problems, llm_pending, picks, similar_picks = [], [], [], []
    model = rules.llm.models[JUDGMENT_TASK]
    if answer is None:
        llm_pending.append(f"AI 판정: {group_name}")
        report.done(LLM_JUDGMENT, "AI 판정 없이 진행 (코드가 못 정한 요구는 확인 필요)", State.WAITING)
    else:
        results, similar_picks, picks, problems = apply_llm_judgment(results, answer, company, model)
        evaluations, evaluation_problems = apply_llm_evaluations(evaluations, answer.evaluations, company, model)
        problems += evaluation_problems
        report.done(LLM_JUDGMENT, f"AI가 요구 {len(answer.requirements)}개, 평가 항목 {len(answer.evaluations)}개 판단, "
                                  f"유사 실적 {len(similar_picks)}건")
    evaluations = [link_or_other(item, company, answer is not None) for item in evaluations]
    similar = []
    for pick in similar_picks:
        if recent_enough(company.by_id[pick.card_id], notice_date, rules):
            similar.append(company.use(pick.card_id, pick.reason or SIMILAR_REASON))
        else:
            problems.append(f"유사 실적에서 뺌 (최근 {rules.judgment.similar_performance_years}년 밖): {company.label(pick.card_id)}")

    topic = decide_topic_fit(cards, answer, rules, model, similar)
    notice_cards = {card.card_id: card for card in requirement_cards}
    topic_cards = [card for card in requirement_cards if card.category.value in rules.judgment.topic_categories]
    verdict, reasons, conditions = decide_verdict(results, similar, company, topic.fit, topic.reason, notice_cards,
                                                  topic_cards, rules.judgment.business_domains)
    report.done(VERDICT, f"판정: {verdict} (사업 영역 {topic.fit})")

    useful = useful_info(results, similar, picks, company, evaluations)
    report.done(USEFUL_INFO, ", ".join(f"{bucket} {len(uses)}" for bucket, uses in useful.items()))
    scored = [item for item in evaluations if item.type == QUANTITATIVE and item.expected_points is not None]
    return JudgmentReport(
        group_id=group_id, group_name=group_name, notice_date=notice_date.isoformat() if notice_date else None,
        verdict=verdict, verdict_reasons=reasons, conditions=conditions,
        topic=topic,
        requirements=results,
        evaluations=evaluations,
        quantitative_expected=sum(item.expected_points for item in scored) if scored else None,
        quantitative_max=sum(item.max_points for item in scored) if scored else None,
        similar_performance=similar, useful=useful, llm=LLMUsage(pending=llm_pending, refused=judgment_refused), problems=problems,
        feedback_all=[company.use(result.card_id) for result in company.by_collection.get(BID_RESULTS, [])],
        environment_built_at=environment_built_at,
        judgment_memo=rules.judgment.judgment_memo if answer is not None else "",   # C를 그 메모로 판단했을 때만
        created_at=timestamp(),
    )
