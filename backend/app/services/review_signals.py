"""종료 로그와 화면 상태에서 검증 가능한 사실만 계산한다. 턴 번호는 리포트 기준(1부터)."""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass

from app.core.config import (
    REVIEW_MAX_ELEMENTS,
    REVIEW_PRINCIPLES,
    REVIEW_REVISION,
    REVIEW_TEXT_LIMIT,
    RULE_REASON_PREFIX,
    TURN_NUMBER_OFFSET,
)
from app.schemas.report import PersonaResultOut, ReviewEvidence, ReviewMetrics, UXReview
from app.services.browser_journey import public_notice
from app.services.evidence_rules import ungrounded
from app.services.exploration_outcome import TOOL_LIMIT, interruption
from app.services.review_views import fingerprint as fingerprint
from app.services.review_views import page_key as page_key
from app.services.review_views import view_shape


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
    selected: tuple[str, ...] = ()
    guarded: bool = False
    icon_only: bool = False
    submitted_before: bool | None = None
    validation_after: bool = False
    saved_before: bool | None = None
    component: str = ""
    previous_validation: str = ""
    unfinished_submission: bool = False
    retried_validation: bool = False
    field_choices: tuple[str, ...] = ()
    other_choices: tuple[str, ...] = ()
    guidance: tuple[str, ...] = ()
    first_map_view: bool = False
    lists_required_fields: bool = False
    correction: dict | None = None
    locked_fields: tuple[dict, ...] = ()
    next_photo_attached: bool = False

    def context(self):
        return {
            **({"impact": action_impact(self)} if self.eligible and self.observation else {}),
            **({"locked_fields": self.locked_fields} if self.locked_fields else {}),
            **({"correction": self.correction} if self.correction else {}),
            "exit_reason": self.ref.note[:REVIEW_TEXT_LIMIT]
            if self.ref.action == "abandon"
            else "",
            "icon_only": self.icon_only,
            "component": self.component,
            "saved_before": self.saved_before,
            "previous_validation": self.previous_validation,
            "submitted_before": self.submitted_before,
            "unfinished_submission": self.unfinished_submission,
            "validation_after": self.validation_after,
            "retried_validation": self.retried_validation,
            "choice_count": len(self.field_choices),
            "first_map_view": self.first_map_view,
            "lists_required_fields": self.lists_required_fields,
            "visible_notices": self.ref.visible_notices,
            "selected_labels": self.selected,
            "scenario_guard": self.guarded,
            "visible_controls": [public_notice(x)[:80] for x in self.controls[:6]],
            "next_screen": self.destination,
            "alert_after_action": public_notice(
                self.ref.note.partition("화면 알림 “")[2].rstrip("”")
            ),
            "action": self.ref.action,
            "target": public_notice(self.ref.target)[:REVIEW_TEXT_LIMIT],
            "next_action": self.ref.next_action,
        }

    def prompt(self, code):
        # 연결된 관찰은 한 건만 전달한다. 행동 의도와 그 뒤 실제로 표시된 알림을 구분한다.
        intent, _, alert = self.ref.note.partition("화면 알림 “")
        return {
            **({"impact": action_impact(self)} if self.eligible and self.observation else {}),
            **({"locked_fields": self.locked_fields} if self.locked_fields else {}),
            **({"correction": self.correction} if self.correction else {}),
            "id": code,
            "page": self.page,
            "screen": self.label,
            "action": self.ref.action,
            "target": self.ref.target,
            "reason": intent[:REVIEW_TEXT_LIMIT],
            "submitted_before": self.submitted_before,
            "saved_before": self.saved_before,
            "component": self.component,
            "previous_validation": self.previous_validation,
            "validation_after": self.validation_after,
            "retried_validation": self.retried_validation,
            "alert_after_action": alert.rstrip("”")[:REVIEW_TEXT_LIMIT],
            "observations": self.observation,
            "signal": self.detail,
            "drop": self.drop,
            "to": self.destination,
            "selected_labels": self.selected,
            "scenario_guard": self.guarded,
            "visible_notices": self.ref.visible_notices,
            "next_action": self.ref.next_action,
        }

    @property
    def eligible(self):
        if self.flag in {"unchecked", "limited", "scenario"}:
            return False
        if self.observation:
            return any(o["polarity"] == "issue" for o in self.observation)
        # 명시적인 반응이 없는 단순 이동·입력, 중단 자체를 불편의 증거로 쓰지 않는다.
        return bool(self.flag or (self.ref.action == "abandon" and self.ref.note))

    def anchors(self):
        if self.ref.element is not None:
            return [self.ref.element] if self.ref.element in self.controls else []
        return list(dict.fromkeys(self.controls))


