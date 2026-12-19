"""행동-반응-인용 간 근거 연결을 외부 호출 없이 재현한다."""

import json
from collections import Counter

import pytest

from app.services import browser, review_audit, review_guides, review_signals, ux_review
from app.services.llm import LLMError
from tests.test_ux_review import SCREENS, diagnosis, result


def response(note, element="휴대폰 번호", severity="moderate"):
    return {
        "dimension": "신뢰",
        "polarity": "issue",
        "severity": severity,
        "note": note,
        "element": element,
    }


def fixture():
    people = []
    for pid in (1, 2):
        people.append(
            result(
                pid,
                [
                    {
                        "screen": "B",
                        "action": "fill",
                        "target": "휴대폰 번호",
                        "observations": [
                            response("왜 번호를 입력해야 하는지 모르겠어요."),
                            response("다음 단계에 어떤 화면이 나올지 모르겠어요.", ""),
                            {"dimension": "시각", "polarity": "good", "note": "잘 보여요."},
                        ],
                    }
                ],
            )
        )
    review, signals = review_signals.collect(people, SCREENS)
    base = diagnosis(evidence=["P1T1", "P2T1"])
    second = diagnosis(
        title="진행 단계 안내 누락", element="", kind="navigation", evidence=["P1T1N2", "P2T1N2"]
    )
    for data in (base, second):
        assert ux_review.validate(data, signals) is None
    drafts = [ux_review.Draft.model_validate(d["issues"][0]) for d in (base, second)]
    ux_review.assemble(review, signals, drafts)
    return review, signals


def test_separate_reactions_and_element_anchoring():
    review, signals = fixture()
    (batch,) = ux_review.batches(signals)
    assert set(batch) == {"P1T1", "P1T1N2", "P2T1", "P2T1N2"}
    assert ux_review.validate(diagnosis(evidence=["P1T1N2"]), signals)
    assert ux_review.validate(diagnosis(evidence=["P1T1", "P1T1N3"]), signals)
    assert ux_review.validate(diagnosis(evidence=["P1T1"], element=""), signals)
    assert review.metrics.fills == 2
    assert len(review.issues) == 2
    for issue in review.issues:
        assert issue.affected == 2 and issue.priority == "우선 수정"
        assert all("잘 보여요" not in e.note for e in issue.evidence)
        assert len({e.observation_index for e in issue.evidence}) == 1


def test_audit_removes_only_existing_refs_then_recounts_people(monkeypatch):
    review, signals = fixture()

    def check(system, content, schema, validate, **kwargs):
        assert "original_row" not in content[0] and "person_id" not in content[0]
        assert len(json.loads(content[0])) == 2
        reason = "대상이나 현상이 다름"
        one = dict(number=1, reason=reason)
        two = dict(number=2, reason=reason)
        row = dict(
            keep=[1], earlier="", pending=[], pending_reason="", assessment_ok=False, excluded=[two]
        )
        answer = {"I1": row, "I2": dict(row, keep=[], excluded=[one, two])}
        assert validate(answer) is None
        assert validate({**answer, "I1": dict(row, keep=[1, 1])})
        assert validate({**answer, "I2": dict(row, keep=[])})
        assert validate({**answer, "I1": dict(row, excluded=[dict(two, reason="기타")])})
        assert validate({"I1": row})
        assert validate({**answer, "I2": dict(row, keep=[3])})
        assert validate({**answer, "I1": dict(row, earlier="I2")})
        return answer

    monkeypatch.setattr(review_audit, "call_llm", check)
    review_audit.apply(review, signals)
    (issue,) = review.issues
    assert issue.affected == len(issue.evidence) == 1
    assert issue.exposed == 2 and issue.priority == "개선 권장"
    assert review.audit_counts["excluded"] == 1
    assert review.audit_counts["eligible_observations"] == 4
    assert review.audit_counts["confirmed_observations"] == 1
    assert review.audit_counts["omitted_observations"] == 3
    assert set(review.audit_omissions.values()) == {"대상이나 현상이 다름"}


