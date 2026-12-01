"""공고명과 포함·제외 키워드를 맞춰 보는 규칙 (모든 플랫폼 공통).

- 띄어쓰기와 대소문자는 무시한다. ("AI교육" = "AI 교육")
- 영문·숫자로만 된 키워드(AI, AX 등)는 앞뒤가 영문자가 아닐 때만 맞는다.
  그래서 AX 로 TAX·FAX·MAX·WAX 가 걸리지 않고, AI 로 AIDS·MAIL 이 걸리지 않는다.
  ("생성형AI", "AI완전자율", "AI·디지털" 처럼 한글·기호와 붙은 경우는 맞는다.)
- 한글이 들어간 키워드는 공고명에 들어 있는지만 본다.
- 띄어쓰기가 있는 키워드("AI 교육")는 단어로 나눠, 모든 단어가 공고명에 들어 있으면 맞는다.
  그래서 "AI교육", "AI 역량 교육", "교육용 AI" 모두 잡힌다.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from typing import Dict, Iterable, List

_ASCII_KEYWORD = re.compile(r"[A-Za-z0-9 ]+")


def split_keywords(value) -> List[str]:
    """'AI, AX，인공지능' 또는 리스트를 키워드 리스트로 (빈 값·중복 제거, 순서 유지)."""
    items = value if isinstance(value, (list, tuple)) else re.split(r"[,，\n]", str(value or ""))
    out: List[str] = []
    for item in items:
        k = re.sub(r"\s+", " ", str(item or "")).strip()
        if k and k.lower() not in {o.lower() for o in out}:
            out.append(k)
    return out


def _norm(text: str) -> str:
    return re.sub(r"\s+", "", text or "").lower()


def _word_matches(title: str, keyword: str) -> bool:
    if _ASCII_KEYWORD.fullmatch(keyword):
        letters = [re.escape(c) for c in keyword.replace(" ", "")]
        pattern = r"(?<![A-Za-z])" + r"\s*".join(letters) + r"(?![A-Za-z])"
        return re.search(pattern, title or "", re.IGNORECASE) is not None
    return _norm(keyword) in _norm(title)


def _nfkc(text: str) -> str:
    """전각 영문·숫자(ＡＩ, １２３)와 전각 공백을 보통 글자로 바꾼다."""
    return unicodedata.normalize("NFKC", text or "")


def matches(title: str, keyword: str) -> bool:
    words = _nfkc(keyword).split()
    title = _nfkc(title)
    return bool(words) and all(_word_matches(title, w) for w in words)


def query_plan(keywords: Iterable[str]) -> Dict[str, List[str]]:
    """API(글자 그대로 검색)에 보낼 검색어 -> 그 검색어로 찾을 포함 키워드들.
    띄어쓰기 있는 키워드는 단어 하나만 보내고 나머지 단어는 받은 뒤 거른다.
    여러 키워드에 겹치는 단어를 고르면 같은 검색어를 한 번만 조회해서 호출이 준다.
    (예: "AI 교육", "AI 컨설팅" → 둘 다 "AI" 한 번으로)"""
    keywords = [k for k in keywords if k.strip()]
    freq = Counter(w.lower() for k in keywords for w in set(k.split()))
    plan: Dict[str, List[str]] = {}
    for k in keywords:
        words = k.split()
        # 여러 키워드에 겹치는 단어 > 영문 약어(한글 일반어보다 결과가 적은 편) > 긴 단어
        term = max(words, key=lambda w: (freq[w.lower()], bool(_ASCII_KEYWORD.fullmatch(w)), len(w)))
        plan.setdefault(term, []).append(k)
    return plan


def matched_keywords(title: str, keywords: Iterable[str]) -> List[str]:
    return [k for k in keywords if matches(title, k)]


def is_excluded(title: str, exclude: Iterable[str]) -> bool:
    return any(matches(title, k) for k in exclude)
