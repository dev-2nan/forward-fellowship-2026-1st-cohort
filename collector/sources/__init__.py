"""공고 출처(플랫폼)별 검색 모듈.

새 플랫폼을 붙이려면 base.Source 를 상속한 클래스를 만들고 아래 SOURCES 에 등록하면 된다.
"""
from .g2b import G2BSource
from .demo import DemoSource

SOURCES = {
    G2BSource.id: G2BSource,
    DemoSource.id: DemoSource,
}
