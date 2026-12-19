"""관찰 보완부터 검토와 출처 선택까지, 외부 요청 없이 검사한다."""

import pytest

from app.services import (
    guide_alignment,
    guide_scope,
    review_audit,
    review_frames,
    review_guides,
    review_overlap,
    review_signals,
    ux_review,
)
from tests.test_review_audit import response
from tests.test_ux_review import SCREENS, diagnosis, result


def example():
    def event(note):
        return dict(screen="B", action="fill", target="휴대폰 번호", observations=[response(note)])

    first = event("왜 번호를 입력해야 하는지 모르겠어요.")
    second = event("번호를 왜 수집하는지 알 수 없어요.")
    unrelated = event("번호를 어떻게 입력할지 모르겠어요.")
    people = [result(1, [first]), result(2, [second, second]), result(3, [unrelated])]
    review, signals = review_signals.collect(people, SCREENS)
    draft = diagnosis(evidence=["P1T1"])["issues"][0]
    ux_review.assemble(review, signals, [ux_review.Draft.model_validate(draft)])
    return review, signals


def test_related_generated_output_stays_with_the_same_person_and_screen():
    review, signals = example()
    base = review.issues[0]
    signals["P2T1"].text = "‘서울 도서관’ AI 분석 완료"
    one = signals["P2T1"].ref.model_copy(
        update={
            "note": "‘서울 도서관’이라는 장소를 사진에서 어떻게 알았는지 모르겠다.",
        }
    )
    two = signals["P2T2"].ref.model_copy(
        update={
            "note": "확인 안 된 ‘서울 도서관’ 값을 어디서 고치는지 모르겠다.",
        }
    )
    issues = [
        base.model_copy(update={"key": key, "kind": kind, "evidence": [e]})
        for key, kind, e in [("a", "trust", one), ("b", "control", two)]
    ]
    review_overlap.link_generated_results(issues, signals)
    assert all("2건" in issue.related_context for issue in issues)
    assert one.generated_at == two.generated_at == 1
    assert one.note.startswith("‘서울 도서관’")
    assert [d.id for d in review_guides.for_improvement(issues[0], signals)[1]] == ["PAIR-TRUST"]
    assert [d.id for d in review_guides.for_improvement(issues[1], signals)[1]] == ["HAX-G09"]
    signals["P2T2"].page = "another"
    review_overlap.link_generated_results(issues, signals)
    assert not any(issue.related_context for issue in issues)
    assert two.generated_at is None
    signals["P2T2"].page = signals["P2T1"].page
    two.persona_id, two.turn = 1, 1
    review_overlap.link_generated_results(issues, signals)
    assert two.generated_at is None and not issues[1].related_context
    two.persona_id, two.turn = 2, 2
    signals["P2T1"].text = "‘다른 도서관’ AI 분석 완료"
    review_overlap.link_generated_results(issues, signals)
    assert not any(issue.related_context for issue in issues)
    assert not review_guides.for_improvement(issues[1], signals)[1]


def test_restore_before_audit_but_count_only_approved_people(monkeypatch):
    review, signals = example()
    rows = review_audit.prepare(review, signals)
    assert len(rows[0].evidence) == 3
    assert len(review_audit.prepare(review, signals)[0].evidence) == 3
    assert rows[0].affected == 1
    assert review_frames.targets(rows, signals) == [(1, 0)]

    def verify(*args):
        return {
            "I1": dict(
                keep=[1, 2, 3], pending=[], pending_reason="", earlier="", assessment_ok=False
            )
        }

    monkeypatch.setattr(review_audit, "verify", verify)
    review_audit.apply(review, signals)
    assert review.issues[0].affected == 2
    assert review.audit_counts["additional_candidates"] == 2


def test_hold_one_person_without_losing_their_words(monkeypatch):
    review, signals = example()

    def verify(*args):
        return {
            "I1": dict(
                keep=[1],
                pending=[2],
                pending_reason="원인 구분 필요",
                earlier="",
                assessment_ok=False,
            )
        }

    monkeypatch.setattr(review_audit, "verify", verify)
    review_audit.apply(review, signals)
    assert review.issues[0].affected == 1
    assert [r.persona_id for r in review.pending_checks[0].evidence] == [2]
    assert review.audit_counts["removed_refs"] == 2


def test_exclude_ambiguous_ineligible_hidden_or_different_page():
    review, signals = example()
    signals["P2T1"].page = "other"
    signals["P2T2"].flag = "limited"
    assert len(review_audit.prepare(review, signals)[0].evidence) == 1
    review, signals = example()
    signals["P2T1"].controls = []
    signals["P2T2"].observation[0]["polarity"] = "good"
    assert len(review_audit.prepare(review, signals)[0].evidence) == 1
    review, signals = example()
    review.issues.append(review.issues[0].model_copy(deep=True))
    assert all(len(i.evidence) == 1 for i in review_audit.prepare(review, signals))


def test_duplicate_title_requires_matching_content_and_observed_cause():
    _, signals = example()
    event = signals["P1T1"]
    event.ref.element = ""
    first = set(review_overlap.anchors(event, "제목에 ‘여름 여름’이 두 번 나와요."))
    assert first and first == set(review_overlap.anchors(event, "이름에 ‘여름’이 중복돼요."))
    assert first.isdisjoint(review_overlap.anchors(event, "이름에 ‘가을’이 중복돼요."))
    assert first.isdisjoint(review_overlap.anchors(event, "‘여름’ 버튼을 두 번 눌렀어요."))
    assert not list(review_overlap.topics("목록에서 이름이 잘려요."))
    assert list(review_overlap.topics("목록에서 수량이 잘려요."))


@pytest.mark.parametrize(
    ("note", "element", "expected", "step"),
    [
        (
            "별표가 없어서 이 칸도 입력해야 하는지 모르겠어요.",
            "주소",
            "KRDS-0670",
            "주소 라벨 옆에 필수 표시를 붙여 주세요.",
        ),
        (
            "회색으로 적힌 이름이 이미 입력된 줄 알았어요.",
            "이름",
            "KRDS-0609",
            "예시 이름을 입력칸 아래로 옮겨 주세요.",
        ),
        (
            "저장하는 건지 바로 전송하는 건지 헷갈려요.",
            "보내기",
            "KRDS-0333",
            "버튼 이름을 ‘저장하기’로 표시해요.",
        ),
        (
            "안내와 메뉴가 같은 곳인지 모르겠어요.",
            "내역",
            "KRDS-0318",
            "링크 이름을 ‘예약 내역’으로 바꿔 주세요.",
        ),
    ],
)
def test_source_must_support_the_step(note, element, expected, step):
    choices = review_guides.search("", element, note, 4)
    doc = next(d for d in choices if d.id == expected)
    assert guide_scope.verified(doc, note, element, [step])
    assert not guide_scope.verified(doc, note, element, ["배경을 흰색으로 바꿔 주세요."])
    assert not guide_scope.verified(doc, note, element, ["버튼과 링크의 색을 파란색으로 바꿔요."])


def test_no_false_connections():
    assert not review_guides.search("", "카드", "목록에서 이름 끝이 잘려요.", 4)
    assert guide_alignment.ambiguous_requirement(
        ["라벨을 ‘주소 (필수)’ 또는 ‘주소 (선택 사항)’으로 바꿔요."]
    )
    assert not guide_alignment.ambiguous_requirement(["라벨에 필수 여부를 각각 표시해요."])