def action_impact(signal):
    """발언과 직접 연결된 사실만 분류한다. 결과가 없으면 불편을 부정하지 않는다."""
    text = " ".join(o["note"] for o in signal.observation if o["polarity"] == "issue")
    if not text or signal.guarded or signal.flag in {"scenario", "limited", "unchecked"}:
        return ""
    ref = signal.ref
    if ref.action == "abandon" and ref.severity == "blocking":
        return "이탈 시점"
    if (signal.previous_validation or signal.validation_after) and re.search(
        r"필수|경고|입력해|누락|빠[진졌]|무엇을 고|수정할|오류|막혔|저장되지", text
    ):
        return "경고 후 재시도" if signal.retried_validation else "입력 경고"
    if signal.flag == "repeat" and re.search(r"다시|반복|거듭|두 번|안 되|안 돼|안 보", text):
        if not ref.element or ref.element == ref.target:
            return "연속 조작"
    if (
        signal.next_photo_attached
        and ref.action == "click"
        and ref.target
        and ref.element == ref.target
        and re.search(r"사진|촬영|카메라|이미지|파일", text)
    ):
        return "다음 행동에서 사진 첨부"
    return ""


def validation_message(reason):
    alert = (reason or "").partition("화면 알림 “")[2].partition("”")[0]
    if not re.search(r"필수|누락|입력해 주세요|선택해 주세요|형식이 올바르지", alert):
        return ""
    return public_notice(alert)[:REVIEW_TEXT_LIMIT]


def choice_groups(controls, element):
    """선택지 원문은 로컬 교차 검사에만 사용하고 모델에 추가 전송하지 않는다."""
    groups = [
        (
            c.get("text"),
            tuple(
                o["text"].strip()
                for o in c.get("options") or []
                if isinstance(o, dict) and isinstance(o.get("text"), str) and o.get("value") != ""
            ),
        )
        for c in controls
        if c.get("kind") == "select" and c.get("in_view", True)
    ]
    matched = [opts for name, opts in groups if name == element]
    if not element or len(matched) != 1 or not matched[0]:
        return (), ()
    other = {opt for name, opts in groups if name != element for opt in opts}
    return matched[0], tuple(sorted(other.difference(matched[0])))


def component_for(controls, element):
    """동일한 문구의 요소가 여러 종류이면 입력 방식을 추측하지 않는다."""
    if not element:
        return ""
    names = {
        "select": "선택 목록",
        "textarea": "텍스트 영역",
        "input": "입력 필드",
        "checkbox": "체크박스",
        "radio": "라디오 버튼",
        "button": "버튼",
        "a": "링크",
    }
    kinds = {
        names.get(c.get("type"))
        if c.get("type") in ("checkbox", "radio")
        else names.get(c.get("kind"), "")
        for c in controls
        if c.get("in_view", True) and c.get("text") == element
    }
    return next(iter(kinds)) if len(kinds) == 1 else ""


def link_corrections(signals):
    """한 사람의 연속 기록에서 경고 → 한 필드 수정 → 동일 버튼 → 저장 확인만 연결한다."""
    groups = defaultdict(lambda: defaultdict(list))
    for s in signals.values():
        s.correction = None
        groups[s.ref.persona_id][s.ref.turn].append(s)
    for turns in groups.values():
        start = changed = retry = None
        previous_turn = None
        for turn in sorted(turns):
            s = turns[turn][0]
            blocked = any(e.guarded or e.flag in {"limited", "scenario"} for e in turns[turn])
            if previous_turn is None or turn != previous_turn + 1 or blocked:
                start = changed = retry = None
            previous_turn = turn
            if blocked:
                continue
            if retry:
                if s.saved_before is True and retry.saved_before is False:
                    link = {
                        "warning_turn": start.ref.turn,
                        "edit_turn": changed.ref.turn,
                        "field": public_notice(changed.ref.target)[:REVIEW_TEXT_LIMIT],
                        "retry_turn": retry.ref.turn,
                        "saved_turn": turn,
                    }
                    for n in {start.ref.turn, start.ref.turn + 1, changed.ref.turn}:
                        for event in turns[n]:
                            if (
                                event is start
                                or event.previous_validation
                                or (event.ref.element == changed.ref.target)
                            ):
                                event.correction = link
                start = changed = retry = None
            if s.ref.action == "click" and s.validation_after:
                start = s if s.ref.target and s.saved_before is False else None
                changed = None
            elif not start or s.page != start.page or s.saved_before is not False:
                start = changed = None
            elif s.ref.action == "scroll":
                continue
            elif (
                s.ref.action == "fill"
                and s.ref.target
                and s.ref.target in s.controls
                and not changed
                and not s.validation_after
            ):
                changed = s
            elif s.ref.action == "click" and changed and s.ref.target == start.ref.target:
                retry = s
            else:
                start = changed = None


