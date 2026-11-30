"""나라장터(조달청) 입찰공고 검색.

공공데이터포털 '조달청_나라장터 입찰공고정보서비스' (데이터 ID 15129394) 를 쓴다.
https://www.data.go.kr/data/15129394/openapi.do
"""
from __future__ import annotations

import re
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from urllib.parse import unquote

import requests

from .base import Attachment, Notice, Source, SourceError, count_api_call
from .match import is_excluded, matches, query_plan

# 2026-11 기준 주소. 예전 /ad/BidPublicInfoService 는 새로 발급한 키를 받지 않는다(등록되지 않은 서비스키).
BASE_URL = "https://apis.data.go.kr/1230000/ad/BidPublicInfoService02"

# 업무구분별 '나라장터 검색조건' 오퍼레이션
OPERATIONS = {
    "용역": "getBidPblancListInfoServcPPSSrch02",
    "물품": "getBidPblancListInfoThngPPSSrch02",
    "공사": "getBidPblancListInfoCnstwkPPSSrch02",
    "외자": "getBidPblancListInfoFrgcptPPSSrch02",
    # 나라장터 화면의 '기타': 대학 산학협력단·병원·재단 등 국가계약법 밖 기관의 공고 (교육 위탁용역도 많다)
    "기타": "getBidPblancListInfoEtcPPSSrch02",
}
# 공고 화면의 '제안요청정보'(e발주) 첨부파일. 제안요청서가 여기에만 있는 공고가 많다(교육·AI 용역 약 13%).
EORDER_OPERATION = "getBidPblancListInfoEorderAtchFileInfo02"

ROWS_PER_PAGE = 100
MAX_PAGES_PER_WINDOW = 10

ERROR_MESSAGES = {
    "03": None,  # 데이터 없음: 오류 아님
    "20": "이 API 키는 '입찰공고정보서비스' 활용신청이 안 되어 있습니다. 공공데이터포털에서 활용신청을 해주세요.",
    "22": "오늘 쓸 수 있는 API 호출 횟수를 다 썼습니다. 내일 다시 시도하거나 공공데이터포털에서 트래픽 증가를 신청하세요.",
    "30": "등록되지 않은 API 키입니다. 키를 다시 확인해주세요. 막 신청했다면 반영까지 1~2시간 걸릴 수 있습니다.",
    "31": "기간이 만료된 API 키입니다. 공공데이터포털에서 연장 신청을 해주세요.",
    "07": "조회 기간이 너무 깁니다. 나라장터 API는 한 번에 7일까지만 조회할 수 있습니다.",
}


def _clean_key(key: str) -> str:
    key = (key or "").strip()
    # 공공데이터포털은 Encoding/Decoding 두 가지 키를 주는데 둘 다 받을 수 있게 한다.
    return unquote(key) if "%" in key else key


def parse_dt(value) -> Optional[datetime]:
    """'2026-12-10 10:00:00', '202612101000', '2026/12/10 10:00' 등 숫자만 뽑아 해석."""
    if not value:
        return None
    digits = re.sub(r"\D", "", str(value))
    for fmt, n in (("%Y%m%d%H%M%S", 14), ("%Y%m%d%H%M", 12), ("%Y%m%d", 8)):
        if len(digits) >= n:
            try:
                return datetime.strptime(digits[:n], fmt)
            except ValueError:
                continue
    return None


def _items_from(payload: dict) -> tuple[list, int]:
    # 정상 응답은 {"response": {...}}, 오류는 {"nkoneps.com.response.ResponseError": {...}} 처럼 온다.
    resp = payload.get("response")
    if resp is None:
        resp = next((v for v in payload.values() if isinstance(v, dict) and "header" in v), payload)
    header = resp.get("header", {}) or {}
    code = str(header.get("resultCode", "00"))
    if code not in ("00", "0", "03"):
        msg = ERROR_MESSAGES.get(code) or f"나라장터 API 오류 ({code}): {header.get('resultMsg', '')}"
        raise SourceError(msg)
    body = resp.get("body", {}) or {}
    items = body.get("items") or []
    if isinstance(items, dict):
        items = items.get("item", items)
    if isinstance(items, dict):
        items = [items]
    total = int(body.get("totalCount") or 0)
    return list(items), total


def extract_attachments(item: dict) -> List[Attachment]:
    files: List[Attachment] = []
    seen = set()

    def add(name, url):
        url = (url or "").strip()
        if not url or url in seen:
            return
        seen.add(url)
        files.append(Attachment(name=(name or "").strip() or f"첨부파일{len(files) + 1}", url=url))

    # 공고 규격서(첨부파일) 1~10
    for i in range(1, 11):
        add(item.get(f"ntceSpecFileNm{i}"), item.get(f"ntceSpecDocUrl{i}"))
    # 표준공고서
    add("표준공고서", item.get("stdNtceDocUrl"))
    # 그 밖에 이름에 Doc/File/Atch 가 들어간 URL 필드 (필드명이 바뀌어도 놓치지 않게)
    for k, v in item.items():
        if isinstance(v, str) and v.startswith("http") and re.search(r"(Doc|File|Atch|Spec)", k) \
                and not k.endswith("DtlUrl"):
            add(None, v)
    return files


