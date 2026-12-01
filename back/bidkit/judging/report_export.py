"""보고서 줄과 내보내기: 기록 하나를 결재·공유용 문서로 (PDF와 HWP(hwpx)는 같은 내용).

- report_document: 기록을 줄 목록으로 만든다. 명령줄 보고서(run report)와 두 내보내기가 모두 이 줄 목록을 쓴다.
- PDF: reportlab, 한글 글꼴은 config export.font_paths에서 처음 있는 것.
- HWP: hwpx(문서 XML을 zip으로 묶은 형식)를 직접 만든다. 글꼴 하나, 글자 모양 셋(본문, 제목, 소제목), 문단 모양 둘.
"""
from __future__ import annotations

import zipfile
from pathlib import Path
from typing import NamedTuple
from xml.sax.saxutils import escape

from ..card_builder import load_all_cards
from ..config import Rules
from ..schemas import (
    CardSource,
    Evidence,
    ReasonItem,
    Timing,
)
from .records import (
    EXPORT_DIR,
    latest_review,
    load_record,
    load_report,
    record_dir,
    safe_name,
)
from .verdict import (
    BUCKETS,
    NOTICE,
    OTHER,
    PRICE,
    QUALITATIVE,
    QUANTITATIVE,
    CompanyCards,
)

TITLE, HEADING, TEXT, ITEM = "제목", "소제목", "글", "항목"


class ReportDocument(NamedTuple):
    """내보낼 문서: (종류, 글자) 줄들. 종류는 제목 / 소제목 / 글 / 항목."""
    title: str
    lines: list[tuple[str, str]]