def signal_id(ref):
    suffix = f"N{ref.observation_index + 1}" if ref.observation_index else ""
    return f"P{ref.persona_id}T{ref.turn}{suffix}"


def view_label(s):
    title, _ = view_shape(s)
    return title or s.get("label") or str(s.get("id", ""))


def execution_limit(note):
    return bool(TOOL_LIMIT.search(note))


def restricted(facts, observation):
    if not facts.get("scenario_guard"):
        return False
    # 제한한 확정 동작과 별개의 시각적 단서는 보존한다.
    return not observation or bool(
        re.search(
            r"확정|선택 완료|저장|진행|넘어|막혀|막혔|누를|버튼|못 하|안 돼", observation.note
        )
    )


def collect(results: list[PersonaResultOut], screens: dict, annotations=None):
    annotations = annotations or {}
    metrics = ReviewMetrics(reached_with_friction=0)
    people = defaultdict(set)
    signals = {}
    pages = {key: page_key(s) for key, s in screens.items()}
    labels = {pages[k]: view_label(s) for k, s in screens.items()}
    abandoned = Counter()
    limits = Counter()
    excluded = []
    latest = {}
    for (pid, turn), values in annotations.items():
        if values.get("task_checks") and (pid not in latest or latest[pid][0] < turn):
            latest[pid] = (turn, values["task_checks"])
    checks = Counter()
    for person in results:
        act = person.act
        if not act:
            metrics.missing += 1
            continue
        metrics.participants += 1
        if person.id in latest:
            checks.update(
                {k: int(v) for k, v in latest[person.id][1].items() if isinstance(v, bool)}
            )
        if act.end.result == "complete":
            metrics.reached += 1
        elif act.end.result == "explored":
            metrics.explored += 1
        elif act.end.result == "limited":
            metrics.limited += 1
            limits["EXECUTION_LIMIT"] += 1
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
            o.polarity
            for e in act.events
            for o in e.observations
            if not (o.polarity == "issue" and ungrounded(o.note))
            and not interruption(screens.get(e.screen, {}) or {}, o.note)
            and not restricted(annotations.get((person.id, e.turn - TURN_NUMBER_OFFSET), {}), o)
        }
        metrics.positive_people += int("good" in reactions)
        if "issue" in reactions:
            metrics.friction_people += 1
            if act.end.result == "complete":
                metrics.reached_with_friction += 1
        previous = None
        seen_map_pages = set()
        final_checks = latest.get(person.id, (None, {}))[1]
        for pos, e in enumerate(act.events):
            facts = annotations.get((person.id, e.turn - TURN_NUMBER_OFFSET), {})
            following = act.events[pos + 1] if pos + 1 < len(act.events) else None
            next_facts = annotations.get((person.id, e.turn + 1 - TURN_NUMBER_OFFSET), {})
            screen = screens.get(e.screen, {})
            page = pages.get(e.screen, e.screen)
            people[page].add(person.id)
            label = labels.get(page) or e.screen
            controls = screen.get("elements") or []
            map_open = any(c.get("map_surface") and c.get("in_view", True) for c in controls)
            first_map = map_open and page not in seen_map_pages
            if map_open:
                seen_map_pages.add(page)
            guidance = tuple(
                line.strip()
                for line in (screen.get("description") or "").splitlines()
                if re.search(r"입력해|선택해|입력한 뒤|등록할 수 없|확인한 후", line)
            )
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
            # 같은 참여자의 바로 앞 동작에서 실제로 보인 검증 알림만 전달한다.
            prior = ""
            if previous and previous.to == e.screen and previous.action == "click":
                prior = validation_message(previous.reason)
            previous = e
            base_ref = ReviewEvidence(
                persona_id=person.id,
                turn=e.turn,
                screen=e.screen,
                action=e.action,
                target=e.target or "",
                note=e.reason or "",
                visible_notices=[
                    public_notice(m)[:REVIEW_TEXT_LIMIT]
                    for m in facts.get("visible_notices", [])
                    if isinstance(m, str)
                ][:3],
                next_action=(
                    following.action + " " + public_notice(following.target or "")[:80]
                ).strip()
                if following
                else "",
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
                if interruption(screen, e.reason or "") and not o:
                    special = "limited"
                if restricted(facts, o):
                    special = "scenario"
                    if o:
                        excluded.append(f"{person.id}:{e.turn}:{index}")
                elif o and (
                    interruption(screen, o.note) or (o.polarity == "issue" and ungrounded(o.note))
                ):
                    special = "limited"
                    excluded.append(f"{person.id}:{e.turn}:{index}")
                choices, others = choice_groups(controls, ref.element)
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
                    tuple(facts.get("selected_labels", [])),
                    bool(facts.get("scenario_guard")),
                    any(
                        c.get("icon_only") and c.get("text") == (ref.element or ref.target)
                        for c in controls
                        if c.get("in_view", True)
                    ),
                    component=component_for(controls, ref.element),
                    next_photo_attached=bool(
                        following
                        and following.turn == e.turn + 1
                        and following.screen == e.to
                        and following.action in ("click", "fill")
                        and next_facts.get("test_photo_attached") is True
                        and next_facts.get("status") != "failed"
                    ),
                    locked_fields=tuple(
                        {"label": public_notice(f["label"])[:48], "state": f["state"]}
                        for f in (screen.get("locked_fields") or [])[:8]
                        if isinstance(f, dict)
                        and isinstance(f.get("label"), str)
                        and f.get("state") in ("disabled", "readonly")
                    ),
                    submitted_before=(facts.get("task_checks") or {}).get("등록 요청"),
                    unfinished_submission=(
                        final_checks.get("상품 저장") is False
                        and final_checks.get("등록 요청") is True
                        and (facts.get("task_checks") or {}).get("등록 요청") is True
                    ),
                    saved_before=(facts.get("task_checks") or {}).get("상품 저장"),
                    previous_validation=prior,
                    field_choices=choices,
                    other_choices=others,
                    first_map_view=first_map,
                    guidance=guidance,
                    lists_required_fields=any(
                        re.search(r"\S+(?:,\s*|와 |과 )\S+.{0,12}입력", line) for line in guidance
                    ),
                    validation_after=bool(validation_message(e.reason))
                    or any(
                        c.get("invalid_focus")
                        for c in (screens.get(e.to) or {}).get("elements", [])
                    ),
                )
    # 같은 사람이 같은 화면에서 실제 경고를 받은 동작을 다시 시도했는지 대조한다.
    # 경고 직후의 관찰에도 연결하되 다른 버튼의 반복은 섞지 않는다.
    retried = set()
    for person in results:
        if not person.act:
            continue
        attempted = set()
        for event in reversed(person.act.events):
            if event.action != "click" or not event.target:
                continue
            step = (pages.get(event.screen, event.screen), event.target)
            if step in attempted and validation_message(event.reason):
                retried.add((person.id, event.turn))
            attempted.add(step)
    for signal in signals.values():
        ref = signal.ref
        turn = ref.turn - 1 if signal.previous_validation else ref.turn
        signal.retried_validation = (ref.persona_id, turn) in retried
    link_corrections(signals)
    participants = {p.id for p in results if p.act}
    guarded = {
        pid
        for (pid, _), facts in annotations.items()
        if pid in participants and facts.get("scenario_guard")
    }
    if guarded:
        limits["SCENARIO_GUARD"] = len(guarded)
    review = UXReview(
        rev=REVIEW_REVISION,
        principles=REVIEW_PRINCIPLES,
        metrics=metrics,
        task_checks=dict(checks),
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
