"""전반 탐색에서만 허용하는 자연 종료와 실행 환경 제약을 구분한다."""

import re

from app.core.config import SITE_MIN_DISTINCT_TRANSITIONS
from app.services.review_views import page_key, view_title

# 실제로 드러난 제약만 분리한다. 단순한 로딩, 불편, 길 찾기 어려움은 해당하지 않는다.
TOOL_LIMIT = re.compile(
    r"실행기|샌드박스|조작 가능한 요소.{0,12}(?:목록|제한|없)|행동 한도|토큰 (부족|제한)|"
    r"허용 범위 밖 요청|브라우저 보안 정책|"
    r"(?:에이전트|자동화 도구|테스트 환경|브라우저 자동화).{0,20}"
    r"(?:제약|제한|지원하지|할 수 없|불가|미지원)|"
    r"(?:테스트 (?:사진|파일)|가상 위치).{0,12}(?:준비되지|제공되지|없어|없다)",
    re.I,
)
NETWORK_FAILURE = re.compile(
    r"ERR_(?:CONNECTION_REFUSED|INTERNET_DISCONNECTED|NAME_NOT_RESOLVED)|"
    r"네트워크 연결을 확인|인터넷에 연결되어 있지|failed to fetch|network error",
    re.I,
)
WAITING = re.compile(r"로딩\s*중|잠시만 기다|처리\s*중|불러오는 중|loading\W*$", re.I)


def observed_limit(screen):
    """실제 관찰한 환경 상태로만 전용 종료 선택지를 연다."""
    if NETWORK_FAILURE.search(" ".join(screen.get("visible_messages", ()))):
        return "연결 오류 관찰"
    if not screen.get("test_photo_ready") and any(
        e.get("in_view") and e.get("type") == "file" for e in screen.get("elements", ())
    ):
        return "테스트 파일 미제공"
    return None


def interruption(screen, reason):
    if TOOL_LIMIT.search(reason):
        return "실행 도구 제약"
    if NETWORK_FAILURE.search(reason) and NETWORK_FAILURE.search(
        " ".join([screen.get("description") or "", *screen.get("visible_messages", [])])
    ):
        return "연결 오류 관찰"
    return None


class VisitProgress:
    """입력·스크롤, 인증 화면, 같은 경로 왕복만으로는 마치기 선택지를 주지 않는다."""

    def __init__(self):
        self.previous = None
        self.was_dialog = False
        self.transitions = set()

    def observe(self, screen, history, *, detail_checked=False):
        controls = screen.get("elements", [])
        # 한 주소에서 메뉴가 바뀌는 앱도 구별한다. 스크롤 위치와 입력값은 사용하지 않는다.
        menu = frozenset(
            re.sub(r"\d+", "#", e.get("text") or "").strip()
            for e in controls
            if e.get("kind") in ("button", "a", "summary")
        )
        key = (page_key(screen), menu)
        auth = any(e.get("type") == "password" for e in controls) or view_title(screen) in {
            "로그인",
            "회원가입",
            "회원가입 완료",
        }
        messages = " ".join(screen.get("visible_messages", ()))
        # 입력값과 화면 밖 본문은 진행 근거로 사용하지 않는다.
        status = " ".join([messages, screen.get("label") or ""])
        pending_fields = any(
            e.get("filled") and e.get("kind") in ("input", "textarea")
            for e in controls
            if e.get("in_view", True)
        )
        dialog = bool(screen.get("dialog_label")) or any(
            e.get("dialog") for e in controls if e.get("in_view", True)
        )
        closed_detail = detail_checked and self.was_dialog and not dialog
        self.was_dialog = dialog
        waiting = (
            not screen.get("capture_ready", True)
            or screen.get("busy")
            or WAITING.search(status)
            or NETWORK_FAILURE.search(status)
            or dialog
        )
        changed = False
        if self.previous and history and not (auth or waiting):
            prev, was_auth = self.previous
            if (
                not was_auth
                and prev != key
                and history[-1]["action"] in ("click", "drag", "long_press")
            ):
                changed = True
                self.transitions.add(frozenset((prev, key)))
        self.previous = (key, auth or bool(waiting))
        return bool(
            len(self.transitions) >= SITE_MIN_DISTINCT_TRANSITIONS
            and not (auth or waiting or pending_fields)
            and (changed or (closed_detail and history and history[-1]["action"] == "click"))
            and not history[-1].get("browser_alerts")
        )