def to_notice(item: dict, kind: str) -> Notice:
    no = str(item.get("bidNtceNo", "")).strip()
    ord_ = str(item.get("bidNtceOrd", "")).strip()
    close = parse_dt(item.get("bidClseDt")) or parse_dt(item.get("opengDt"))
    posted = parse_dt(item.get("bidNtceDt"))
    return Notice(
        source=G2BSource.id,
        notice_id=f"{no}-{ord_}" if ord_ else no,
        title=str(item.get("bidNtceNm", "")).strip(),
        org=str(item.get("ntceInsttNm") or item.get("dminsttNm") or "").strip(),
        posted_at=posted.isoformat() if posted else None,
        close_at=close.isoformat() if close else None,
        url=str(item.get("bidNtceDtlUrl") or item.get("bidNtceUrl") or "").strip(),
        kind=kind,
        attachments=extract_attachments(item),
        notice_kind=str(item.get("ntceKindNm") or "").strip(),
    )


class G2BSource(Source):
    id = "g2b"
    name = "나라장터"
    options = ["kinds"]

    def __init__(self, api_key: str = "", session: Optional[requests.Session] = None):
        super().__init__(api_key)
        self.session = session or requests.Session()

    # --- API 호출 ---------------------------------------------------------
    def _call(self, operation: str, params: dict) -> tuple[list, int]:
        if not self.api_key:
            raise SourceError("나라장터 API 키가 없습니다. 설정에서 먼저 입력해주세요.")
        query = {"serviceKey": _clean_key(self.api_key), "type": "json", **params}
        # 일시적인 연결 끊김·서버 오류(5xx) 하나로 검색 전체가 실패하지 않게 한 번 더 시도한다.
        for attempt in (1, 2):
            try:
                r = self.session.get(f"{BASE_URL}/{operation}", params=query, timeout=30)
            except requests.RequestException as e:
                if attempt == 1:
                    time.sleep(1.5)
                    continue
                # 오류 문구에 API 키가 든 주소가 섞이지 않게 종류만 알려준다.
                raise SourceError(f"나라장터 API에 연결하지 못했습니다({type(e).__name__}). "
                                  "인터넷 연결을 확인해주세요.") from e
            count_api_call(self)   # 응답을 받은 호출은 (오류 응답이어도) 포털 한도에 들어가므로 센다
            if r.status_code >= 500 and attempt == 1:
                time.sleep(1.5)
                continue
            break
        if r.status_code in (401, 403):
            raise SourceError("API 키가 거부되었습니다(인증 오류). 키를 다시 확인해주세요. "
                              "막 신청한 키라면 반영까지 1~2시간 걸릴 수 있습니다.")
        if r.status_code != 200:
            raise SourceError(f"나라장터 API 응답 오류 (HTTP {r.status_code})")
        try:
            payload = r.json()
        except ValueError:
            # 키 오류는 JSON 이 아니라 XML 로 오는 경우가 있다.
            m = re.search(r"<returnReasonCode>(\d+)</returnReasonCode>", r.text) or \
                re.search(r"<resultCode>(\d+)</resultCode>", r.text)
            code = m.group(1) if m else ""
            raise SourceError(ERROR_MESSAGES.get(code) or f"나라장터 API가 알 수 없는 응답을 보냈습니다: {r.text[:200]}")
        return _items_from(payload)

    def extra_attachments(self, notice: Notice) -> List[Attachment]:
        """e발주(제안요청정보) 첨부파일. 공고 첨부에 없는 제안요청서·과업지시서 등이 여기 있다."""
        no, _, ord_ = notice.notice_id.partition("-")
        items, _total = self._call(EORDER_OPERATION, {
            "inqryDiv": "2", "bidNtceNo": no, "pageNo": "1", "numOfRows": "100",
        })
        out: List[Attachment] = []
        for it in items:
            if ord_ and str(it.get("bidNtceOrd") or ord_) != ord_:
                continue   # 다른 차수(정정 전 공고)의 파일
            url = str(it.get("eorderAtchFileUrl") or "").strip()
            if url:
                # 파일명이 비어 오는 경우가 있다. 그때는 받을 때 서버가 알려주는 이름을 쓴다.
                out.append(Attachment(name=str(it.get("eorderAtchFileNm") or "").strip(), url=url,
                                      origin="e발주", doc=str(it.get("eorderDocDivNm") or "").strip()))
        return out

    def check_key(self) -> None:
        now = datetime.now()
        self._call(OPERATIONS["용역"], {
            "inqryDiv": "1", "pageNo": "1", "numOfRows": "1",
            "inqryBgnDt": (now - timedelta(days=1)).strftime("%Y%m%d%H%M"),
            "inqryEndDt": now.strftime("%Y%m%d%H%M"),
        })

    # --- 검색 -------------------------------------------------------------
    def search(self, keywords: List[str], max_count: int, options: dict) -> List[Notice]:
        kinds = [k for k in options.get("kinds", ["용역"]) if k in OPERATIONS] or ["용역"]
        lookback_days = int(options.get("lookback_days", 60))
        # API 는 조회 기간을 날짜 기준 7일(시작일·종료일 포함)까지만 허용하므로 6일씩 나눠 조회한다.
        window_days = int(options.get("window_days", 6))
        now = datetime.now()
        oldest = now - timedelta(days=lookback_days)

        found: Dict[str, Notice] = {}   # 공고번호 -> 가장 최신 차수
        canceled: Dict[str, str] = {}   # 공고번호 -> 취소공고 차수 (그 차수까지의 공고는 취소된 것)
        excluded: set = set()           # 제외 키워드로 뺀 공고번호 (검색 공고 수에 세지 않는다)
        exclude = options.get("exclude") or []
        end = now
        # 최근 공고부터 window_days 단위로 거슬러 올라가며 검색한다.
        plan = query_plan(keywords)     # API 검색어 -> 그 검색어로 찾는 포함 키워드들
        alive = lambda: [n for no, n in found.items() if not self._is_canceled(n, canceled)]  # noqa: E731
        failures: List[str] = []        # 실패한 조회 (일부만 실패하면 나머지 결과는 보여준다)
        ok_calls = 0
        while end > oldest and len(alive()) < max_count:
            begin = max(end - timedelta(days=window_days), oldest)
            for kind in kinds:
                for term, kws in plan.items():
                    try:
                        self._search_window(OPERATIONS[kind], kind, term, kws, begin, end, now, found, exclude,
                                            excluded, canceled)
                        ok_calls += 1
                    except SourceError as e:
                        # 키 오류·한도 초과처럼 계속해도 소용없는 오류는 바로 알린다
                        if ok_calls == 0 or any(w in str(e) for w in ("API 키", "호출 횟수", "등록되지 않은", "만료")):
                            raise
                        failures.append(f"{kind}·'{term}' {begin:%m/%d}~{end:%m/%d}: {e}")
            end = begin
        self.last_excluded = len(excluded)
        self.last_warnings = ([f"일부 조회가 실패해서 결과가 빠졌을 수 있어요({len(failures)}건). 잠시 뒤 다시 검색해 보세요. "
                               f"예: {failures[0]}"] if failures else [])

        notices = sorted(alive(), key=lambda n: n.posted_at or "", reverse=True)[:max_count]
        notices.sort(key=lambda n: n.close_at or "9999")  # 마감 임박순으로 보여준다
        return notices

    @staticmethod
    def _is_canceled(n: Notice, canceled: Dict[str, str]) -> bool:
        no, _, ord_ = n.notice_id.partition("-")
        return no in canceled and ord_ <= canceled[no]

    def _search_window(self, operation, kind, term, keywords, begin, end, now, found, exclude=(), excluded=None,
                       canceled=None):
        page = 1
        while page <= MAX_PAGES_PER_WINDOW:
            params = {
                "inqryDiv": "1",
                "inqryBgnDt": begin.strftime("%Y%m%d%H%M"),
                "inqryEndDt": end.strftime("%Y%m%d%H%M"),
                "pageNo": str(page),
                "numOfRows": str(ROWS_PER_PAGE),
            }
            if term:
                params["bidNtceNm"] = term
            items, total = self._call(operation, params)
            for item in items:
                n = to_notice(item, kind)
                if "취소" in n.notice_kind:   # 취소공고: 이 공고번호의 이전 차수까지 모두 취소된 것으로 본다
                    if canceled is not None:
                        no, _, ord_ = n.notice_id.partition("-")
                        canceled[no] = max(canceled.get(no, ""), ord_)
                    continue
                # API 는 검색어 글자 그대로만 찾으므로 포함 키워드 규칙으로 다시 거른다
                # (띄어쓰기 있는 키워드는 모든 단어 포함, AX 가 TAX 에 걸리지 않게).
                hit = [k for k in keywords if matches(n.title, k)]
                if keywords and not hit:
                    continue
                close = parse_dt(n.close_at)
                if not close or close <= now:      # 진행중 공고만
                    continue
                no = n.notice_id.split("-")[0]
                if is_excluded(n.title, exclude):  # 제외 키워드가 들어간 공고는 뺀다
                    if excluded is not None:
                        excluded.add(no)
                    continue
                prev = found.get(no)
                n.matched = hit
                if prev is not None:
                    n.matched = prev.matched + [k for k in n.matched if k not in prev.matched]
                if prev is None or n.notice_id > prev.notice_id:  # 정정공고는 최신 차수만
                    found[no] = n
                else:
                    prev.matched = n.matched
            if page * ROWS_PER_PAGE >= total or not items:
                break
            page += 1
