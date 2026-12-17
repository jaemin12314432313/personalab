"""종료 로그와 화면 상태에서 검증 가능한 사실만 계산한다. 턴 번호는 리포트 기준(1부터)."""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from urllib.parse import urlsplit

from app.core.config import (
    REVIEW_MAX_ELEMENTS,
    REVIEW_PRINCIPLES,
    REVIEW_REVISION,
    REVIEW_TEXT_LIMIT,
    RULE_REASON_PREFIX,
)
from app.schemas.report import PersonaResultOut, ReviewEvidence, ReviewMetrics, UXReview
from app.services.review_views import view_shape


def fingerprint(*fields):
    return sha256("\0".join(fields).encode()).hexdigest()[:20]


def page_key(screen):
    # 입력·스크롤마다 달라지는 상태 ID는 캡처를 찾을 때만 사용한다.
    if not screen.get("url"):
        return fingerprint("prototype", screen["id"])
    url = urlsplit(screen["url"])
    _, shape = view_shape(screen)
    return fingerprint(url.path, url.fragment, screen.get("label") or "", shape)


@dataclass
class Signal:
    ref: ReviewEvidence
    page: str
    label: str
    observation: list[dict]
    flag: str
    detail: str
    controls: list[str]
    text: str
    drop: str
    destination: str

    def prompt(self, code):
        # 연결된 관찰은 한 건만 전달한다. 행동 의도와 그 뒤 실제로 표시된 알림을 구분한다.
        intent, _, alert = self.ref.note.partition("화면 알림 “")
        return {
            "id": code,
            "page": self.page,
            "screen": self.label,
            "action": self.ref.action,
            "target": self.ref.target,
            "reason": intent[:REVIEW_TEXT_LIMIT],
            "alert_after_action": alert.rstrip("”")[:REVIEW_TEXT_LIMIT],
            "observations": self.observation,
            "signal": self.detail,
            "drop": self.drop,
            "to": self.destination,
        }

    @property
    def eligible(self):
        if self.flag in {"unchecked", "limited"}:
            return False
        if self.observation:
            return any(o["polarity"] == "issue" for o in self.observation)
        # 명시적인 반응이 없는 단순 이동·입력, 중단 자체를 불편의 증거로 쓰지 않는다.
        return bool(self.flag or (self.ref.action == "abandon" and self.ref.note))

    def anchors(self):
        if self.ref.element is not None:
            return [self.ref.element] if self.ref.element in self.controls else []
        return list(dict.fromkeys(self.controls))


def signal_id(ref):
    suffix = f"N{ref.observation_index + 1}" if ref.observation_index else ""
    return f"P{ref.persona_id}T{ref.turn}{suffix}"


def view_label(s):
    title, _ = view_shape(s)
    return title or s.get("label") or str(s.get("id", ""))


def execution_limit(note):
    return bool(
        re.search(
            r"실행기|샌드박스|조작 가능한 요소|행동 (한도|횟수)|토큰 (부족|제한)|"
            r"허용 범위 밖 요청|브라우저 보안 정책",
            note,
        )
    )


