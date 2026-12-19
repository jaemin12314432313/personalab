"""저장 전·후와 문서 인용을 구분하는 비과금 회귀 검사."""

import json
from collections import Counter

from app.schemas.report import ReviewFix
from app.services import browser, evidence_rules, review_audit, review_guides, runner
from app.services.review_signals import signal_id
from tests.test_review_audit import fixture


def test_provenance_follows_only_the_retained_observation():
    review, signals = fixture()
    issue = next(i for i in review.issues if "수집" in i.title)
    issue.guideline = review_guides.search(
        "", "휴대폰 번호", "왜 번호를 입력해야 하는지 모르겠어요.", 1
    )[0]
    issue.evidence[1].note = "입력 글자가 너무 작습니다."
    data, _ = review_audit.payload({"A": issue}, signals)
    record = json.loads(data[0])["A"]
    assert record["source"]["id"] == issue.guideline.id
    assert record["source"]["source"] and record["source"]["title"]
    assert record["compatible_reactions"] == [1]
    row = dict(keep=[1], earlier="", pending=[], pending_reason="", assessment_ok=False)
    checked = review_audit.select({"A": issue}, {"A": row}, signals, Counter())
    assert checked[0].guideline is None


def test_no_citation_for_deprioritizing_a_prerequisite():
    review, _ = fixture()
    issue = review.issues[0]
    note = "상품 등록 전에 점포 정보를 확인하라는 말이 있어 다음에 무엇을 먼저 해야 할지 헷갈렸다."
    issue.evidence[0].note = note
    issue.evidence = issue.evidence[:1]
    guide = review_guides.search("", "상품 등록", note, 1)[0]
    issue.fix = ReviewFix(
        change="사진 먼저",
        steps=["조건 안내를 보조 문구로 옮겨 사진을 먼저 보여 주세요."],
        retest="다시 등록",
    )
    assert not review_guides.applies(issue, guide, proposal=True)
    assert evidence_rules.risky_suggestion(issue.fix, [note])


def test_empty_field_does_not_imply_visibility_or_save_failure():
    review, signals = fixture()
    issue = review.issues[0]
    s = signals[signal_id(issue.evidence[0])]
    issue.title = "비밀번호 표기 전환 없음"
    assert evidence_rules.evidence_gap(issue, s, "비밀번호 칸에 아직 안 채운 표시가 남았다")
    assert not evidence_rules.evidence_gap(issue, s, "비밀번호가 가려져 입력값 확인이 어렵다")
    issue.title = "등록 여부 확인이 바로 안 보임"
    s.submitted_before = False
    note = "등록 상품이 없다고 보여서 내가 올린 사과가 실제로 저장됐는지 확인이 안 됩니다."
    assert evidence_rules.evidence_gap(issue, s, note)
    assert not review_guides._query_note(s, note)
    s.submitted_before = True
    assert review_guides._query_note(s, note)


def test_retry_still_requires_independent_acceptance(monkeypatch):
    review, signals = fixture()
    issue = review.issues[0]
    issue.fix_status = "withheld"
    review.audit_counts = {"fix_checked": 1, "fix_withheld": 1}
    issue.priority = "우선 수정"
    assert review_audit.needs_recheck(issue, signals)
    issue.priority = "개선 권장"
    assert not review_audit.needs_recheck(issue, signals)
    signals[signal_id(issue.evidence[0])].unfinished_submission = True
    assert review_audit.needs_recheck(issue, signals)
    fix = ReviewFix(
        change="입력 이유 안내", steps=["입력 목적을 번호 칸 옆에 표시"], retest="번호의 용도 확인"
    )

    def propose(items, events, *, journeys, recheck):
        assert recheck and items[0] is not issue
        return {issue.key: fix}

    monkeypatch.setattr(runner.ux_improve, "improve", propose)
    for verdict in ["reject", "accept"]:
        monkeypatch.setattr(review_audit, "check_fixes", lambda *args, v=verdict: {issue.key: v})
        runner.recheck_fixes(review, [issue], signals)
        assert review.audit_counts["fix_checked"] == 1
        assert review.audit_counts["fix_withheld"] == int(verdict == "reject")
        assert (issue.fix is not None) == (verdict == "accept")


