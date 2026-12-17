"""주소를 유지하는 화면도 관찰 가능한 구조로 구분한다. 입력값은 분류에 쓰지 않는다."""

import re
from hashlib import sha256
from urllib.parse import urlsplit

SECTION = re.compile(
    r"^(?:새 )?[가-힣 ]{2,16} (?:등록|작성|검색|예약|신청|목록|상세|수정|결제|설정|관리)$"
)
PROFILE = re.compile(
    r"^(?:계정 정보|회원 정보|내 프로필|주문 내역|장바구니|배송지 관리|결제 정보)$"
)
AUTH_DONE = re.compile(r"가입(?:이|을)?\s*완료(?:되|됐|했)|sign.?up complete", re.I)


def view_title(screen):
    if not screen.get("url"):
        return ""
    elements = screen.get("elements") or []
    shown = [e for e in elements if e.get("in_view") is not False]
    labels = [e.get("text") or "" for e in shown]
    if any(e.get("map_surface") or e.get("text") == "지도 중앙 지점" for e in shown):
        return "지도 · 위치 선택"
    if any(re.search(r"카메라|camera_alt|take photo", x, re.I) for x in labels) and any(
        re.search(r"사진 불러오기|갤러리|사진 선택|photo_library|choose photo", x, re.I)
        for x in labels
    ):
        return "사진 선택"
    if any(e.get("dialog") for e in shown):
        return "대화상자"
    if any("장소명 또는 주소" in t for t in labels) and any("close" in t for t in labels):
        return "지도 · 위치 검색"
    if (
        any("영업시간" in (e.get("text") or "") for e in elements)
        and any(
            "점포" in (e.get("text") or "") or "지도 수정" in (e.get("text") or "")
            for e in elements
        )
        and any(e.get("kind") == "textarea" for e in elements)
    ):
        return "점포 정보 수정"
    if any("시장" in (e.get("text") or "") and e.get("kind") == "select" for e in elements) and any(
        (e.get("text") or "").strip() == "선택 완료" for e in elements
    ):
        return "시장 선택"
    intro = [s.strip() for s in (screen.get("description") or "").splitlines() if s.strip()][:14]
    passwords = sum(e.get("type") == "password" for e in elements)
    if any(AUTH_DONE.search(s) for s in intro):
        return "회원가입 완료"
    if passwords > 1 and any(re.search(r"회원\s*가입|sign up", s, re.I) for s in intro):
        return "회원가입"
    if passwords and any(re.fullmatch(r"로그인|sign in|log in", s, re.I) for s in intro):
        return "로그인"
    for line in intro[:4]:
        if re.fullmatch(r"(?:아이디|비밀번호|계정)\s*(?:찾기|재설정)", line):
            return line
    for line in intro:
        if PROFILE.fullmatch(line):
            return line
    # 특정 서비스 이름, 계정, URL, 폼 입력값을 분기 조건으로 쓰지 않는다.
    for line in intro:
        if SECTION.fullmatch(line) and any(
            line.removeprefix("새 ") in (e.get("text") or "") for e in elements
        ):
            return line.removeprefix("새 ")
    return ""


def view_shape(screen):
    """같은 섹션 안에서 폼이 열렸는지 구별하되 스크롤·옵션과 입력값은 무시한다."""
    title = view_title(screen)
    # 같은 편집 화면에서 세부 입력을 펼쳐도 분모와 문제 묶음을 유지한다.
    if title in (
        "지도 · 위치 선택",
        "사진 선택",
        "점포 정보 수정",
        "시장 선택",
        "지도 · 위치 검색",
    ):
        return title, title
    elements = screen.get("elements") or []
    if title == "대화상자":
        elements = [e for e in elements if e.get("dialog")]
    fields = sorted(
        (e.get("kind") or "") + "." + (e.get("type") or "")
        for e in elements
        if e.get("kind") in {"input", "textarea", "select"} and e.get("type") != "hidden"
    )
    if title in {"로그인", "회원가입", "회원가입 완료"}:
        return title, title
    if title and fields:
        title += " · 입력"
    if title == "대화상자":
        # 같은 URL 안의 확인창을 구분하되 임의의 본문을 표시하거나 전송하지 않는다.
        fields += sorted(str(e.get("text") or "") for e in elements if e.get("kind") == "button")
    return title, "|".join([title, *fields])


def fingerprint(*fields):
    return sha256("\0".join(fields).encode()).hexdigest()[:20]


def page_key(screen):
    # 입력·스크롤마다 달라지는 상태 ID는 캡처를 찾을 때만 사용한다.
    if not screen.get("url"):
        return fingerprint("prototype", screen["id"])
    url = urlsplit(screen["url"])
    _, shape = view_shape(screen)
    return fingerprint(url.path, url.fragment, screen.get("label") or "", shape)
