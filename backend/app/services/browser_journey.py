"""한 브라우저 탐색에서만 유지하는 화면 단서와 방문 기록."""

import re
from collections import deque
from urllib.parse import urlsplit

from app.core.config import (
    BROWSER_CONFIRMATION_MAX_CHARS,
    BROWSER_NOTICE_LIMIT,
    BROWSER_RECENT_OBSERVATIONS,
    BROWSER_REMEMBERED_CONTROLS,
    BROWSER_TIMEOUT_MS,
)

# 알림의 본문은 사이트가 만든 데이터다. 입력값과 식별자를 기억이나 근거로 남기지 않는다.
PRIVATE = re.compile(
    r"https?://\S+|[\w.+-]+@[\w.-]+|\b\d[\d -]{6,}\d\b|"
    r"(?:비밀번호|인증번호|password|token|otp|passcode)\s*[:=]\s*\S+",
    re.I,
)
NOTICE = re.compile(
    r"먼저|필요합|필요해|필수 정보|할 수 없|해야 (?:이용|진행|등록)|"
    r"저장 완료|(?:열어|돌아가|이동해|눌러|선택해)\s*주세요|"
    r"(?:선택|입력|등록|인증|확인|설정)(?:해|하신 후|한 뒤| 후)|"
    r"\b(?:first|before you|please (?:enter|select|complete)|required to|you (?:need|must))\b",
    re.I,
)


def public_notice(text, private_values=()):
    value = " ".join(text.split())
    for secret in sorted((" ".join(v.split()) for v in private_values if v), key=len, reverse=True):
        if secret:
            value = value.replace(secret, "[가림]")
    return PRIVATE.sub("[가림]", value)[:BROWSER_CONFIRMATION_MAX_CHARS]


async def interaction_state(page, screen):
    """기존 화면 식별자에 없는 검색어·지도 변화만 방문 카운터에 반영한다."""
    fields = [
        e["id"]
        for e in screen["elements"]
        if e.get("in_view")
        and (
            e.get("map_surface")
            or (
                e.get("kind") == "input"
                and (
                    e.get("type") == "search"
                    or (
                        e.get("type") == "text"
                        and re.search(r"검색|search", e.get("text", ""), re.I)
                    )
                )
            )
        )
    ]
    if not fields:
        return None
    return await page.evaluate(
        """ids=>{
      let hash=0;
      for(const id of ids){
        const el=document.querySelector('[data-personalab-element="'+id+'"]');
        if(!el)continue;
        const state=el.tagName==='INPUT'?
          (['text','search'].includes(el.type)?el.value.trim():''):
          [...el.querySelectorAll('img')].slice(0,24).map(t=>{
             const b=t.getBoundingClientRect();
             return [t.src.split('?')[0],Math.round(b.x/20),Math.round(b.y/20)].join('/');
          }).sort().join('|');
        for(const c of state)hash=(Math.imul(31,hash)+c.charCodeAt(0))|0;
      }
      return hash;
    }""",
        fields,
    )


