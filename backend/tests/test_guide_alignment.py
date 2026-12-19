"""여러 출처의 원칙 통합과 독립된 최종 선택을 외부 호출 없이 확인한다."""

import json
from types import SimpleNamespace

import pytest

from app.schemas.report import ReviewFix, ReviewIssue
from app.services import guide_alignment, guide_scope, review_audit, review_guides, uiux_rag
from app.services.llm import LLMError
from tests.test_guide_scope import MISSING, issue_for


def case(note, component):
    issue = ReviewIssue(
        key="one",
        page="A",
        label="등록",
        title="입력 안내가 모호함",
        principle="입력",
        kind="error",
        hypothesis="안내 부족",
        priority="개선 권장",
        basis="관찰",
        affected=1,
        exposed=1,
        evidence=issue_for(note).evidence,
    )
    signal = SimpleNamespace(
        controls=[],
        component=component,
        context=lambda: {},
        icon_only=False,
        validation_after=False,
        previous_validation="",
    )
    return issue, {"P1T3": signal}


def test_sources_agree_and_complement_without_counting_votes():
    note = "목록에서 무엇을 선택할지 의미가 모호하다."
    issue, signals = case(note, "선택 목록")
    _, choices = review_guides.for_improvement(issue, signals, with_plan=True)
    row = next(row for row in choices.values() if row[1].name == "선택 항목 이름")
    assert {d.id for d in row[1].sources} == {"KRDS-0376", "SEED-0475"}
    assert len(review_guides.prompt_choice(*row)["related_sources"]) == 1
    assert row[2] == [1]
    assert len(choices) == 1
    issue, signals = case(MISSING, "버튼")
    _, choices = review_guides.for_improvement(issue, signals, with_plan=True)
    assert {"오류 위치", "오류 설명", "오류 항목 명시"} <= {row[1].name for row in choices.values()}


@pytest.mark.parametrize(
    "other",
    [
        "모든 셀렉트에는 레이블을 제공하지 않는다.",
        "모든 셀렉트에는 레이블을 제공한다. 48dp 이상이다.",
    ],
)
def test_conflict_before_limit_and_assessment_reuse(monkeypatch, other):
    note = "목록에서 무엇을 선택할지 의미가 모호하다."
    _, groups = guide_scope.catalogue(uiux_rag.get_index())
    a, b = groups["선택 항목 이름"]
    if "48dp" in other:
        a = a.model_copy(update={"excerpt": a.excerpt + " 44pt 이상이다."})
    b = b.model_copy(update={"excerpt": other})
    group = guide_alignment.direction("선택 항목 이름", [a, b, a])
    assert group.conflict
    assert len(group.sources) == 2
    # 교차 출처 검사는 후보 1건 제한보다 먼저 적용한다.
    monkeypatch.setattr(
        guide_scope, "catalogue", lambda index: ({}, dict(groups, **{"선택 항목 이름": [a, b]}))
    )
    assert not guide_scope.retrieve(uiux_rag.get_index(), [], "선택 목록", note, 1)
    issue, signals = case(note, "선택 목록")
    issue.guideline = a
    monkeypatch.setattr(guide_scope, "verified", lambda *args, **kwargs: True)
    assert not review_guides.for_improvement(issue, signals)[1]


def test_condition_from_same_document_stays_separate():
    _, groups = guide_scope.catalogue(uiux_rag.get_index())
    doc = groups["선택 전 단서"][0]
    conditions = review_guides.conditions(doc)
    assert any("반복하지 않" in x for x in conditions)
    assert "반복하지 않" not in doc.excerpt
    assert not review_guides.citation(doc, doc.excerpt + " " + conditions[0])


def test_unsupported_platform_number_or_reversing_step_drops_source():
    _, groups = guide_scope.catalogue(uiux_rag.get_index())
    ref = groups["선택 항목 이름"][0]
    mobile = ref.model_copy(update={"title": "iOS 선택 목록"})
    assert not guide_alignment.in_scope(mobile, "Android 선택 목록")
    assert not guide_alignment.in_scope(mobile, "선택 목록")
    assert guide_alignment.in_scope(mobile, "iOS 선택 목록")
    note = "목록에서 무엇을 선택할지 의미가 모호하다."
    assert guide_scope.verified(ref, note, steps=["레이블을 항상 표시한다."])
    for step in ["레이블을 44pt로 표시한다.", "레이블을 제거한다."]:
        assert not guide_scope.verified(ref, note, steps=["레이블을 표시한다.", step])


@pytest.mark.parametrize("verdict", ["accept:G1", "accept", "reject", "accept:G999"])
def test_only_auditor_can_restore_matching_source(monkeypatch, verdict):
    issue, signals = case(MISSING, "버튼")
    fix = ReviewFix(
        change="누락 위치 안내",
        steps=["첫 누락 항목으로 초점을 이동한다."],
        retest="재제출 시 빠진 항목을 고칠 수 있는지 확인한다.",
    )
    report = SimpleNamespace(audit_counts={})

    def choose(system, content, schema, validate, **kwargs):
        row = json.loads(content[0])["F1"]
        assert not row["citation"]
        assert row["source_options"]["accept:G1"]["id"] == "KRDS-0662"
        assert validate({"F1": "accept:G999"})
        return {"F1": verdict}

    monkeypatch.setattr(review_audit, "call_llm", choose)
    if verdict == "accept:G999":
        with pytest.raises(LLMError):
            review_audit.attach_fixes(report, [issue], {issue.key: fix}, True, signals)
        assert not fix.reference
        return
    review_audit.attach_fixes(report, [issue], {issue.key: fix}, True, signals)
    assert (issue.fix is None) == (verdict == "reject")
    assert bool(fix.reference) == (verdict == "accept:G1")
    assert report.audit_counts.get("recovered_fix_guides", 0) == int(verdict == "accept:G1")


@pytest.mark.parametrize(
    ("note", "doc"),
    [
        ("토스트가 너무 빨리 사라져서 놓쳤다.", "LINE-0214"),
        ("전문 용어가 어려워요.", "TOSS-0286"),
        ("로딩이 오래 걸려 언제 끝나는지 모르겠다.", "SEED-0632"),
        ("로딩에 실패해서 어떻게 해야 할지 모르겠다.", "SEED-0634"),
        ("선택하자마자 바로 제출됐다.", "KRDS-0377"),
    ],
)
def test_other_apps_use_original_sentences(note, doc):
    refs = review_guides.search("", "", note, 4)
    assert any(d.id == doc and guide_scope.verified(d, note) for d in refs)