def report_document(workspace_dir: Path | str, record_id: str) -> ReportDocument:
    """기록 하나의 보고서 줄들. 자동 판정이 아직 없으면 ValueError."""
    record = load_record(workspace_dir, record_id)
    report = load_report(workspace_dir, record_id)
    if report is None:
        raise ValueError(f"자동 판정이 아직 없음: {record_id} (run start로 분석)")
    review = latest_review(workspace_dir, record_id)
    company = CompanyCards(load_all_cards(workspace_dir))

    def label(card_id: str) -> str:
        """카드 한 줄 (환경세팅을 다시 해서 없어진 카드는 ID만)."""
        return f"{company.label(card_id)} [{card_id}]" if card_id in company.by_id else f"[{card_id}] (지금 환경세팅에 없음)"

    title = f"{record.name} 진입 판단 보고서"
    lines: list[tuple[str, str]] = [(TITLE, title)]
    lines += [(TEXT, f"기록 {record.record_id} · 넣은 사람 {record.added_by or '-'} · 분석 {report.created_at}"),
              (TEXT, f"공고 기준일 {report.notice_date or '-'} · 환경세팅 {report.environment_built_at or '-'}")]
    lines += [(TEXT, note) for note in report.environment_notes]
    if report.timing:
        lines.append((TEXT, f"걸린 시간: {timing_text(report.timing)}"))

    lines.append((HEADING, "판정"))
    lines.append((TEXT, f"자동 판정: {report.verdict}"))
    domains = f" ({', '.join(report.topic.domains)})" if report.topic.domains else ""
    lines.append((TEXT, f"사업 영역: {report.topic.fit}{domains} — {report.topic.reason}"))
    if report.judgment_memo:
        lines.append((TEXT, f"LLM 판정에 붙인 팀 판단 기준 메모: {report.judgment_memo}"))
    lines.append((TEXT, "판정 이유"))
    lines += reason_lines(report.verdict_reasons)
    if review:
        lines.append((TEXT, f"최종 판정: {review.final_verdict} ({review.reviewer}, {review.saved_at})"))
        if review.reason:
            lines.append((ITEM, f"자동 판정과 다른 이유: {review.reason}"))
    else:
        lines.append((TEXT, "최종 판정: 사람 판단 대기"))
    if report.conditions and report.conditions != report.verdict_reasons:
        lines.append((TEXT, "조건부 권장의 할 일"))
        lines += reason_lines(report.conditions)

    lines.append((HEADING, "자격 요구"))
    for result in report.requirements:
        if result.kind == OTHER or result.status == "제출 준비":
            continue
        lines.append((ITEM, f"{result.number} [{result.status}] {result.text}"))
        if result.reason:
            lines.append((TEXT, f"    이유: {result.reason} ({result.decided_by})"))
        lines += [(TEXT, f"    근거: {label(card_id)}") for card_id in result.card_ids]

    ratings = review.ratings if review else {}
    preparations = [result for result in report.requirements if result.status == "제출 준비"]
    if preparations:
        lines.append((HEADING, f"제출 때 할 일 ({len(preparations)}개)"))
        lines += [(ITEM, f"{result.number} {result.text[:100]}") for result in preparations]

    for type_name in (PRICE, QUANTITATIVE, QUALITATIVE, OTHER):
        items = [item for item in report.evaluations if item.type == type_name]
        heading = f"평가 항목 — {type_name} ({len(items)}개)"
        if type_name == QUANTITATIVE and report.quantitative_expected is not None:
            heading += f" · 예상 {report.quantitative_expected:g} / {report.quantitative_max:g}점 (LLM 추정)"
        lines.append((HEADING, heading))
        for item in items:
            points = ""
            if item.expected_points is not None:
                points = f" · 예상 {item.expected_points:g} / {item.max_points:g}점"
            lines.append((ITEM, f"{item.number} {item.text}{points}"))
            if type_name == OTHER:
                original = f" (원래 종류: {item.original_type})" if item.original_type else ""
                lines.append((TEXT, f"    기타로 둔 이유: {item.other_reason}{original}"))
            if item.links:
                lines.append((TEXT, f"    이을 근거 묶음: {', '.join(item.links)}"))
            lines += [(TEXT, f"    근거: {label(card_id)}") for card_id in item.card_ids]
            lines += [(TEXT, f"    강점: {text}") for text in item.strengths]
            lines += [(TEXT, f"    부족한 점: {text}") for text in item.gaps]
            lines += [(TEXT, f"    확인할 질문: {text}") for text in item.questions]
            lines += [(TEXT, f"    지난 평가의견: {text}") for text in item.past_opinions]
            if item.repeated_in:
                lines.append((TEXT, f"    공고의 다른 곳에도 나옴: {len(item.repeated_in)}곳 (같은 항목이라 하나로 봄)"))
            if item.number in ratings:
                rating = ratings[item.number]
                lines.append((TEXT, f"    사람 판단: {rating.rating or '-'} {rating.memo}".rstrip()))

    notices = [item for item in report.evaluations if item.type == NOTICE]
    if notices:
        lines.append((HEADING, f"평가 안내 (점수 항목 아님, {len(notices)}개)"))
        lines += [(ITEM, f"{item.number} {item.text[:100]}") for item in notices]

    lines.append((HEADING, f"유사 실적 ({len(report.similar_performance)}건)"))
    lines += [(ITEM, f"{use.origin} | {use.label} [{use.card_id}] — {', '.join(use.reasons)}")
              for use in report.similar_performance]

    for bucket in BUCKETS:
        uses = report.useful.get(bucket, [])
        lines.append((HEADING, f"활용 정보 — {bucket} ({len(uses)}개)"))
        lines += [(ITEM, f"{use.origin} | {use.label} [{use.card_id}] — {', '.join(use.reasons)}") for use in uses]
    lines.append((HEADING, f"결과 피드백 전체 (참고, {len(report.feedback_all)}건)"))
    lines += [(ITEM, use.label) for use in report.feedback_all]

    if review and review.memo:
        lines.append((HEADING, "메모"))
        lines.append((TEXT, review.memo))
    notes = ([f"LLM 미실행: {item}" for item in report.llm.pending] + report.problems
             + [f"LLM 사용: {item}" for item in report.llm.calls])
    if notes:
        lines.append((HEADING, "확인할 것"))
        lines += [(ITEM, note) for note in notes]
    return ReportDocument(title, lines)


def duration_text(seconds: int) -> str:
    """걸린 시간 글자. 예: "5분 17초", "6초"."""
    minutes, rest = divmod(seconds, 60)
    return f"{minutes}분 {rest}초" if minutes else f"{rest}초"


def timing_text(timing: Timing) -> str:
    """전체와 단계별 걸린 시간. 저장된 결과를 쓴 단계는 표시한다."""
    stages = " · ".join(f"{stage.stage_name} {duration_text(stage.seconds)}{'[저장된 결과]' if stage.reused else ''}"
                        for stage in timing.stages)
    return f"{duration_text(timing.seconds)} ({stages})" if stages else duration_text(timing.seconds)


