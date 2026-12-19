"""정상 행동과 실제 장애를 나누고, 검토 후 우선순위를 행동 기록과 대조한다."""

from types import SimpleNamespace

import pytest

from app.services import (
    evidence_rules,
    journey_review,
    review_audit,
    review_guides,
    review_signals,
    ux_review,
)
from tests.test_journey_review import SCREENS as PATH_SCREENS
from tests.test_journey_review import people, response
from tests.test_review_audit import fixture
from tests.test_ux_review import SCREENS, result


@pytest.mark.parametrize(
    "note",
    [
        "휴대폰 번호가 비어 있어 입력해야 한다.",
        "아직 미선택이라 하나 골라야 할 것 같다.",
        "예시가 보여서 내 번호를 넣어야 한다.",
        "이 기기에서 카메라를 쓸 수 없어 사진을 불러왔다.",
        "휴대폰 번호 칸이 비어 있어서 다음 단계로 못 넘어가게 보인다.",
        "휴대폰 번호 칸이 비어 있어서 다음 단계로 가려면 먼저 채워야 한다.",
        "바로 촬영은 못 해서 사진 불러오기로 가야 한다.",
    ],
)
def test_normal_action_is_not_a_problem(note):
    assert evidence_rules.ungrounded(note)
    r, _ = review_signals.collect([result(1, [click(note=note)])], SCREENS)
    assert r.metrics.friction_people == 0


@pytest.mark.parametrize(
    "note",
    [
        "휴대폰 번호가 비어 있어 입력해야 하는데 입력한 번호가 사라졌다.",
        "예시를 내 번호로 착각해서 다시 입력해야 한다.",
        "예시가 있는데 내 번호를 어디에 넣어야 할지 애매했다.",
        "빈칸이 두 개라 어디부터 채워야 할지 고민했다.",
        "번호를 이미 넣었는데 칸이 비어 있어서 다음 단계로 못 넘어간다.",
        "번호 칸이 비어 있어서 가입을 못 하는데 설명이 없다.",
        "가입하기 전에 빈칸을 채워야 한다는데 버튼에 가려져 있다.",
        "카메라를 쓸 수 없는데 사진 불러오기 버튼을 찾지 못했다.",
        "기기 권한이 없어 막혔는데 다른 방법이 없다.",
    ],
)
def test_preserve_specific_obstacles(note):
    assert not evidence_rules.ungrounded(note)


def test_empty_list_is_not_proof_of_lost_product():
    issue = SimpleNamespace(title="저장 결과 불명확")
    signal = SimpleNamespace(submitted_before=False)
    assert "등록 시도 전" in evidence_rules.evidence_gap(
        issue, signal, "목록에 0개라 저장됐는지 모르겠다."
    )


def click(target="등록", page="B", note="필수 항목이 어디에 있는지 모르겠다.", alert=True):
    return {
        "action": "click",
        "screen": page,
        "to": "C",
        "target": target,
        "reason": "화면 알림 “필수 정보를 입력해 주세요”" if alert else "확인",
        "observations": [
            {"dimension": "시각", "polarity": "issue", "severity": "moderate", "note": note}
        ],
    }


def test_retries_require_same_person_page_and_button():
    _, signals = review_signals.collect(
        [
            result(1, [click(), click(page="C", alert=False)]),
            result(2, [click(), click(target="취소", alert=False)]),
            result(3, [click(), click(page="A", alert=False)]),
            result(4, [click()]),
        ],
        SCREENS,
    )
    assert ux_review.action_impact(signals["P1T1"]) == "경고 후 재시도"
    assert ux_review.action_impact(signals["P1T2"]) == "경고 후 재시도"
    for pid in (2, 3, 4):
        assert ux_review.action_impact(signals[f"P{pid}T1"]) == "입력 경고"


def test_priority_requires_two_people_with_matching_behavior():
    _, signals = review_signals.collect(
        [
            result(1, [click(), click(page="C", alert=False)]),
            result(2, [click(alert=False)]),
            result(3, [click(note="회색 글자가 희미해서 잘 안 보인다.")]),
            result(4, [click()]),
        ],
        SCREENS,
    )
    assert not ux_review.action_impact(signals["P3T1"])
    limited = {k: v for k, v in signals.items() if k != "P4T1"}
    assert ux_review.rank_issue(limited, "other", audited=True)[0] == "개선 권장"
    priority, basis = ux_review.rank_issue(signals, "other", audited=True)
    assert priority == "우선 수정"
    assert "이탈" not in basis
    assert "경고 후 재시도 1명" in basis and "입력 경고 1명" in basis
    assert "행동 영향 미확인 2명" in basis
    assert ux_review.rank_issue(signals, "unchecked", audited=True)[0] == "추가 검토"


