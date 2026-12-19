"""검토 누락, 화면 귀속, 재시도와 근거 연결의 경계를 검사한다."""

from copy import deepcopy
from unittest.mock import AsyncMock

import pytest

from app.repositories import workflow
from app.services import review_audit, review_guides, review_signals
from tests.test_guide_alignment import case
from tests.test_review_audit import fixture
from tests.test_ux_review import data


async def test_locked_fields_survive_screen_projection_to_evaluator():
    locked = [{"label": "표시 이름", "state": "disabled"}]
    session = AsyncMock()
    session.execute.return_value = [
        ({"id": "B", "locked_fields": locked, "elements": [], "unrelated": True},),
        ({"id": "C", "elements": []},),
    ]
    screens = {s["id"]: s for s in await workflow.observed_screens_meta(session, 1)}
    assert "unrelated" not in screens["B"] and "locked_fields" not in screens["C"]
    _, signals = review_signals.collect(data(), screens)
    for code, signal in signals.items():
        if signal.ref.screen == "B":
            assert list(signal.prompt(code)["locked_fields"]) == locked
            assert list(signal.context()["locked_fields"]) == locked
    assert any(s.ref.screen == "B" for s in signals.values())


def test_audit_decisions_must_partition_observations():
    review, _ = fixture()
    t = review.issues[0]
    row = dict(keep=[1], pending=[], pending_reason="", assessment_ok=False, earlier="")
    items = {"I1": t}
    assert review_audit.validate({"I1": row}, items, complete=True)
    row["excluded"] = [{"number": 2, "reason": "다른 진단에 배정"}]
    assert review_audit.validate({"I1": row}, items, complete=True)
    assert not review_audit.validate(
        {"I1": row, "I2": dict(row, keep=[1, 2], excluded=[])}, {**items, "I2": t}, complete=True
    )
    row["excluded"] = [{"number": 1, "reason": "대상이나 현상이 다름"}]
    assert review_audit.validate({"I1": row}, items, complete=True)


def test_visual_claim_needs_own_frame_and_remaining_signals_are_accounted(monkeypatch):
    review, signals = fixture()
    review.issues = review.issues[:1]
    review.issues[0].kind = "readability"
    monkeypatch.setattr(review_audit.review_frames, "attachments", lambda *_: ([], {("I1", 1): {}}))

    def verify(*args):
        return {
            "I1": dict(
                keep=[1, 2],
                excluded=[],
                pending=[],
                pending_reason="",
                earlier="",
                assessment_ok=False,
            )
        }

    monkeypatch.setattr(review_audit, "verify", verify)
    review_audit.apply(review, signals, {})
    assert review.issues[0].affected == 1
    assert review.pending_checks[0].evidence[0].persona_id == 2
    assert review.pending_checks[0].reason == "화면 상태 확인 필요"
    assert set(review.audit_omissions.values()) == {"진단 후보에 미배정"}
    assert review.audit_counts["eligible_observations"] == 4
    assert review.audit_counts["pending_observations"] == 1
    assert review.audit_counts["confirmed_observations"] == 1
    assert review.audit_counts["omitted_observations"] == 2


def attempt():
    _, signals = fixture()
    out = {}
    for n, (action, target) in enumerate(
        [
            ("click", "신청"),
            ("scroll", "위로"),
            ("fill", "주소"),
            ("scroll", "아래로"),
            ("click", "신청"),
            ("click", "내 신청 내역"),
        ],
        1,
    ):
        s = deepcopy(signals["P1T1"])
        s.ref = s.ref.model_copy(update=dict(turn=n, action=action, target=target, element=target))
        s.controls = [target]
        s.validation_after = n == 1
        s.previous_validation = "필수 정보 누락" if n == 2 else ""
        s.saved_before = n == 6
        out[n] = s
    return out


def test_followup_spans_scroll_without_copying_input_values():
    events = attempt()
    review_signals.link_corrections(events)
    expected = dict(warning_turn=1, edit_turn=3, field="주소", retry_turn=5, saved_turn=6)
    for n in (1, 2, 3):
        assert events[n].context()["correction"] == expected
        assert events[n].prompt("A")["correction"] == expected
    assert "correction" not in events[6].context()


@pytest.mark.parametrize(
    "change", ["person", "gap", "two", "page", "button", "saved", "blocked", "repeat"]
)
def test_ambiguous_or_cross_person_recovery_is_not_evidence(change):
    events = attempt()
    if change == "person":
        events[3].ref.persona_id = 2
    if change == "gap":
        del events[2]
    if change == "two":
        events[4].ref.action = "fill"
    if change == "page":
        events[3].page = "other"
    if change == "button":
        events[5].ref.target = "취소"
    if change == "saved":
        events[6].saved_before = False
    if change == "blocked":
        events[4].guarded = True
    if change == "repeat":
        events[5].validation_after = True
    review_signals.link_corrections(events)
    assert not any(e.correction for e in events.values())


def test_late_evidence_reaches_guide_query_with_fixed_budget():
    issue, signals = case("주소 입력이 어렵다.", "입력 필드")
    for i in range(2, review_guides.REVIEW_GUIDE_CONTEXTS + 2):
        ref = issue.evidence[0].model_copy(update={"persona_id": i, "note": f"어렵다 {i}"})
        issue.evidence.append(ref)
        signals[review_signals.signal_id(ref)] = deepcopy(signals["P1T3"])
    ref.note = "별표가 없어서 주소도 입력해야 하는지 모르겠어요."
    evidence, choices = review_guides.for_improvement(issue, signals, with_plan=True)
    assert len(evidence) == review_guides.REVIEW_GUIDE_CONTEXTS
    assert "KRDS-0670" in choices
    assert [evidence[n - 1]["note"] for n in choices["KRDS-0670"][2]] == [ref.note]


def test_recheck_for_independently_reported_problem():
    review, signals = fixture()
    issue = review.issues[0]
    issue.fix_status = "withheld"
    issue.priority = "개선 권장"
    assert not review_audit.needs_recheck(issue, signals)
    issue.evidence[1].note = "휴대폰 번호는 어디에 쓰는지 알기 어렵다."
    assert review_audit.needs_recheck(issue, signals)
    issue.exposed += 1
    assert not review_audit.needs_recheck(issue, signals)


def test_ranking_cannot_assign_a_different_persons_scope(monkeypatch):
    _, signals = fixture()
    doc = review_guides.search("", "휴대폰 번호", "왜 번호를 입력해야 하는지 모르겠어요.", 1)[0]
    monkeypatch.setattr(review_guides, "search", lambda *args: [doc])
    _, allowed = review_guides.for_evaluation(signals)
    assert allowed == {"P1T1": {doc.id}, "P2T1": {doc.id}}
