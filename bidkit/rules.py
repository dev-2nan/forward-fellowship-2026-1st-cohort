"""추출 뒤, 저장 전에 적용하는 규칙: 대외비 판정, 개인정보 표시, 문서 유형 표시.

규칙의 내용(키워드, 패턴)은 config.toml에 두고, 이 파일은 그 규칙을 적용하는 방법만 담는다.
- 대외비: 파일 경로나 문서 앞부분에 키워드가 있으면 제외한다.
- 개인정보: 가리지 않고 블록마다 위치만 표시한다. 가리기(mask_personal_info)는 밖으로 나가는 지점에서 쓴다.
- 문서 유형: 파일 경로의 키워드로 정한다.
"""
from __future__ import annotations

import re
import tomllib
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from .records import Block, PersonalInfo

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[1] / "config.toml"
UNCLASSIFIED = "미분류"


# ---------------------------------------------------------------- 설정

class Settings(BaseModel):
    """설정 공통 부모. 설정 파일에 모르는 항목이 있으면 오류를 낸다(오타를 바로 알 수 있게)."""
    model_config = ConfigDict(extra="forbid")


class ConfidentialRules(Settings):
    """대외비 판정 규칙."""
    keywords: list[str]
    check_first_blocks: int


class PersonalInfoRules(Settings):
    """개인정보 표시 규칙."""
    labels: dict[str, list[str]]     # 종류 → 표의 항목 이름들
    patterns: dict[str, str]         # 종류 → 정규식


class DocumentTypeRule(Settings):
    """문서 유형 하나와 그 유형으로 볼 파일 경로 키워드."""
    name: str
    keywords: list[str]


class Rules(Settings):
    """config.toml 전체."""
    confidential: ConfidentialRules
    personal_info: PersonalInfoRules
    document_types: list[DocumentTypeRule]


def load_rules(config_path: Path = DEFAULT_CONFIG_PATH) -> Rules:
    """설정 파일을 읽어 검증된 규칙으로 돌려준다. 형식이 틀리면 오류를 낸다."""
    with open(config_path, "rb") as config_file:
        return Rules.model_validate(tomllib.load(config_file))


def compact(text: str) -> str:
    """비교용으로 띄어쓰기를 지우고 영문을 소문자로 바꾼다."""
    return "".join(text.split()).lower()


# ---------------------------------------------------------------- 대외비

def find_confidential_reason(file_name: str, blocks: list[Block], rules: Rules) -> str | None:
    """대외비면 어디서 걸렸는지(파일명 / 문서 앞부분)를 돌려주고, 아니면 None을 돌려준다.

    사유에는 문서 내용을 인용하지 않는다. 글자를 못 읽은 파일(미지원·오류)도 파일명으로는 판정한다.
    """
    keywords = [compact(keyword) for keyword in rules.confidential.keywords]
    if any(keyword in compact(file_name) for keyword in keywords):
        return "대외비 표시 있음 (파일명)"
    first_blocks = blocks[: rules.confidential.check_first_blocks]
    if any(keyword in compact(block.text) for block in first_blocks for keyword in keywords):
        return "대외비 표시 있음 (문서 앞부분)"
    return None


# ---------------------------------------------------------------- 개인정보

def mark_personal_info(blocks: list[Block], rules: Rules) -> list[Block]:
    """블록마다 개인정보 자리를 찾아 personal_info에 표시한 새 목록을 돌려준다. 글자는 바꾸지 않는다.

    두 가지 방법으로 찾는다.
    - 항목 이름: 표에서 "휴대전화", "주소" 같은 항목 이름 칸의 바로 오른쪽 칸 전체
    - 패턴: 휴대전화 번호, 이메일처럼 모양이 일정한 값 (표 안팎 모두)
    """
    kind_by_label = {
        compact(label): kind for kind, labels in rules.personal_info.labels.items() for label in labels
    }
    labeled_cells = find_labeled_cells(blocks, kind_by_label)

    marked_blocks = []
    for index, block in enumerate(blocks):
        found = []
        # 빈칸이나 "-" 같은 기호만 있는 입력란은 값이 없으므로 표시하지 않는다.
        if index in labeled_cells and any(character.isalnum() for character in block.text):
            found.append(PersonalInfo(kind=labeled_cells[index], start=0, end=len(block.text)))
        for kind, pattern in rules.personal_info.patterns.items():
            for match in re.finditer(pattern, block.text):
                found.append(PersonalInfo(kind=kind, start=match.start(), end=match.end()))
        marked_blocks.append(block.model_copy(update={"personal_info": remove_covered(found)}))
    return marked_blocks


def find_labeled_cells(blocks: list[Block], kind_by_label: dict[str, str]) -> dict[int, str]:
    """항목 이름 칸의 바로 오른쪽 칸을 찾는다. 돌려주는 값: 블록 순번 → 개인정보 종류.

    같은 표·같은 행에서 열 번호가 바로 다음인 칸을 오른쪽 칸으로 본다.
    """
    index_by_position = {
        (block.location.table, block.location.row, block.location.column): index
        for index, block in enumerate(blocks)
        if block.kind == "cell" and block.location.table is not None
    }
    labeled_cells = {}
    for (table, row, column), index in index_by_position.items():
        kind = kind_by_label.get(compact(blocks[index].text))
        right_cell = index_by_position.get((table, row, column + 1))
        if kind and right_cell is not None:
            labeled_cells[right_cell] = kind
    return labeled_cells


def remove_covered(found: list[PersonalInfo]) -> list[PersonalInfo]:
    """다른 자리에 완전히 덮이는 자리를 뺀다. (예: 셀 전체 표시 안의 전화번호 패턴)"""
    kept = []
    for info in sorted(found, key=lambda info: (info.start, -info.end)):
        if kept and kept[-1].start <= info.start and info.end <= kept[-1].end:
            continue
        kept.append(info)
    return kept


def mask_personal_info(block: Block) -> str:
    """블록 글자에서 개인정보 자리를 "[종류]"로 바꾼 글자를 돌려준다. 밖으로 내보낼 때 쓴다."""
    text = block.text
    for info in sorted(block.personal_info, key=lambda info: info.start, reverse=True):
        text = text[: info.start] + f"[{info.kind}]" + text[info.end :]
    return text


# ---------------------------------------------------------------- 문서 유형

def guess_document_type(file_name: str, rules: Rules) -> str:
    """파일 경로의 키워드로 문서 유형을 정한다. 위의 규칙부터 보고, 맞는 것이 없으면 "미분류"."""
    name = compact(file_name)
    for rule in rules.document_types:
        if any(compact(keyword) in name for keyword in rule.keywords):
            return rule.name
    return UNCLASSIFIED