def source_text(source: Evidence | CardSource) -> str:
    """출처 한 줄. 예: "[실적증명서] 03_회사자료/실적증명/A.pdf 1쪽 3줄 \"용역명: …\""."""
    kind = f"[{source.document_type}] " if source.document_type else ""
    quote = getattr(source, "quote", "")
    quote = f' "{quote[:80]}"' if quote else ""
    return f"{kind}{source.original_name} {source.location.text if source.location else ''}".rstrip() + quote


def reason_lines(items: list[ReasonItem]) -> list[tuple[str, str]]:
    """판정 이유 항목마다: 규칙·대상·설명, 공고 쪽 출처, 회사 쪽 출처."""
    lines = []
    for item in items:
        decided = f" ({item.decided_by})" if item.decided_by else ""
        lines.append((ITEM, f"[{item.rule}] {item.subject}: {item.explanation}{decided}".rstrip(": ")))
        lines += [(TEXT, f"    공고 근거: {source_text(source)}") for source in item.notice_sources]
        lines += [(TEXT, f"    회사 근거: {source_text(source)}") for source in item.company_sources]
    return lines


def export_record(workspace_dir: Path | str, record_id: str, formats: set[str], rules: Rules) -> list[Path]:
    """기록 하나를 내보낸다 (formats: pdf, hwpx). 만든 파일들."""
    document = report_document(workspace_dir, record_id)
    folder = record_dir(workspace_dir, record_id) / EXPORT_DIR
    folder.mkdir(parents=True, exist_ok=True)
    stem = safe_name(document.title)
    paths = []
    if "pdf" in formats:
        paths.append(write_pdf(document, folder / f"{stem}.pdf", rules))
    if "hwpx" in formats:
        paths.append(write_hwpx(document, folder / f"{stem}.hwpx", rules))
    return paths


# ---------------------------------------------------------------- PDF

def first_existing(paths: list[str]) -> str | None:
    """있는 첫 파일."""
    return next((path for path in paths if Path(path).exists()), None)


def write_pdf(document: ReportDocument, path: Path, rules: Rules) -> Path:
    """PDF로 쓴다. 한글 글꼴이 없으면 ValueError."""
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    font_path = first_existing(rules.export.font_paths)
    if font_path is None:
        raise ValueError(f"PDF 한글 글꼴이 없음 (config export.font_paths): {', '.join(rules.export.font_paths)}")
    pdfmetrics.registerFont(TTFont("BidkitBody", font_path))
    bold_path = first_existing(rules.export.bold_font_paths) or font_path
    pdfmetrics.registerFont(TTFont("BidkitBold", bold_path))
    styles = {
        TITLE: ParagraphStyle("title", fontName="BidkitBold", fontSize=16, leading=22, spaceAfter=6),
        HEADING: ParagraphStyle("heading", fontName="BidkitBold", fontSize=12, leading=17, spaceBefore=8, spaceAfter=3),
        TEXT: ParagraphStyle("text", fontName="BidkitBody", fontSize=9.5, leading=14),
        ITEM: ParagraphStyle("item", fontName="BidkitBody", fontSize=9.5, leading=14, leftIndent=10, bulletIndent=0),
    }
    story = []
    for kind, text in document.lines:
        body = escape(text).replace("    ", "&nbsp;&nbsp;&nbsp;&nbsp;")
        story.append(Paragraph(body, styles[kind], bulletText="•" if kind == ITEM else None))
        if kind == TITLE:
            story.append(Spacer(1, 4 * mm))
    SimpleDocTemplate(str(path), title=document.title, leftMargin=18 * mm, rightMargin=18 * mm,
                      topMargin=16 * mm, bottomMargin=16 * mm).build(story)
    return path


# ---------------------------------------------------------------- HWP (hwpx)