class JourneyMemory:
    def __init__(self):
        self.notices = deque(maxlen=BROWSER_NOTICE_LIMIT)
        self.reactions = deque(maxlen=BROWSER_RECENT_OBSERVATIONS)
        self.controls = deque(maxlen=BROWSER_REMEMBERED_CONTROLS)
        self.alerts = deque(maxlen=BROWSER_NOTICE_LIMIT)
        self.private = set()
        self.previous_id = None
        self.seen_fields = set()
        self.nav_notice = None

    def dialog(self, dialog):
        # 실제 닫기와 확인/취소 선택은 기존 브라우저 핸들러가 전담한다.
        if dialog.type == "alert":
            self.alerts.append(public_notice(dialog.message, self.private))

    def remember(self, turn, message):
        if message and not any(n["text"] == message for n in self.notices):
            self.notices.append({"turn": turn, "text": message})

    def view(self, screen, turn, history=()):
        for message in self.alerts:
            self.remember(turn, message)
        self.alerts.clear()
        current = [
            public_notice(text, self.private)
            for text in screen.get("visible_messages", ())
            if NOTICE.search(text)
        ][:BROWSER_NOTICE_LIMIT]
        for text in current:
            self.remember(turn, text)
        # 이름은 실제로 보았던 것만 회상한다. 과거 화면의 id로 조작할 수는 없다.
        visible = [e for e in screen["elements"] if e.get("in_view")]
        self.seen_fields.update(
            public_notice(e["text"], self.private)
            for e in visible
            if e.get("kind") in ("input", "textarea", "select") and e.get("text")
        )
        focus = next((e for e in screen["elements"] if e.get("invalid_focus")), None)
        if focus:
            feedback = {
                "상태": "필수 입력 누락"
                if focus["invalid_focus"] == "missing"
                else "입력 형식 확인"
            }
            if focus in visible:
                feedback["오류 표시 대상"] = focus["id"]
            else:
                y = (focus.get("rect") or {}).get("y", 0)
                height = (screen.get("viewport") or {}).get("height", 0)
                feedback["위치"] = "위쪽에 가려짐" if y < height / 2 else "아래쪽에 가려짐"
                label = public_notice(focus.get("text") or "", self.private)
                if label in self.seen_fields:
                    feedback["앞서 본 항목"] = label
            screen = {**screen, "form_feedback": feedback}
        visible_names = {public_notice(e["text"], self.private) for e in visible}
        earlier = [name for name in self.controls if name not in visible_names]
        for e in visible:
            if e["kind"] in ("button", "summary", "a") or e.get("clickable"):
                name = public_notice(e["text"], self.private)
                if name and name not in self.controls:
                    self.controls.append(name)
        memory = {
            "notices": list(self.notices),
            "recent_reactions": list(self.reactions),
            "previously_seen_controls": earlier,
            "same_as_previous": self.previous_id == screen["id"],
        }
        # A → B → A에서도 현재 상태에서 이미 시도한 선택을 구별한다.
        # 반복 선택을 막거나 다른 버튼을 대신 누르지 않는다.
        prior = [
            {"action": h["action"], "target": public_notice(h.get("target") or "", self.private)}
            for h in history
            if h.get("screen_id") == screen["id"]
        ]
        nav = {
            public_notice(e["text"], self.private): e["id"]
            for e in visible
            if e.get("nav_kind") == "global" and e.get("text")
        }
        if self.nav_notice:
            name, _ = self.nav_notice
            if name not in nav or (history and history[-1].get("target") == name):
                self.nav_notice = None
        for message in current:
            match = next(
                (
                    name
                    for name in nav
                    if name
                    and re.search(
                        r"(?:^|[\s·])" + re.escape(name) + r"(?:에서|으로|로\s|\s*→)", message
                    )
                ),
                None,
            )
            if match and re.search("저장 완료|열어 주세요|이동해 주세요|돌아가", message):
                self.nav_notice = (match, message)
        if self.nav_notice:
            name, message = self.nav_notice
            memory["navigation_notice"] = {
                "text": message,
                "name": name,
                "visible_target": nav[name],
            }
        if prior:
            memory["tried_here"] = prior[-BROWSER_RECENT_OBSERVATIONS:]
        self.previous_id = screen["id"]
        return {**screen, "visible_messages": current, "journey_memory": memory}

    def after(self, decision, turn):
        if self.alerts:
            decision["browser_alerts"] = list(self.alerts)
            for message in self.alerts:
                self.remember(turn, message)
            self.alerts.clear()
        for obs in decision.get("observations") or ():
            if obs.get("polarity") == "issue" and obs.get("note"):
                self.reactions.append(public_notice(obs["note"], self.private))


class VisitHistory:
    """현재 탭에서 직접 관찰한 같은 출처의 이전 항목만 돌아갈 수 있다."""

    def __init__(self, page):
        self.page = page
        self.visited = {}
        self.non_get = set()
        self.previous = None

    def request(self, request):
        if request.is_navigation_request() and request.method != "GET":
            self.non_get.add(request.url.split("#")[0])

    async def entries(self):
        return await self.page.evaluate("""() => {
          const nav = window.navigation;
          if (!nav?.currentEntry) return [];
          const current = nav.currentEntry;
          const prev = nav.entries().find(e => e.index === current.index - 1);
          return [current, prev].map(e => e ? [e.key, e.url] : null);
        }""")

    async def observe(self):
        self.previous = None
        pair = await self.entries()
        if not pair or not pair[0]:
            return False
        (key, url), prev = pair
        if url != self.page.url:
            return False
        self.visited[key] = url
        if not prev or not prev[1] or self.visited.get(prev[0]) != prev[1]:
            return False
        before, now = urlsplit(prev[1]), urlsplit(url)
        if (
            (before.scheme, before.netloc) != (now.scheme, now.netloc)
            or before.scheme not in ("https", "http")
            or prev[1].split("#")[0] in self.non_get
        ):
            return False
        self.previous = pair
        return True

    async def back(self):
        if not self.previous or self.previous != await self.entries():
            return False
        self.previous = None
        await self.page.go_back(wait_until="domcontentloaded", timeout=BROWSER_TIMEOUT_MS)
        return True