def collect(results: list[PersonaResultOut], screens: dict):
    metrics = ReviewMetrics(reached_with_friction=0)
    people = defaultdict(set)
    signals = {}
    pages = {key: page_key(s) for key, s in screens.items()}
    labels = {pages[k]: view_label(s) for k, s in screens.items()}
    abandoned = Counter()
    limits = Counter()
    excluded = []
    for person in results:
        act = person.act
        if not act:
            metrics.missing += 1
            continue
        metrics.participants += 1
        if act.end.result == "complete":
            metrics.reached += 1
        elif (
            act.events
            and act.events[-1].action == "abandon"
            and act.end.drop_reason != "MAX_TURNS"
            and not (
                act.end.drop_reason == "NAVIGATION_LOST"
                and (act.events[-1].reason or "").startswith(RULE_REASON_PREFIX)
            )
        ):
            metrics.abandoned += 1
            last_screen = act.events[-1].screen
            abandoned[pages.get(last_screen, last_screen)] += 1
        else:
            metrics.stopped += 1
            limits[act.end.drop_reason or "OTHER"] += 1
        for screen_id in act.path:
            people[pages.get(screen_id, screen_id)].add(person.id)
        counts = Counter(e.action for e in act.events)
        metrics.clicks += counts["click"]
        metrics.fills += counts["fill"]
        metrics.scrolls += counts["scroll"]
        reactions = {
            o.polarity for e in act.events for o in e.observations if not execution_limit(o.note)
        }
        metrics.positive_people += int("good" in reactions)
        if "issue" in reactions:
            metrics.friction_people += 1
            if act.end.result == "complete":
                metrics.reached_with_friction += 1
        previous = None
        for e in act.events:
            screen = screens.get(e.screen, {})
            page = pages.get(e.screen, e.screen)
            people[page].add(person.id)
            label = labels.get(page) or e.screen
            controls = screen.get("elements") or []
            names = [
                str(c["text"]).strip()
                for c in controls
                if c.get("text") and c.get("in_view") is not False
            ]
            flag = detail = ""
            if (
                previous
                and e.action in ("click", "fill")
                and e.target
                and (e.screen, e.action, e.target)
                == (previous.screen, previous.action, previous.target)
            ):
                metrics.repeated += 1
                flag, detail = "repeat", "같은 화면 상태에서 같은 이름의 요소에 연속 행동"
            unchecked = [
                c.get("text") or "필수 항목"
                for c in controls
                if c.get("type") == "checkbox"
                and c.get("checked") is False
                and (c.get("required") or "(필수)" in (c.get("text") or ""))
            ]
            if (
                unchecked
                and e.action == "click"
                and e.to
                and pages.get(e.to, e.to) != page
                and re.search(
                    r"다음|계속|가입|제출|완료|next|continue|submit", e.target or "", re.I
                )
            ):
                metrics.unchecked_transitions += 1
                flag, detail = (
                    "unchecked",
                    "필수 체크 누락 상태에서 다른 화면으로 이동 · " + ", ".join(unchecked),
                )
            previous = e
            base_ref = ReviewEvidence(
                persona_id=person.id,
                turn=e.turn,
                screen=e.screen,
                action=e.action,
                target=e.target or "",
                note=e.reason or "",
            )
            # 하나의 턴에서 UI와 UX에 관한 다른 의견이 나와도 서로의 근거가 되지 않는다.
            notes = list(enumerate(e.observations))
            for index, o in notes or [(None, None)]:
                ref = base_ref.model_copy(
                    update={
                        "observation_index": index,
                        "dimension": o.dimension if o else "",
                        "severity": o.severity if o else None,
                        "element": o.element if o else None,
                    }
                )
                observations = [{**o.model_dump(), "note": o.note[:REVIEW_TEXT_LIMIT]}] if o else []
                # 실제로 해당 관찰에 연결한 요소를 목록 앞에 둔다. 화면 밖 대상은 제외한다.
                visible = list(dict.fromkeys(names))
                if ref.element and ref.element in visible:
                    visible.remove(ref.element)
                    visible.insert(0, ref.element)
                special = flag
                if (e.reason or "").startswith(RULE_REASON_PREFIX) and e.action == "abandon":
                    special = "limited"
                if o and execution_limit(o.note):
                    special = "limited"
                    excluded.append(f"{person.id}:{e.turn}:{index}")
                signals[signal_id(ref)] = Signal(
                    ref,
                    page,
                    label,
                    observations,
                    special,
                    detail,
                    visible[:REVIEW_MAX_ELEMENTS],
                    (screen.get("description") or "")[:REVIEW_TEXT_LIMIT],
                    e.drop_reason or "",
                    labels.get(pages.get(e.to), ""),
                )
    review = UXReview(
        rev=REVIEW_REVISION,
        principles=REVIEW_PRINCIPLES,
        metrics=metrics,
        exposure={k: len(v) for k, v in people.items()},
        page_labels={k: labels.get(k, k) for k in people},
        page_by_screen={screen: page for screen, page in pages.items() if page in people},
        abandoned_by_page={k: abandoned[k] for k in people},
        evaluation="empty",
        view_grouping=True,
        limitations=dict(limits),
        excluded_observations=excluded,
    )
    return review, signals
