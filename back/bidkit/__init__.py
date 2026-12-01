"""bidkit: 공고 진입 판단 백엔드.

폴더는 프로그램 흐름 순서다: reading/(1. 파일 읽기) → card_builder/(2. 회사 정보 카드) → judging/(3. 공고 판정과 결과).
흐름의 순서는 workflows.py, 입구는 __main__.py(명령줄)와 api.py(화면용 서버), 공용은 config·schemas·llm_client.
"""