NAMESPACES = (
    'xmlns:ha="http://www.hancom.co.kr/hwpml/2011/app" xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph" '
    'xmlns:hs="http://www.hancom.co.kr/hwpml/2011/section" xmlns:hc="http://www.hancom.co.kr/hwpml/2011/core" '
    'xmlns:hh="http://www.hancom.co.kr/hwpml/2011/head" xmlns:hpf="http://www.hancom.co.kr/schema/2011/hpf" '
    'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:opf="http://www.idpf.org/2007/opf/" '
    'xmlns:config="urn:oasis:names:tc:opendocument:xmlns:config:1.0"'
)
XML_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>'
LANGUAGES = ["HANGUL", "LATIN", "HANJA", "JAPANESE", "OTHER", "SYMBOL", "USER"]
CHAR_BY_KIND = {TEXT: 0, ITEM: 0, TITLE: 1, HEADING: 2}       # 글자 모양 번호
PARA_BY_KIND = {TEXT: 0, TITLE: 0, HEADING: 0, ITEM: 1}       # 문단 모양 번호 (항목은 들여쓰기)


def char_property(number: int, height: int, bold: bool) -> str:
    """글자 모양 하나."""
    every = " ".join(f'{language.lower()}="{{value}}"' for language in LANGUAGES)
    return (f'<hh:charPr id="{number}" height="{height}" textColor="#000000" shadeColor="none" useFontSpace="0" '
            f'useKerning="0" symMark="NONE" borderFillIDRef="1">'
            f'<hh:fontRef {every.format(value=0)}/><hh:ratio {every.format(value=100)}/>'
            f'<hh:spacing {every.format(value=0)}/><hh:relSz {every.format(value=100)}/>'
            f'<hh:offset {every.format(value=0)}/>{"<hh:bold/>" if bold else ""}'
            f'<hh:underline type="NONE" shape="SOLID" color="#000000"/><hh:strikeout shape="NONE" color="#000000"/>'
            f'<hh:outline type="NONE"/><hh:shadow type="NONE" color="#B2B2B2" offsetX="10" offsetY="10"/></hh:charPr>')


def para_property(number: int, left: int) -> str:
    """문단 모양 하나 (왼쪽 정렬, 줄 간격 160%, left는 왼쪽 여백 HWPUNIT)."""
    margin = (f'<hh:margin><hc:intent value="0" unit="HWPUNIT"/><hc:left value="{left}" unit="HWPUNIT"/>'
              f'<hc:right value="0" unit="HWPUNIT"/><hc:prev value="0" unit="HWPUNIT"/><hc:next value="0" unit="HWPUNIT"/>'
              f'</hh:margin><hh:lineSpacing type="PERCENT" value="160" unit="HWPUNIT"/>')
    return (f'<hh:paraPr id="{number}" tabPrIDRef="0" condense="0" fontLineHeight="0" snapToGrid="1" '
            f'suppressLineNumbers="0" checked="0"><hh:align horizontal="LEFT" vertical="BASELINE"/>'
            f'<hh:heading type="NONE" idRef="0" level="0"/><hh:breakSetting breakLatinWord="KEEP_WORD" '
            f'breakNonLatinWord="KEEP_WORD" widowOrphan="0" keepWithNext="0" keepLines="0" pageBreakBefore="0" '
            f'lineWrap="BREAK"/><hh:autoSpacing eAsianEng="0" eAsianNum="0"/>'
            f'<hp:switch><hp:case hp:required-namespace="http://www.hancom.co.kr/hwpml/2016/HwpUnitChar">{margin}</hp:case>'
            f'<hp:default>{margin}</hp:default></hp:switch>'
            f'<hh:border borderFillIDRef="1" offsetLeft="0" offsetRight="0" offsetTop="0" offsetBottom="0" '
            f'connect="0" ignoreMargin="0"/></hh:paraPr>')


