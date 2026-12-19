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


FOCUS = re.compile(r"초점|포커스")
FOCUS_DESTINATION = re.compile(
    r"(?:누락(?:된)?|빠진|비어\s*있(?:는)?|빈|채우지 않은|유효하지 않은|잘못(?:된| 입력한)|"
    r"오류(?:가)?(?: 발생한| 있는| 난|가 난)?|에러(?:가 난)?)\s*"
    r"(?:첫(?: 번째)?\s*)?(?:필수\s*)?(?:입력\s*)?(?:항목|칸|필드|요소|란|위치|지점|컨트롤)"
    r"(?:으로|로|에)(?!서|서부터)"
)
FOCUS_MOVE = re.compile(r"이동|옮겨|옮기|두어|둔다|보내|맞춰|맞추|가도록|돌려|지정")
OTHER_DESTINATION = re.compile(
    r"(?:버튼|상단|하단|배너|제목|메뉴|알림창|팝업|링크)(?:으로|로|에)(?!서)"
)


def error_focus_matches(steps):
    """오류 필드로 이동하는 동작만 인정한다. 단순 스크롤과 다른 목적지는 제외한다."""
    found = False
    for step in steps:
        for clause in re.split(r"[.!?;\n]", step):
            # “알림만 띄우지 말고 빠진 칸으로 초점을 옮겨”에서 금지한 것은 알림이다.
            if "말고" in clause and not FOCUS.search(clause.partition("말고")[0]):
                clause = clause.partition("말고")[2]
            if not FOCUS.search(clause) or not FOCUS_MOVE.search(clause):
                continue
            if re.search(r"이동하지|옮기지|두지 않|보내지|이동을 막|대신|말고", clause):
                return False
            if OTHER_DESTINATION.search(clause) or not FOCUS_DESTINATION.search(clause):
                return False
            found = True
    return found


def ambiguous_requirement(steps):
    """같은 라벨에 상반된 두 문안을 남겨 둔 경우만 보류한다."""
    return any(
        re.search(r"라벨|레이블|항목명|표기|문구", step)
        and re.search(
            r"필수[)）’'”]*\s*(?:또는|혹은|아니면)\s*[^.]{0,24}선택|"
            r"선택 사항[)）’'”]*\s*(?:또는|혹은)\s*[^.]{0,24}필수",
            step,
        )
        and not re.search(r"여부|각각|일 때|인 경우|에 따라 구분", step)
        for step in steps
    )


def contradicts(name, steps):
    """한 단계에서 찬성하고 다른 단계에서 금지해도 출처를 되살리지 않는다."""
    remove_label = (
        r"(?:라벨|레이블|항목명|필드명|제목).{0,14}(?:없애|삭제|생략|숨기|제거|대체|대신|빼)"
        r"(?!하지 않|하지 말|지 않|지 말)"
    )
    if name in {"필수 구분", "필수 표시"} and ambiguous_requirement(steps):
        return True
    forbid = {
        "버튼 이름": r"(?:버튼 이름|버튼 문구|레이블|라벨).{0,16}(?:숨기|숨겨|없애|제거|삭제|생략)",
        "AI 결과 수정": r"(?:수정|편집|변경).{0,16}(?:불가|금지|차단|막아|막고|없게|비활성|못하게)",
        "AI 판단 근거": r"(?:출처|근거|사용한 정보).{0,16}(?:가리|숨겨|생략|제거|감춰)",
        "실행 취소": r"(?:실행 취소|되돌리기).{0,16}(?:비활성|제거|없애|차단)",
        "입력 예시 구분": r"(?:입력칸|입력란|필드)\s*안에만|예시.{0,16}(?:제거|삭제|숨기)",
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