def test_warning_only_is_not_a_retry_or_exit():
    _, signals = review_signals.collect([result(1, [click()]), result(2, [click()])], SCREENS)
    priority, basis = ux_review.rank_issue(signals, "error", audited=True)
    assert priority == "개선 권장"
    assert basis == "불편 언급 2명 · 입력 경고 2명"


def test_attachment_is_bound_to_the_person_action_and_observed_control():
    pick = click(target="사진 선택", note="기존 사진을 고르는 곳인지 헷갈려요.", alert=False)
    pick["observations"][0]["element"] = "사진 선택"
    next_click = {"screen": "C", "action": "click", "target": "사진 불러오기"}
    attached = {"test_photo_attached": True}
    _, signals = review_signals.collect(
        [result(pid, [pick, next_click]) for pid in range(1, 5)],
        SCREENS,
        {(1, 1): attached, (2, 2): attached, (3, 1): {**attached, "status": "failed"}},
    )
    assert signals["P1T1"].context()["impact"] == "다음 행동에서 사진 첨부"
    assert signals["P1T1"].prompt("P1T1")["impact"] == "다음 행동에서 사진 첨부"
    assert ux_review.rank_issue(signals, "label", audited=True) == (
        "개선 권장",
        "불편 언급 4명 · 다음 행동에서 사진 첨부 1명 · 행동 영향 미확인 3명",
    )
    signals["P1T1"].ref.element = "다른 버튼"
    assert not ux_review.action_impact(signals["P1T1"])


def test_only_recovery_can_reduce_valid_duplicate_reactions(monkeypatch):
    _, signals = review_signals.collect(people(), PATH_SCREENS)
    (batch,) = journey_review.batches(signals)
    monkeypatch.setattr(review_guides, "for_evaluation", lambda _: ({}, {}))

    def answer(system, content, schema, check, **kwargs):
        links = response()["links"] + response(later="P1T2")["links"]
        assert check({"links": links + response(later="P2T3")["links"]})
        assert not check({"links": links})
        return {"links": links}

    monkeypatch.setattr(journey_review, "call_llm", answer)
    (finding,) = journey_review.evaluate("탐색", batch, signals, recovery=True)
    assert finding.later_turn == 3


def test_sibling_choices_do_not_belong_to_target():
    controls = [
        dict(kind="select", text="구분", options=[dict(text="국내산"), dict(text="수입산")]),
        dict(kind="select", text="지역", options=[dict(text="청송"), dict(text="영주")]),
    ]
    opts, other = review_signals.choice_groups(controls, "지역")
    assert opts == ("청송", "영주") and set(other) == {"국내산", "수입산"}
    review, signals = fixture()
    issue = review.issues[0]
    sig = signals[review_signals.signal_id(issue.evidence[0])]
    sig.field_choices, sig.other_choices = opts, other
    issue.evidence[0].element = sig.ref.element = issue.element = "지역"
    fix = SimpleNamespace(change="예시 표시", steps=["'국내산/수입산 중 선택'을 표시"])
    assert review_audit.conflicting_proposal(issue, fix, signals)
    fix.steps = ["'청송/영주 중 선택'을 표시"]
    assert not review_audit.conflicting_proposal(issue, fix, signals)
    assert "영주" not in str(sig.context())


def test_first_map_view_is_not_evidence_of_failed_search():
    issue = SimpleNamespace(title="지도 검색 결과 없음")
    assert evidence_rules.evidence_gap(
        issue, SimpleNamespace(first_map_view=True), "위치를 못 찾겠다."
    )


def test_already_visible_instruction_is_not_new_text():
    review, signals = fixture()
    issue = review.issues[0]
    signals[review_signals.signal_id(issue.evidence[0])].guidance = ("입력해 주세요.",)
    fix = SimpleNamespace(change="안내 표시", steps=["‘입력해 주세요.’를 바로 노출해 주세요."])
    assert review_audit.conflicting_proposal(issue, fix, signals)
    fix.steps = ["‘입력해 주세요.’의 글자 크기를 키워 강조해 주세요."]
    assert not review_audit.conflicting_proposal(issue, fix, signals)


def test_shared_warning_requires_matching_page_and_warning():
    review, signals = fixture()
    issue = review.issues[0]
    issue.title = "등록 전 안내 불명확"
    for ref in issue.evidence:
        ref.note = "경고가 떠서 등록이 가능한지 헷갈린다."
        signals[review_signals.signal_id(ref)].guidance = (
            "지금 등록할 수 없습니다.",
            "정보를 확인한 후 이용해 주세요.",
        )
    a = issue.model_copy(deep=True)
    b = issue.model_copy(deep=True, update={"title": "등록 불가 안내 혼선"})
    stats = {"merged": 0}
    assert len(review_audit.consolidate_warnings([a, b], signals, stats)) == 1
    assert stats["merged"] == 1 and a.affected == 2
    b.page = "different"
    assert len(review_audit.consolidate_warnings([a, b], signals, stats)) == 2
