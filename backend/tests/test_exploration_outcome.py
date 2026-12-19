"""실제 브라우저와 모의 모델로 정상 종료, 환경 제한, 두 단계 검증을 재현한다."""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.schemas.report import PersonaResultOut, ReviewFix
from app.services import browser, interview, report, review_audit, review_signals, runner
from app.services.exploration_outcome import VisitProgress, interruption
from app.services.llm import LLMError
from tests.test_browser_journey import click, pages, run
from tests.test_review_audit import fixture, response
from tests.test_ux_review import SCREENS, result


def test_progress_requires_distinct_navigation_and_no_pending_input():
    track = VisitProgress()

    def seen(name, action="click", **fields):
        return track.observe(
            {"id": name, "url": "/" + name, "elements": [], **fields}, [{"action": action}]
        )

    assert not seen("login", elements=[{"type": "password"}])
    assert not seen("home")
    assert not seen("home", "fill")
    assert not seen("list")
    assert not seen("home")
    assert not seen("list")
    assert not seen("item", visible_messages=["로딩 중"])
    assert not seen("list")
    assert seen("cart")
    assert not seen("cart", "scroll")
    assert not seen("cart", elements=[{"kind": "input", "filled": True}])
    assert not seen("cart", capture_ready=False)


def test_finish_is_a_separate_browser_choice(monkeypatch):
    accepted = dict(
        action="explored",
        target=None,
        reason="요금과 책 목록을 확인했다.",
        value=None,
        drop_reason=None,
        observations=[],
    )

    def model(system, contents, schema, check, **kwargs):
        opts = schema["properties"]["action"]["enum"]
        enabled = json.loads(contents[0])["current_screen"].get("can_finish_visit", False)
        assert ("explored" in opts) == enabled
        assert bool(check(accepted)) != enabled
        assert check(dict(accepted, reason=" "))
        assert check(dict(accepted, drop_reason="NAVIGATION_LOST"))
        return accepted if enabled else {}

    monkeypatch.setattr(browser, "call_llm", model)
    monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
    for enabled in [False, True]:
        browser.decide_browser(
            {"card_text": "가상"}, "탐색", {"elements": [], "can_finish_visit": enabled}, "", []
        )


async def test_site_finish_preserves_explanation_but_is_not_a_conversion_or_drop():
    def decide(_, task, screen, image, history):
        if len(history) < 2:
            assert not screen.get("can_finish_visit")
            return click(screen, "Next")
        assert screen.get("can_finish_visit")
        return {"action": "explored", "reason": "요금과 목록 확인. example@example.org"}

    saved = await run(
        pages('<a href="1.html">Next</a>', '<a href="2.html">Next</a>', "<h1>Plans</h1>"), decide
    )
    logs = [SimpleNamespace(**row, id=i) for i, (_, _, row) in enumerate(saved)]
    act = report.build_act(logs)
    assert len(act.events) == 2 and act.events[-1].to == act.end.screen
    assert act.end.result == "explored" and act.end.drop_reason is None
    assert "example.org" not in act.end.reason
    people = [PersonaResultOut(id=1, persona_id="P1", act=act)]
    review, _ = review_signals.collect(people, {s["id"]: s for s, _, _ in saved})
    m = review.metrics
    assert m.participants == m.explored == 1
    assert m.reached == m.abandoned == m.stopped == 0
    answer, refs = interview.records_answer({"logs": logs, "screens": []}, "왜 멈췄나요?")
    assert "요금과 목록 확인" in answer and refs[-1]["action"] == "explored"


async def test_tool_limit_does_not_become_user_abandonment():
    def decide(*args):
        return dict(
            action="abandon",
            drop_reason="NAVIGATION_LOST",
            reason="테스트 사진이 준비되지 않아서 첨부할 수 없다.",
        )

    saved = await run(pages("<input type=file>"), decide)
    act = report.build_act([SimpleNamespace(**saved[-1][-1])])
    assert act.end.result == "limited" and not act.end.drop_reason
    review, signals = review_signals.collect([PersonaResultOut(id=1, persona_id="P1", act=act)], {})
    assert review.metrics.limited == 1 and not review.metrics.abandoned
    assert not signals and not review.issues