def test_merge_cannot_move_evidence_across_pages():
    review, signals = fixture()
    one, two = review.issues
    items = {"I1": one, "I2": two}
    row = dict(keep=[1, 2], earlier="", pending=[], pending_reason="", assessment_ok=False)
    answer = {"I1": row, "I2": dict(row, earlier="I1")}
    (merged,) = review_audit.select(items, answer, signals, Counter())
    assert len(merged.evidence) == 4 and merged.affected == 2
    two.page = "other"
    with pytest.raises(LLMError):
        review_audit.select(items, answer, signals, Counter())


def test_audit_failure_does_not_erase_behavior(monkeypatch):
    review, signals = fixture()
    monkeypatch.setattr(review_audit, "verify", lambda *_: (_ for _ in ()).throw(LLMError()))
    review_audit.apply(review, signals)
    assert review.audit == "failed" and not review.issues
    assert len(review.pending_checks) == 2
    assert all(len(p.evidence) == 2 for p in review.pending_checks)


def test_same_url_map_and_auth_are_separate_even_with_identical_title():
    base = dict(
        id="first",
        label="Service",
        url="/app",
        description="로그인",
        elements=[{"kind": "input", "type": "password"}],
    )
    signup = dict(base, description="회원가입", elements=2 * base["elements"])
    layer = dict(base, elements=[{"map_surface": True, "in_view": True}])
    assert len({review_signals.page_key(s) for s in [base, signup, layer]}) == 3
    assert review_signals.page_key(base) == review_signals.page_key(dict(base, scroll=800))


def test_silent_actions_and_agent_limits_do_not_become_findings():
    silent = {"screen": "B", "action": "click", "target": "휴대폰 번호", "reason": "선택"}
    limited = {
        "screen": "B",
        "action": "scroll",
        "observations": [response("실행기 조작 제한이 걸렸어요.", "")],
    }
    review, signals = review_signals.collect([result(1, [silent, limited], "MAX_TURNS")], SCREENS)
    assert review.limitations == {"MAX_TURNS": 1}
    assert review.excluded_observations == ["1:2:0"]
    assert review.metrics.friction_people == 0
    assert not review.metrics.abandoned
    assert list(ux_review.batches(signals)) == []


def test_guide_presence_is_independent_of_priority_and_does_not_invent_a_problem():
    review, _ = fixture()
    issue = review.issues[0]
    before = (issue.affected, issue.priority, issue.evidence)
    doc = type("Quote", (), {"excerpt": "제출을 되돌릴 수 없으면 확정 단계를 포함한다."})
    issue.guideline = doc
    issue.guideline_note = "지원되지 않은 설명"
    review_audit.filter_guides(review)
    assert not issue.guideline and not issue.guideline_note
    assert before == (issue.affected, issue.priority, issue.evidence)


def test_context_checks_collection_vs_disclosure():
    review, _ = fixture()
    issue = review.issues[0]
    doc = type("Quote", (), {"excerpt": "개인 식별 정보를 입력할 때 필요한 이유를 설명한다."})
    issue.title = "전화번호 수집 이유"
    assert review_guides.applies(issue, doc)
    issue.title = "입력한 전화번호가 다른 사용자에게 노출됨"
    assert not review_guides.applies(issue, doc)


def test_action_and_observed_element_can_differ(monkeypatch):
    seen = {}

    def fake(system, content, schema, check, **kwargs):
        obs = response("입력 이유가 안 보여요")
        del obs["element"]
        obs["element_id"] = "invisible"
        out = dict(action="click", target="next", observations=[obs])
        assert check(out)
        obs["element_id"] = "phone"
        assert check(out) is None
        seen.update(json.loads(content[0]))
        return out

    monkeypatch.setattr(browser, "call_llm", fake)
    monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
    screen = {
        "id": "a",
        "elements": [
            {"id": "phone", "kind": "input", "in_view": True, "text": "휴대폰 번호"},
            {"id": "next", "kind": "button", "in_view": True, "text": "다음"},
        ],
    }
    out = browser.decide_browser({"card_text": "개인정보 입력을 망설인다"}, "가입", screen, "", [])
    assert out["target"] == "next" and out["observations"][0]["element"] == "휴대폰 번호"
    assert "guides" not in seen
