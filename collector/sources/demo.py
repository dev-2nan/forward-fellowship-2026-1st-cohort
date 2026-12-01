"""API 키 없이 화면과 다운로드 흐름을 시연하는 데모 출처 (가상 공고 데이터).

공고 목록은 demo_data.py 에 있다. 실제 나라장터처럼 키워드(공고명 부분일치), 업무구분,
조회 기간, 진행중(마감 전) 조건으로 걸러서 돌려준다.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import List

from .base import Attachment, Notice, Source
from .match import is_excluded, matched_keywords
from .demo_data import NOTICES


def demo_items(now: datetime | None = None) -> list[dict]:
    now = (now or datetime.now()).replace(minute=0, second=0, microsecond=0)
    items = []
    for i, (title, org, kind, posted_ago, close_in, price, files) in enumerate(NOTICES):
        no = f"R26BK{1000 + i:08d}"
        close = (now + timedelta(days=close_in)).replace(hour=10)
        items.append({
            "no": no, "title": title, "org": org, "kind": kind, "price": price, "files": files,
            "eorder": _eorder_files(title, files),
            "posted": (now - timedelta(days=posted_ago)).replace(hour=9),
            "close": close,
        })
    return items


def _eorder_files(title: str, files: list) -> list:
    """실제 나라장터처럼 일부 공고는 제안요청서가 공고 첨부가 아니라 '제안요청정보'(e발주)에만 있다."""
    if any("제안요청" in f or "과업" in f for f in files) or not ("용역" in title or "운영" in title):
        return []
    return [f"제안요청서({title[:30]}).hwp"]


def find_item(no: str) -> dict | None:
    return next((it for it in demo_items() if it["no"] == no), None)


class DemoSource(Source):
    id = "demo"
    name = "데모(가상 공고)"
    options = ["kinds"]

    def extra_attachments(self, notice: Notice) -> List[Attachment]:
        it = find_item(notice.notice_id.split("-")[0])
        if not it:
            return []
        base = notice.url.split("/demo-notice/")[0]
        return [Attachment(f, f"{base}/demo-files/{it['no']}/{f}", origin="e발주", doc="제안요청서")
                for f in it["eorder"]]

    def search(self, keywords: List[str], max_count: int, options: dict) -> List[Notice]:
        base = options.get("demo_base", "http://127.0.0.1:8766")
        kinds = options.get("kinds") or ["용역"]
        now = datetime.now()
        oldest = now - timedelta(days=int(options.get("lookback_days", 60)))
        kws = [k for k in keywords if k.strip()]
        exclude = options.get("exclude") or []

        out: List[Notice] = []
        self.last_excluded = 0
        self.last_warnings = []
        for it in demo_items(now):
            if it["kind"] not in kinds or it["close"] <= now or it["posted"] < oldest:
                continue
            hit = matched_keywords(it["title"], kws)
            if kws and not hit:
                continue
            if is_excluded(it["title"], exclude):   # 제외 키워드가 들어간 공고는 뺀다
                self.last_excluded += 1
                continue
            out.append(Notice(
                source=self.id,
                notice_id=f"{it['no']}-000",
                title=it["title"],
                org=it["org"],
                posted_at=it["posted"].isoformat(),
                close_at=it["close"].isoformat(),
                url=f"{base}/demo-notice/{it['no']}",
                kind=it["kind"],
                attachments=[Attachment(f, f"{base}/demo-files/{it['no']}/{f}") for f in it["files"]],
                matched=hit,
            ))
        out.sort(key=lambda n: n.posted_at, reverse=True)
        out = out[:max_count]
        out.sort(key=lambda n: n.close_at)  # 마감 임박순
        return out
