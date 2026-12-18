"""같은 관찰에 적용되는 지침을 변경 동작으로 묶는다. 출처 수는 투표로 쓰지 않는다."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Direction:
    name: str
    sources: tuple
    conflict: bool


# 단위가 다른 값도 섞어 쓰지 않는다. 플랫폼·디자인 시스템이 특정되지 않은 경우다.
MEASURE = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)\s*(px|dp|pt|rem|sp|mm|%|:\s*1)(?![a-z])", re.I)
NEGATIVE = re.compile(
    r"하지\s*(?:않|말|마)|하지는 않|해서는\s*안|되어서는\s*안|할 수 없|금지|"
    r"생략한다|제거한다|숨긴다|제공하지|사용하지|표시하지|사용할 수 없"
)
PLATFORMS = re.compile(r"(?<![a-z])(ios|android|안드로이드|macos|windows)(?![a-z])", re.I)


def platforms(text):
    return {x.lower().replace("안드로이드", "android") for x in PLATFORMS.findall(text)}


def in_scope(doc, context):
    scopes = platforms(doc.title + " " + doc.excerpt)
    return not scopes or scopes.issubset(platforms(context))


def measurements(text):
    return {(float(n), unit.lower().replace(" ", "")) for n, unit in MEASURE.findall(text)}


def direction(name, docs):
    """조건이 다른 수치나 상반된 지시가 섞인 묶음은 원문 인용을 보류한다."""
    sources = tuple({(d.id, d.excerpt): d for d in docs}.values())
    sizes = {frozenset(m) for d in sources if (m := measurements(d.excerpt))}
    signs = set()
    for d in sources:
        text = d.excerpt
        # 보존과 자동 삭제 금지는 같은 요구다.
        if name == "입력 보존":
            text = re.sub(r"삭제하지 않는다", "유지한다", text)
        signs.add(bool(NEGATIVE.search(text)))
    return Direction(name, sources, len(sizes) > 1 or len(signs) > 1)


def plan(docs, rules, explicit_topic):
    """한 지침을 뒷받침하는 여러 원문과, 다른 동작을 권하는 원문을 구별한다."""
    groups = {}
    for doc in docs:
        name = next((r.name for r in rules if re.search(r.passage, doc.excerpt, re.I)), None)
        # 명시적 조작·속성 검색으로 찾은 문장은 해당 속성 단위로 묶는다.
        if not name:
            name = explicit_topic(doc)
        groups.setdefault(name, []).append(doc)
    return [direction(name, rows) for name, rows in groups.items()]


def supported_terms(doc, steps):
    """다른 플랫폼 또는 인용 문장에 없는 크기·대비 수치를 출처에 돌리지 않는다."""
    if not steps:
        return True
    text = " ".join(steps)
    return measurements(text) <= measurements(doc.excerpt) and platforms(text) <= platforms(
        doc.title + " " + doc.excerpt
    )


def contradicts(name, steps):
    """한 단계에서 찬성하고 다른 단계에서 금지해도 출처를 되살리지 않는다."""
    remove_label = (
        r"(?:라벨|레이블|항목명|필드명|제목).{0,14}(?:없애|삭제|생략|숨기|제거|대체|대신|빼)"
        r"(?!하지 않|하지 말|지 않|지 말)"
    )
    forbid = {
        "선택 항목 이름": remove_label,
        "선택 후 이름 유지": remove_label,
        "입력 이름": remove_label,
        "입력 이름 유지": remove_label,
        "오류 위치": r"(?:초점|포커스).{0,18}(?:이동하지|옮기지|유지하|이동을 막)",
        "오류 설명": r"(?:오류|알림|경고).{0,14}(?:상단에만|숨기|생략|표시하지)",
        "입력 보존": r"(?:입력|작성|기입|선택).{0,24}(?:초기화|삭제|지워|비워)(?!하지|하지는)",
        "선택 즉시 제출 방지": r"(?:고르|선택|변경).{0,16}(?:즉시|자동으로|바로) (?:제출|전송)",
        "쉬운 용어": r"전문 용어를 (?:추가|사용|유지)",
    }
    return name in forbid and any(re.search(forbid[name], s) for s in steps)
