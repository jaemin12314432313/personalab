"""새 모델 호출 없이 누락 복구, 변경 범위와 화면 간 연결을 검사한다."""

from types import SimpleNamespace

import pytest

from app.schemas.report import ReviewFix
from app.services import evidence_rules, guide_scope, review_audit, review_overlap, ux_review
from tests.test_guide_scope import query
from tests.test_review_audit import fixture


def test_locked_field_requires_matching_negative_observation_and_independent_review():
    review, signals = fixture()
    event = signals["P1T1N2"]
    event.locked_fields = ({"label": "표시 이름", "state": "disabled"},)
    drafts = []
    for note in (
        "계정 번호를 못 고치겠어요.",
        "표시 이름은 잘 보여요. 주소를 못 고치겠어요.",
        "표시 이름은 회색이에요.",
    ):
        event.observation[0]["note"] = note
        ux_review.recover_edit_candidates(drafts, signals)
        assert not drafts
    event.observation[0]["note"] = "표시 이름이 회색이라 바로 못 고치겠어요."
    for _ in range(2):
        ux_review.recover_edit_candidates(drafts, signals)
    assert len(drafts) == 1
    assert drafts[0].evidence == ["P1T1N2"]
    assert drafts[0].kind == "control"
    assert not drafts[0].source_id
    assert "색상 구분" not in guide_scope.intents(event.observation[0]["note"])
    assert len(review.issues) == 2


def test_unassigned_never_reopens_an_explicit_exclusion_or_counts_twice():
    review, signals = fixture()
    review.issues = []
    review_audit.record_coverage(review, signals, {"P1T1": "대상이나 현상이 다름"})
    for _ in range(2):
        review_audit.retain_unassigned(review, signals)
    assert review.audit_omissions == {"P1T1": "대상이나 현상이 다름"}
    assert len(review.pending_checks) == 3
    assert not review.issues
    assert review.audit_counts["pending_observations"] == 3
    assert review.audit_counts["recovered_to_pending"] == 3
    assert review.audit_counts["excluded_observations"] == 1
    assert review.audit_counts["eligible_observations"] == 4


@pytest.mark.parametrize(
    ("extra", "blocked"),
    [
        ("", False),
        ("저장된 상품명에서 반복 단어를 삭제해 주세요.", True),
        ("중복 경고를 숨겨 주세요.", True),
        ("원문을 그대로 유지하지 마세요.", True),
    ],
)
def test_only_presentation_can_omit_the_added_prefix(extra, blocked):
    fix = ReviewFix(
        change="상세 화면의 중복 제거",
        steps=["표시할 때만 접두어를 추가하지 마세요.", "저장값은 그대로 유지하세요.", extra],
        retest="상세 화면과 저장값을 대조한다.",
    )
    assert evidence_rules.risky_suggestion(fix, []) is blocked
    fix.steps.pop(1)
    assert evidence_rules.risky_suggestion(fix, [])


def test_only_matching_label_change_is_covered():
    target = "[버튼] 예약 완료"
    note = "‘예약 완료’라고 쓰여 있어서 이미 끝난 줄 알았어요."
    doc = next(d for d in query(note, target) if d.id == "KRDS-0333")
    step = "버튼 문구 ‘예약 완료’를 ‘예약하기’로 바꾸고 체크 표시는 제거해 주세요."
    assert guide_scope.verified(doc, note, target, [step])
    assert guide_scope.button_rename(step, target) == "버튼 이름 · ‘예약 완료’ → ‘예약하기’"
    assert not guide_scope.verified(doc, note, target, [step.replace("예약 완료", "구매 완료")])
    assert not guide_scope.verified(doc, note, target, [step.replace("바꾸고", "바꾸지 말고")])
    assert not guide_scope.verified(doc, note, target, [step, "버튼 문구를 숨겨 주세요."])


def test_collection_policy_check_does_not_explain_the_purpose_to_the_user():
    note = "휴대폰 번호를 왜 입력해야 하는지 모르겠어요."
    target = "휴대폰 번호"
    doc = next(d for d in query(note, target) if d.id == "KRDS-0581")
    assert not guide_scope.verified(doc, note, target, ["번호 수집이 필요한지 확인해 주세요."])
    assert guide_scope.verified(doc, note, target, ["번호를 수집하는 목적을 안내해 주세요."])


def test_current_map_position_does_not_predict_a_next_page():
    note = "빈 지도에서 어디를 눌러야 위치를 고를 수 있는지 모르겠어요."
    assert "경로 예고" not in guide_scope.intents(note)
    assert not any(d.id == "TOSS-0282" for d in query(note, "위치 선택"))


def test_same_price_question_across_pages_keeps_both_observations():
    def issue(key, page, person=1, weight=1):
        ref = SimpleNamespace(persona_id=person, note=f"5개입과 {weight}kg 중 어느 가격 기준이죠?")
        return SimpleNamespace(
            key=key, title="가격 단위 혼동", page=page, evidence=[ref], related_context=""
        )

    first = issue("A", "등록")
    others = [issue("B", "상세", person=2), issue("C", "상세", weight=2), issue("D", "등록")]
    for other in others:
        review_overlap.link_price_basis([first, other])
        assert not first.related_context and not other.related_context
    second = issue("E", "상세")
    review_overlap.link_price_basis([first, second])
    assert first.related_context == second.related_context
    assert "2개 화면" in first.related_context
    assert first.key != second.key and first.evidence[0] is not second.evidence[0]