def test_recheck_uses_only_its_own_rejection_and_does_not_republish_it(monkeypatch):
    review, signals = fixture()
    issue, other = review.issues
    fix = ReviewFix(change="번호 입력 안내", steps=["번호의 사용 목적을 설명한다"], retest="확인")
    monkeypatch.setattr(review_audit, "check_fixes", lambda *args: {issue.key: "reject:retest"})
    feedback = review_audit.attach_fixes(review, [issue], {issue.key: fix}, True, signals)
    assert not issue.fix and issue.fix_status == "withheld"
    assert "재검증" in feedback[issue.key]["reason"]
    feedback[other.key] = {"reason": "다른 항목의 보류 사유"}

    def retry(system, contents, *args, **kwargs):
        rows = json.loads(contents[0])
        assert rows[0]["previous_rejection"] == feedback[issue.key]
        assert "다른 항목의 보류 사유" not in contents[0]
        return {
            "fixes": [
                dict(
                    key="F1",
                    change=fix.change,
                    steps=fix.steps,
                    retest=fix.retest,
                    source_id="",
                    quote="",
                )
            ]
        }

    def unexpected(*args):
        raise AssertionError("같은 초안을 다시 검증할 필요가 없음")

    monkeypatch.setattr(runner.ux_improve, "call_llm", retry)
    monkeypatch.setattr(review_audit, "check_fixes", unexpected)
    runner.recheck_fixes(review, [issue], signals, feedback)
    assert issue.fix is None and review.audit_counts["fix_withheld"] == 1


def test_visible_button_misread_is_not_evidence_of_a_failed_save():
    review, signals = fixture()
    issue = review.issues[0]
    event = signals[signal_id(issue.evidence[0])]
    event.submitted_before = False
    event.component = "버튼"
    event.ref.element = "예약 완료"
    event.controls = ["예약 완료"]
    note = "목록은 0개인데 버튼에 ‘예약 완료’라고 적혀 이미 저장됐다는 뜻인 줄 알았다."
    issue.title = "저장 버튼이 완료 상태로 읽힘"
    assert not evidence_rules.evidence_gap(issue, event, note)
    issue.title = "저장 버튼 오류로 인한 목록 미반영"
    assert evidence_rules.evidence_gap(issue, event, note)
    issue.title = "저장 버튼이 완료 상태로 읽힘"
    event.controls = []
    assert evidence_rules.evidence_gap(issue, event, note)


def test_scroll_memory_resets_after_another_action():
    rows = [
        {"screen_id": "a", "action": "scroll", "direction": "up"},
        {"screen_id": "b", "action": "scroll", "direction": "down"},
    ]
    assert browser.scroll_return({"id": "a"}, rows) == "up"
    assert not browser.scroll_return({"id": "c"}, rows)
    rows.append({"action": "fill"})
    assert not browser.scroll_return({"id": "a"}, rows)


def test_edit_location_does_not_imply_a_validation_error():
    note = "수정 버튼을 눌러도 전화번호 입력칸이 보이지 않아 어디서 고쳐야 하는지 헷갈린다."
    docs = review_guides.search("", "수정 버튼", note, 4)
    assert not any("오류가 발생한 요소" in doc.excerpt for doc in docs)


def test_abandon_is_reviewed_even_before_submission():
    review, signals = fixture()
    issue = review.issues[0]
    issue.priority = "추가 검토"
    issue.fix_status = "withheld"
    row = issue.evidence[0]
    signal = signals[signal_id(row)]
    signal.ref.action = row.action = "abandon"
    signal.ref.note = "사진을 어디서 첨부하는지 몰라 중단했다."
    assert signal.context()["exit_reason"] == signal.ref.note
    assert review_audit.needs_recheck(issue, signals)
    assert evidence_rules.evidence_gap(
        issue, signal, "비밀번호 확인 칸이 비어 있어서 아직 가입을 끝내지 못한다."
    )
    assert evidence_rules.evidence_gap(
        issue, signal, "휴대폰 번호 칸만 비어 있어서 마지막 입력이 더 필요해 보인다."
    )
    assert not evidence_rules.evidence_gap(
        issue, signal, "이미 입력했는데 전화번호 칸이 비어 있어서 아직 가입을 끝내지 못한다."
    )


