"""나라장터 API 응답을 그대로 보여주는 점검용 스크립트.

    python check_api.py 교육

설정 화면에서 저장한 API 키로 최근 7일(6일 전~오늘) 용역 공고를 1건 가져와 모든 필드를 출력합니다.
첨부파일 필드(ntceSpecDocUrl1 등)가 실제로 오는지 확인할 때 씁니다.
"""
import json
import sys
from datetime import datetime, timedelta

import storage
from sources.g2b import BASE_URL, OPERATIONS, G2BSource, SourceError


def main():
    keyword = sys.argv[1] if len(sys.argv) > 1 else "교육"
    key = storage.load_config()["api_keys"].get("g2b", "")
    if not key:
        print("저장된 API 키가 없습니다. 먼저 python app.py 로 화면을 열어 키를 입력하세요.")
        return
    src = G2BSource(api_key=key)
    now = datetime.now()
    try:
        items, total = src._call(OPERATIONS["용역"], {
            "inqryDiv": "1", "pageNo": "1", "numOfRows": "1", "bidNtceNm": keyword,
            "inqryBgnDt": (now - timedelta(days=6)).strftime("%Y%m%d%H%M"),
            "inqryEndDt": now.strftime("%Y%m%d%H%M"),
        })
    except SourceError as e:
        print("오류:", e)
        return
    print(f"주소: {BASE_URL}/{OPERATIONS['용역']}")
    print(f"'{keyword}' 최근 7일(6일 전~오늘) 용역 공고 총 {total}건. 첫 번째 공고의 전체 필드:\n")
    if items:
        print(json.dumps(items[0], ensure_ascii=False, indent=2))
        # 공고 화면 '제안요청정보'(e발주) 첨부: 제안요청서가 여기에만 있는 공고가 있다.
        from sources.g2b import to_notice
        try:
            extra = src.extra_attachments(to_notice(items[0], "용역"))
        except SourceError as e:
            print("\n제안요청정보(e발주) 첨부 조회 오류:", e)
        else:
            print(f"\n제안요청정보(e발주) 첨부 {len(extra)}개:")
            for a in extra:
                print(f"- [{a.doc}] {a.name or '(이름 없음)'}: {a.url}")


if __name__ == "__main__":
    main()