def header_xml(font: str) -> str:
    """Contents/header.xml: 글꼴, 테두리, 글자·문단 모양, 바탕글 스타일."""
    fontfaces = "".join(
        f'<hh:fontface lang="{language}" fontCnt="1"><hh:font id="0" face="{escape(font)}" type="TTF" isEmbedded="0">'
        f'<hh:typeInfo familyType="FCAT_GOTHIC" weight="6" proportion="0" contrast="0" strokeVariation="1" '
        f'armStyle="1" letterform="1" midline="1" xHeight="1"/></hh:font></hh:fontface>'
        for language in LANGUAGES)
    border = ('<hh:borderFill id="1" threeD="0" shadow="0" centerLine="NONE" breakCellSeparateLine="0">'
              '<hh:slash type="NONE" Crooked="0" isCounter="0"/><hh:backSlash type="NONE" Crooked="0" isCounter="0"/>'
              + "".join(f'<hh:{side} type="NONE" width="0.1 mm" color="#000000"/>'
                        for side in ("leftBorder", "rightBorder", "topBorder", "bottomBorder"))
              + '<hh:diagonal type="SOLID" width="0.1 mm" color="#000000"/></hh:borderFill>')
    return (f'{XML_HEAD}<hh:head {NAMESPACES} version="1.5" secCnt="1">'
            '<hh:beginNum page="1" footnote="1" endnote="1" pic="1" tbl="1" equation="1"/><hh:refList>'
            f'<hh:fontfaces itemCnt="{len(LANGUAGES)}">{fontfaces}</hh:fontfaces>'
            f'<hh:borderFills itemCnt="1">{border}</hh:borderFills>'
            f'<hh:charProperties itemCnt="3">{char_property(0, 1000, False)}{char_property(1, 1600, True)}'
            f'{char_property(2, 1200, True)}</hh:charProperties>'
            '<hh:tabProperties itemCnt="1"><hh:tabPr id="0" autoTabLeft="0" autoTabRight="0"/></hh:tabProperties>'
            '<hh:numberings itemCnt="0"/>'
            f'<hh:paraProperties itemCnt="2">{para_property(0, 0)}{para_property(1, 2000)}</hh:paraProperties>'
            '<hh:styles itemCnt="1"><hh:style id="0" type="PARA" name="바탕글" engName="Normal" paraPrIDRef="0" '
            'charPrIDRef="0" nextStyleIDRef="0" langID="1042" lockForm="0"/></hh:styles>'
            '</hh:refList><hh:compatibleDocument targetProgram="HWP201X"><hh:layoutCompatibility/>'
            '</hh:compatibleDocument><hh:docOption><hh:linkinfo path="" pageInherit="0" footnoteInherit="0"/>'
            '</hh:docOption></hh:head>')


SECTION_PROPERTY = (
    '<hp:secPr id="" textDirection="HORIZONTAL" spaceColumns="1134" tabStop="8000" tabStopVal="4000" '
    'tabStopUnit="HWPUNIT" outlineShapeIDRef="0" memoShapeIDRef="0" textVerticalWidthHead="0" masterPageCnt="0">'
    '<hp:grid lineGrid="0" charGrid="0" wonggojiFormat="0"/>'
    '<hp:startNum pageStartsOn="BOTH" page="0" pic="0" tbl="0" equation="0"/>'
    '<hp:visibility hideFirstHeader="0" hideFirstFooter="0" hideFirstMasterPage="0" border="SHOW_ALL" '
    'fill="SHOW_ALL" hideFirstPageNum="0" hideFirstEmptyLine="0" showLineNumber="0"/>'
    '<hp:lineNumberShape restartType="0" countBy="0" distance="0" startNumber="0"/>'
    '<hp:pagePr landscape="WIDELY" width="59528" height="84188" gutterType="LEFT_ONLY">'
    '<hp:margin header="4252" footer="4252" gutter="0" left="5669" right="5669" top="4252" bottom="4252"/></hp:pagePr>'
    '<hp:footNotePr><hp:autoNumFormat type="DIGIT" userChar="" prefixChar="" suffixChar=")" supscript="0"/>'
    '<hp:noteLine length="-1" type="SOLID" width="0.12 mm" color="#000000"/>'
    '<hp:noteSpacing betweenNotes="283" belowLine="567" aboveLine="850"/><hp:numbering type="CONTINUOUS" newNum="1"/>'
    '<hp:placement place="EACH_COLUMN" beneathText="0"/></hp:footNotePr>'
    '<hp:endNotePr><hp:autoNumFormat type="DIGIT" userChar="" prefixChar="" suffixChar=")" supscript="0"/>'
    '<hp:noteLine length="14692344" type="SOLID" width="0.12 mm" color="#000000"/>'
    '<hp:noteSpacing betweenNotes="0" belowLine="567" aboveLine="850"/><hp:numbering type="CONTINUOUS" newNum="1"/>'
    '<hp:placement place="END_OF_DOCUMENT" beneathText="0"/></hp:endNotePr>'
    + "".join(f'<hp:pageBorderFill type="{side}" borderFillIDRef="1" textBorder="PAPER" headerInside="0" '
              f'footerInside="0" fillArea="PAPER"><hp:offset left="1417" right="1417" top="1417" bottom="1417"/>'
              f'</hp:pageBorderFill>' for side in ("BOTH", "EVEN", "ODD"))
    + '</hp:secPr>'
)


