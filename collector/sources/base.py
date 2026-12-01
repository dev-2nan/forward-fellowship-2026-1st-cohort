"""모든 공고 출처가 따르는 공통 형식."""
from __future__ import annotations

from dataclasses import dataclass, field, fields, asdict
from typing import List, Optional


class SourceError(Exception):
    """사용자에게 그대로 보여줄 수 있는 오류 메시지."""


@dataclass
class Attachment:
    name: str
    url: str
    origin: str = ""         # 어디서 온 첨부인지 (예: "e발주" = 공고 화면의 '제안요청정보')
    doc: str = ""            # 문서 구분 (예: 제안요청서). 파일명을 모를 때 이름으로 쓴다.


@dataclass
class Notice:
    source: str              # 출처 id (예: "g2b")
    notice_id: str           # 출처 안에서 공고를 구분하는 값 (예: 공고번호-차수)
    title: str               # 공고명
    org: str                 # 공고기관
    posted_at: Optional[str]  # 공고일시 ISO 문자열
    close_at: Optional[str]   # 마감일시 ISO 문자열
    url: str                 # 공고 원문(상세) 페이지 주소
    kind: str = ""           # 업무구분 (용역/물품 등)
    attachments: List[Attachment] = field(default_factory=list)
    matched: List[str] = field(default_factory=list)   # 이 공고를 찾게 한 포함 키워드
    notice_kind: str = ""    # 공고종류 (등록공고/변경공고/재공고 등)

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "Notice":
        # 화면에서 붙인 값(_order, downloaded 등)은 무시하고 정의된 필드만 쓴다.
        names = {f.name for f in fields(Notice)}
        att_names = {f.name for f in fields(Attachment)}
        d = {k: v for k, v in dict(d).items() if k in names}
        d["attachments"] = [Attachment(**{k: v for k, v in a.items() if k in att_names})
                            for a in d.get("attachments", [])]
        return Notice(**d)


# 공공데이터포털 API 를 실제로 한 번 부를 때마다 불리는 함수 (app.py 가 호출 수 기록용으로 연결한다)
api_call_hook = None


def count_api_call(source: "Source") -> None:
    source.api_calls += 1
    if api_call_hook:
        try:
            api_call_hook()
        except Exception:  # noqa: BLE001 - 기록 실패가 검색을 막지 않게
            pass


class Source:
    id = "base"
    api_calls = 0        # 이 객체로 부른 API 횟수 (검색 한 번, 다운로드 한 번 단위로 보여줄 때 쓴다)
    name = "기본"
    last_excluded = 0    # 마지막 검색에서 제외 키워드로 뺀 공고 수
    last_warnings: list = []   # 마지막 검색에서 일부 조회가 실패했을 때 사용자에게 보여줄 경고
    options: list = []   # 이 플랫폼이 쓰는 검색 옵션 (예: "kinds" = 업무구분)

    def __init__(self, api_key: str = ""):
        self.api_key = api_key

    def search(self, keywords: List[str], max_count: int, options: dict) -> List[Notice]:
        """진행중 공고만 최대 max_count 개 돌려준다.
        options["exclude"] 의 키워드가 공고명에 있으면 빼고(개수에 세지 않음), 뺀 수는 last_excluded 에 둔다."""
        raise NotImplementedError

    def extra_attachments(self, notice: "Notice") -> List[Attachment]:
        """다운로드할 때 추가로 받을 첨부파일 (검색 결과에 없는 것). 기본은 없음."""
        return []

    def check_key(self) -> None:
        """API 키가 쓸 수 있는지 확인. 문제가 있으면 SourceError."""
        return None