def test_confirmed_network_message_and_independent_user_reaction():
    assert not interruption({}, "지도가 느려 위치를 고르기 힘들다.")
    assert not interruption({}, "네트워크 연결을 확인하고 싶다.")
    screen = dict(SCREENS["B"], description="네트워크 연결을 확인하세요.")
    notes = [
        response("네트워크 연결을 확인하라고 나왔다."),
        response("휴대폰 입력 예시가 안 보인다."),
    ]
    p = result(1, [dict(screen="B", action="click", observations=notes)])
    review, signals = review_signals.collect([p], {"B": screen})
    assert review.excluded_observations == ["1:1:0"]
    assert not signals["P1T1"].eligible and signals["P1T1N2"].eligible
    assert review.metrics.friction_people == 1


@pytest.mark.parametrize("stage", ["merge", "unverified", "reject", "bad_output"])
async def test_final_check_uses_only_audited_evidence(monkeypatch, stage):
    sample, signals = fixture()
    for obj, name, ret in [
        (runner.run_repo, "list_act_logs", []),
        (runner.workflow_repo, "annotations", {}),
        (runner.workflow_repo, "observed_screens_meta", list(SCREENS.values())),
        (runner.workflow_repo, "review_images", {}),
        (runner.workflow_repo, "audit_frames", {}),
    ]:
        monkeypatch.setattr(obj, name, AsyncMock(return_value=ret))
    monkeypatch.setattr(runner, "build_results", lambda *_: [])
    monkeypatch.setattr(runner.review_signals, "collect", lambda *_: (sample, signals))
    monkeypatch.setattr(runner.ux_review, "evaluate", lambda *_: [])
    monkeypatch.setattr(runner.ux_review, "assemble", lambda *_: None)
    monkeypatch.setattr(runner, "evaluate_paths", AsyncMock(return_value=False))
    calls = []

    def verify(*args):
        calls.append("audit")
        if stage == "unverified":
            raise LLMError("model unavailable")
        row = dict(keep=[1], earlier="", pending=[], pending_reason="", assessment_ok=False)
        return {"I1": row, "I2": dict(row, earlier="I1")}

    def improve(issues, _):
        calls.append("improve")
        assert len(issues) == 1 and len(issues[0].evidence) == 2
        assert issues[0].affected == 1
        return {
            issues[0].key: ReviewFix(
                change="전화번호 안내", steps=["예시 추가"], retest="형식 확인"
            )
        }

    def check(_, content, schema, validate, **kwargs):
        calls.append("check")
        assert set(json.loads(content[0])) == {"F1"}
        assert validate({"F2": "accept"}) and validate({"F1": "remove_source"})
        if stage == "bad_output":
            return {"F2": "accept"}
        return {"F1": "reject" if stage == "reject" else "accept"}

    monkeypatch.setattr(review_audit, "verify", verify)
    monkeypatch.setattr(review_audit, "call_llm", check)
    monkeypatch.setattr(runner.ux_improve, "improve", improve)
    r = await runner.review_run(
        None, SimpleNamespace(id=1), [], {}, "탐색", True, AsyncMock(return_value=False)
    )
    if stage == "unverified":
        assert calls == ["audit"] and not r.issues and r.improvement == "skipped"
        assert len(r.pending_checks) == 2
        assert all(i.reason == "근거 검증 미완료" for i in r.pending_checks)
    else:
        assert calls == ["audit", "improve", "check"]
        (issue,) = r.issues
        assert (
            issue.fix_status
            == {"merge": "accepted", "reject": "withheld", "bad_output": "unchecked"}[stage]
        )
        assert bool(issue.fix) == (stage == "merge")
        assert r.audit_counts["merged"] == 1


def test_gesture_evidence_survives_report_reconstruction():
    rows = [
        SimpleNamespace(
            turn=i, screen_id=f"S{i}", action=action, target=None, reason="확인", drop_reason=None
        )
        for i, action in enumerate(["hover", "drag", "long_press", "explored"])
    ]
    act = report.build_act(rows)
    assert act.path == ["S0", "S1", "S2", "S3"]
    assert [(e.action, e.to) for e in act.events] == [
        ("hover", "S1"),
        ("drag", "S2"),
        ("long_press", "S3"),
    ]
    assert act.end.result == "explored"