def test_advance_help_and_error_identification_have_distinct_support():
    from app.services import guide_scope

    note = "상품 등록 전에 어떤 일을 먼저 해야 하는지 헷갈린다."
    docs = review_guides.search("", "상품 등록", note, 4)
    help_doc = next(d for d in docs if d.id == "KRDS-0601")
    assert guide_scope.verified(help_doc, note, steps=["등록 시작 전에 필요한 절차를 안내한다."])
    assert not guide_scope.verified(help_doc, note, steps=["버튼을 아래로 옮긴다."])
    invalid = "필수 정보를 입력하라고만 나와서 무엇이 빠졌는지 모르겠다."
    error_doc = next(d for d in review_guides.search("", "저장", invalid, 4) if d.id == "KRDS-0676")
    assert guide_scope.verified(error_doc, invalid, steps=["누락된 항목 이름을 표시한다."])
    assert not guide_scope.verified(error_doc, invalid, steps=["버튼 색상만 바꾼다."])


def test_alternative_path_and_plain_prerequisites_need_actual_friction():
    review, signals = fixture()
    issue = review.issues[0]
    signal = signals[signal_id(issue.evidence[0])]
    for note in (
        "카메라 불가 안내가 떠서 촬영 대신 사진을 불러와야 한다는 점이 바로 보입니다.",
        "점포 정보를 먼저 확인해야 한다는 뜻으로 읽혔다.",
        "휴대폰 번호 칸이 비어 있어서 아직 제출을 못 하게 보입니다.",
    ):
        assert evidence_rules.evidence_gap(issue, signal, note)
    assert not evidence_rules.evidence_gap(
        issue, signal, "점포 위치를 먼저 입력하라는 안내가 보이지만 어디로 가야 할지 모르겠다."
    )


def test_plain_fill_and_clear_guidance_are_not_problems():
    from types import SimpleNamespace

    review, _ = fixture()
    issue = review.issues[0]
    issue.title = "비밀번호 확인 재입력 필요"
    ref = SimpleNamespace(action="fill", element="확인", target="확인")
    signal = SimpleNamespace(ref=ref)
    note = "확인 칸이 비어 있어 가입 전에 같은 값을 다시 확인하려고 한다."
    assert evidence_rules.evidence_gap(issue, signal, note)
    assert not evidence_rules.evidence_gap(
        issue, signal, "입력했는데 확인 칸이 비어 있어 가입 전에 다시 입력해야 했다."
    )
    assert evidence_rules.evidence_gap(issue, signal, "안내가 보여 먼저 해야 할 일이 분명해졌다.")
    assert not evidence_rules.evidence_gap(
        issue, signal, "해야 할 일이 분명해졌지만 방법은 헷갈렸다."
    )


def test_rejected_submit_does_not_prove_a_delayed_list():
    review, signals = fixture()
    issue = review.issues[0]
    signal = signals[signal_id(issue.evidence[0])]
    signal.saved_before = False
    signal.previous_validation = "필수 정보를 입력해 주세요."
    issue.title = "상품 등록 후 결과가 바로 안 보임"
    note = "버튼을 눌렀는데 등록된 상품이 0개라서 저장이 안 된 것처럼 보였다."
    assert "입력 오류 뒤의 목록" in evidence_rules.evidence_gap(issue, signal, note)
    issue.title = "등록 시도 후 필수항목 식별 어려움"
    assert not evidence_rules.evidence_gap(
        issue,
        signal,
        "등록을 눌렀는데 필수 정보를 입력하라고만 안내해 어느 칸이 비었는지 모르겠다.",
    )
