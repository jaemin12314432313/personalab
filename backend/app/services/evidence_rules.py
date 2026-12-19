"""관찰 시점과 화면 단서로 판단할 수 있는 모순만 기계적으로 거른다."""

import re
from itertools import groupby

from app.core.config import REPEATED_ALERT_LIMIT
from app.services.browser_journey import public_notice

BENEFIT = re.compile(
    r"순서가\s*분명|(?:바로|먼저)\s*(?:알\s*수|알았|보였|보인다|보여요|이해했)|"
    r"(?:단계|방법|상태|이유|순서|일).{0,12}(?:알 수 있|명확했|분명했)|"
    r"쉽게\s*(?:찾|알|확인)|바로\s*(?:넣을|입력할)\s*수"
)
DIFFICULTY = re.compile(
    r"어렵|어려|혼란|헷갈|모르|불편|부담|망설|막[혔히힌혀]|실패|모호|불분명|"
    r"안\s*보|보이지\s*않|잘못|못\s*(?:찾|했|하|알|보)|아니|없어서|문제|오류|"
    r"다시|번거|불안|가려|지연|작아서|지만|는데|않|불확실|수\s*없|못했|없었|안\s*됐"
)
WARNING = re.compile(r"먼저|필요|실패|없습니다|없어요|필수|해주세요|입력하|오류|찾지 못|확인하")


def positive_only(note):
    return bool(BENEFIT.search(note) and not DIFFICULTY.search(note))


def evidence_gap(issue, signal, note):
    """관찰은 남기되 확인되지 않은 범위와 인과관계는 개선 후보에서 보류한다."""
    title = issue.title
    if re.search(r"영어|영문", note + " " + title) and getattr(signal, "icon_only", False):
        return "아이콘의 실제 문구 확인 필요"
    if re.search(r"검색.{0,20}(?:없|실패|안 됨|오류)", title) and re.search(
        r"검색.{0,8}(?:사용할 수 없|실패했|오류)", signal.ref.note
    ):
        return "검색 서비스 오류 확인 필요"
    if re.search(r"(?:목록|선택지).{0,26}(?:없음|누락|미제공)", title) and signal.selected:
        return "현재 선택 범위에서만 관찰됨"
    if re.search(r"(?:완료|선택|저장|클릭|등록|입력)\s*(?:직)?후", title) and not re.search(
        r"후|뒤|눌렀|했는데|했지만|여전히|반영|방금|그대로", note
    ):
        return "행동 이후 결과 미확인"
    if re.search(r"형식|입력\s*규칙", title) and not re.search(
        r"형식|규칙|예시|양식|숫자|하이픈|자릿수|오류|몇\s*자|입력\s*방법", note
    ):
        return "입력 형식과 관련된 근거 부족"
    if re.search(r"반복|중복", title) and not re.search(
        r"다시\s*(?:뜨|떠|보|나타|나오|표시|안내)|반복|계속|또\s*(?:떠|보|나)|여러\s*번|두 번|중복",
        note,
    ):
        return "반복 여부 미확인"
    return ""


def warning_key(row):
    if row.action != "click" or not row.target:
        return None
    alert = (row.reason or "").partition("화면 알림 “")[2].rstrip("”")
    if not alert or not WARNING.search(alert):
        return None
    return getattr(row, "screen_id", None) or row.screen, row.target, public_notice(alert)


def repeated_warnings(rows):
    for key, group in groupby(rows, warning_key):
        if key:
            repeated = list(group)
            if len(repeated) >= REPEATED_ALERT_LIMIT:
                yield key, repeated


def copy_only(fix, visible):
    """같은 안내를 다른 따옴표나 공백으로 다시 쓰는 제안도 검사한다."""

    def norm(s):
        return re.sub(r"[\W_]+", "", s.lower())

    changes = " ".join([fix.change, *fix.steps])
    if re.search(r"옮기|이동|연결|바꾸|교체|재배치|비활성|자동|강조", changes):
        return False
    lines = [norm(v) for v in visible if v]
    for step in (fix.change, *fix.steps):
        if not re.search(r"추가|표시|넣어|붙이|붙여|두어|노출|넣고|보여", step):
            continue
        for quote in re.findall(r"""[‘“'"]([^’”'"]+)[’”'"]""", step):
            phrase = norm(quote)
            if len(phrase) >= 5 and any(phrase in line for line in lines):
                if not re.search(r"대신|기존|변경|수정|축소|분리|에서.{0,12}로", step):
                    return True
    return False
