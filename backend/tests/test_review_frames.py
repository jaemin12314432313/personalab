"""실제 과금 없이 문제별 장면과 인용, 행동 근거를 대조한다."""

import json
from types import SimpleNamespace

import pytest

from app.services import review_audit, review_guides, review_insights
from app.services import review_frames as frames
from tests.test_guide_scope import MISSING, issue_for
from tests.test_review_audit import fixture


def frame():
    return dict(
        id="B",
        viewport=dict(width=100, height=200),
        elements=[
            dict(text="휴대폰 번호", in_view=True, rect=dict(x=-2, y=10, width=62, height=200))
        ],
    )


def test_region_unique_visible_clipped_and_no_guess():
    screen = frame()
    assert frames.region(screen, "휴대폰 번호") == [0, 0.05, 0.6, 1]
    assert frames.region(screen, "다른 입력칸") is None
    screen["elements"] *= 2
    assert frames.region(screen, "휴대폰 번호") is None


def test_auditor_has_exact_image_once_for_two_observations(monkeypatch):
    review, signals = fixture()
    assert frames.targets(review.issues, signals) == [(1, 0)]
    monkeypatch.setattr(frames, "image_part", lambda data: {"image": data})

    def audit(system, contents, schema, validate, **kwargs):
        records = json.loads(contents[0])
        assert len(contents) == 3 and contents[-1] == {"image": "first"}
        for k, row in records.items():
            first, second = row["reactions"]
            assert first["frame"] == f"{k}/1" and "frame" not in second
            assert bool(first["element_box"]) == bool(first["observed_element"])
        return {
            k: dict(keep=[1, 2], earlier="", pending=[], pending_reason="", assessment_ok=False)
            for k in records
        }

    monkeypatch.setattr(review_audit, "call_llm", audit)
    review_audit.apply(
        review, signals, {(1, 0): (frame(), "first"), (2, 0): ({"id": "C"}, "wrong")}
    )
    assert review.audit_counts["pictured_issues"] == 2 and len(review.issues) == 2


@pytest.mark.parametrize("reason", ["missing", "different", "invalid"])
def test_only_retained_visual_evidence_counts(monkeypatch, reason):
    review, signals = fixture()
    review.issues = review.issues[:1]
    review.issues[0].kind = "readability"

    def verify(*args):
        return {
            "I1": dict(keep=[2], earlier="", pending=[], pending_reason="", assessment_ok=False)
        }

    monkeypatch.setattr(review_audit, "verify", verify)
    monkeypatch.setattr(frames, "image_part", lambda data: None if reason == "invalid" else "ok")
    photos = (
        {} if reason == "missing" else {(1 if reason == "different" else 2, 0): (frame(), "img")}
    )
    review_audit.apply(review, signals, photos)
    assert not review.issues and review.pending_checks[0].reason == "화면 상태 확인 필요"


@pytest.mark.parametrize(
    ("target", "valid"),
    [
        ("누락된 입력칸으로 초점을 이동해 주세요.", True),
        ("상단 오류 문구만 띄우지 말고, 비어 있는 입력칸으로 초점을 옮겨 주세요.", True),
        ("빠진 입력칸으로 초점을 옮기지 말고 광고 배너로 이동해 주세요.", False),
        ("첫 번째 오류가 발생한 항목에 포커스를 옮겨 주세요.", True),
        ("페이지 맨 아래의 광고 배너로 초점을 이동해 주세요.", False),
        ("제출 버튼으로 초점을 이동해 주세요.", False),
        ("누락된 입력칸으로 스크롤해 주세요.", False),
        ("누락된 입력칸으로 초점을 이동하지 마세요.", False),
        ("첫 오류 항목으로 스크롤하고 광고 배너로 초점을 옮겨 주세요.", False),
    ],
)
def test_focus_requires_both_action_and_correct_destination(target, valid):
    ref = review_guides.search("", "제출", MISSING, 1)[0]
    assert ref.id == "KRDS-0662"
    assert review_guides.applies(issue_for(MISSING, [target]), ref, proposal=True) == valid


def test_inline_error_requires_field_and_correction_in_the_same_step():
    doc = next(d for d in review_guides.search("", "등록", MISSING, 4) if d.id == "SEED-0085")
    good = issue_for(MISSING, ["빠진 입력칸 바로 아래에 오류와 수정 방법을 표시한다."])
    assert review_guides.applies(good, doc, proposal=True)
    for step in ("제출 버튼 옆에 오류 메시지를 표시한다.", "입력칸 옆에 광고 문구를 표시한다."):
        assert not review_guides.applies(issue_for(MISSING, [step]), doc, proposal=True)


def test_group_action_is_not_an_opinion_and_no_double_count():
    review, signals = fixture()
    issue = review.issues[0]
    review.issues = [issue]
    issue.exposed = 6
    people = [
        SimpleNamespace(id=i, attributes_json={"profile": {"age": 25 if i < 4 else 62}})
        for i in range(1, 7)
    ]
    results = [SimpleNamespace(id=i, act=SimpleNamespace(path=["B"])) for i in range(1, 7)]
    one = signals["P1T1"]
    one.validation_after = True
    one_again = signals["P1T1N2"]
    one_again.validation_after = True
    other = signals["P2T1"]
    other.ref.persona_id = 4
    other.validation_after = True
    (summary,) = review_insights.segments(review, people, results, signals)
    assert "20대 2/3명" in summary.evidence and "60대 이상 0/3명" in summary.evidence
    assert "입력 경고 인원 20대 1/3명 · 60대 이상 1/3명" in summary.evidence


def test_same_profile_comparison_needs_unique_matching_cards():
    before, _ = fixture()
    after = before.model_copy(deep=True)

    def person(i, identity):
        return SimpleNamespace(id=i, attributes_json={"identity": identity})

    old = [person(1, "first"), person(2, "second")]
    new = [person(3, "second"), person(4, "first")]
    for issue in after.issues:
        issue.evidence[0].persona_id = 4
        issue.evidence[1].persona_id = 3
    compare = review_insights.repeated_reactions
    assert "다시 언급한 문제 2건" in compare(before, after, old, new)
    assert not compare(before, after, old, [new[0]])
    assert not compare(before, after, old, [new[0], new[0]])
