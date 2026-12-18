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