def paragraph_xml(number: int, kind: str, text: str, first: bool = False) -> str:
    """문단 하나 (첫 문단에는 구역 정의를 넣는다)."""
    section = (f'<hp:run charPrIDRef="0">{SECTION_PROPERTY}<hp:ctrl><hp:colPr id="" type="NEWSPAPER" layout="LEFT" '
               f'colCount="1" sameSz="1" sameGap="0"/></hp:ctrl></hp:run>') if first else ""
    body = ("• " if kind == ITEM else "") + text
    return (f'<hp:p id="{number}" paraPrIDRef="{PARA_BY_KIND[kind]}" styleIDRef="0" pageBreak="0" columnBreak="0" '
            f'merged="0">{section}<hp:run charPrIDRef="{CHAR_BY_KIND[kind]}"><hp:t>{escape(body)}</hp:t></hp:run></hp:p>')


def write_hwpx(document: ReportDocument, path: Path, rules: Rules) -> Path:
    """hwpx로 쓴다 (mimetype은 압축하지 않고 맨 앞에)."""
    paragraphs = "".join(paragraph_xml(number, kind, text, first=number == 0)
                         for number, (kind, text) in enumerate(document.lines))
    section = f'{XML_HEAD}<hs:sec {NAMESPACES}>{paragraphs}</hs:sec>'
    content = (f'{XML_HEAD}<opf:package {NAMESPACES} version="" unique-identifier="" id="">'
               f'<opf:metadata><opf:title>{escape(document.title)}</opf:title><opf:language>ko</opf:language></opf:metadata>'
               '<opf:manifest><opf:item id="header" href="Contents/header.xml" media-type="application/xml"/>'
               '<opf:item id="section0" href="Contents/section0.xml" media-type="application/xml"/>'
               '<opf:item id="settings" href="settings.xml" media-type="application/xml"/></opf:manifest>'
               '<opf:spine><opf:itemref idref="header" linear="yes"/><opf:itemref idref="section0" linear="yes"/>'
               '</opf:spine></opf:package>')
    files = {
        "version.xml": (f'{XML_HEAD}<hv:HCFVersion xmlns:hv="http://www.hancom.co.kr/hwpml/2011/version" '
                        'tagetApplication="WORDPROCESSOR" major="5" minor="1" micro="1" buildNumber="0" os="1" '
                        'xmlVersion="1.5" application="Hancom Office Hangul" appVersion="13, 0, 0, 0"/>'),
        "META-INF/container.xml": (f'{XML_HEAD}<ocf:container xmlns:ocf="urn:oasis:names:tc:opendocument:xmlns:container" '
                                   'xmlns:hpf="http://www.hancom.co.kr/schema/2011/hpf"><ocf:rootfiles>'
                                   '<ocf:rootfile full-path="Contents/content.hpf" '
                                   'media-type="application/hwpml-package+xml"/></ocf:rootfiles></ocf:container>'),
        "META-INF/manifest.xml": f'{XML_HEAD}<odf:manifest xmlns:odf="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0"/>',
        "Contents/content.hpf": content,
        "Contents/header.xml": header_xml(rules.export.hwpx_font),
        "Contents/section0.xml": section,
        "settings.xml": (f'{XML_HEAD}<ha:HWPApplicationSetting xmlns:ha="http://www.hancom.co.kr/hwpml/2011/app" '
                         'xmlns:config="urn:oasis:names:tc:opendocument:xmlns:config:1.0">'
                         '<ha:CaretPosition listIDRef="0" paraIDRef="0" pos="0"/></ha:HWPApplicationSetting>'),
    }
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(zipfile.ZipInfo("mimetype"), "application/hwp+zip", compress_type=zipfile.ZIP_STORED)
        for name, text in files.items():
            archive.writestr(name, text.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
    return path
