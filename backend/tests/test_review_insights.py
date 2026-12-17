import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.schemas.report import ReviewEvidence, ReviewIssue, ReviewMetrics, UXReview
from app.services import journey_review, llm, runner
from app.services import review_insights as insights
from app.services.review_signals import Signal


def review():
    return UXReview(
        rev="test",
        principles={},
        metrics=ReviewMetrics(participants=6),
        exposure={"a": 6},
        page_by_screen={"A": "a"},
        page_labels={"a": "상품"},
        evaluation="ready",
    )


def signal(pid, turn=1):
    return Signal(
        ReviewEvidence(
            persona_id=pid,
            turn=turn,
            screen="A",
            action="click",
            dimension="길찾기",
            observation_index=0,
            element="다음",
        ),
        "a",
        "상품",
        [{"note": "다음 단계가 보여요", "polarity": "good"}],
        "",
        "",
        [],
        "",
        "",
        "",
    )


def test_strength_is_explicit_deduplicated_and_no_individual_profile_is_sent(monkeypatch):
    values = [signal(1), signal(1, 2), signal(2), signal(3)]
    values[-1].flag = "limited"
    values[-2].observation[0]["polarity"] = "issue"
    facts = list(insights.strengths(dict(enumerate(values)), review()))
    assert len(facts) == 1
    assert "긍정 1 / 6명" in facts[0].evidence and "불편도" in facts[0].evidence

    def fake(system, contents, schema, check, **kw):
        assert set(json.loads(contents[0])["F0"]) == {"title", "kind", "evidence"}
        assert check({"items": []})
        assert check({"items": [{"key": "F0", "suggestion": "100% 개선됐어요"}]})
        return {"items": [{"key": "F0", "suggestion": "다음 단계 안내는 유지하세요."}]}

    monkeypatch.setattr(insights, "call_llm", fake)
    insights.synthesize(facts)
    assert facts[0].suggestion == "다음 단계 안내는 유지하세요."


def test_segments_require_exposure_and_multiple_groups():
    r = review()
    r.issues = [
        ReviewIssue(
            key="i",
            page="a",
            label="상품",
            title="찾기 어려움",
            kind="label",
            principle="5.4",
            hypothesis="",
            priority="개선 권장",
            basis="",
            affected=2,
            exposed=6,
            evidence=[signal(i).ref for i in (1, 2)],
            support="reaction",
        )
    ]
    persons = [
        SimpleNamespace(id=i, attributes_json={"profile": {"age": 25 if i < 4 else 62}})
        for i in range(1, 8)
    ]
    results = [SimpleNamespace(id=i, act=SimpleNamespace(path=["A", "A"])) for i in range(1, 7)]
    (one,) = insights.segments(r, persons, results)
    assert one.trait == "age" and "2/3명" in one.evidence and "0/3명" in one.evidence
    persons[0].attributes_json["profile"] = {}
    assert not list(insights.segments(r, persons, results))


def test_comparison_is_not_a_claim_of_resolution():
    a, b = review(), review()
    a.metrics.abandoned = 3
    item = insights.comparison(a, b, 12, 1, True)
    assert item.comparable and "3→0명" in item.evidence
    assert not insights.comparison(a, b, 12, 1, False).comparable
    b.journey_evaluation = "partial"
    assert not insights.comparison(a, b, 12, 1, True).comparable
    b.journey_evaluation = "ready"
    b.exposure = {"z": 4}
    assert not insights.comparison(a, b, 12, 1, True).comparable


async def test_split_only_invalid_paths_keep_completed_and_do_not_retry_fatal(monkeypatch):
    r = review()
    calls = []
    monkeypatch.setattr(journey_review, "batches", lambda _: [[1], [2, 3], [4]])

    def evaluate(task, batch, signals, recovery):
        calls.append(batch)
        if batch == [2, 3]:
            raise llm.InvalidBatch("invalid")
        if batch == [3]:
            raise llm.LLMError("failed")
        return []

    monkeypatch.setattr(journey_review, "evaluate", evaluate)
    cancelled = AsyncMock(return_value=False)
    assert not await runner.evaluate_paths(r, {}, "", cancelled, 1)
    assert calls == [[1], [2, 3], [4], [2], [3]]
    assert r.journey_evaluation == "partial"
    assert r.journey_counts == dict(total=4, checked=3, retried=2, recovered=1)

    def fatal(*args, **kwargs):
        raise llm.FatalLLMError("stop")

    monkeypatch.setattr(journey_review, "evaluate", fatal)
    assert await runner.evaluate_paths(r, {}, "", cancelled, 1)
    assert r.journey_counts["retried"] == 0


def test_last_try_budget_is_reserved_only_for_validation_errors(monkeypatch):
    monkeypatch.setattr(llm.settings, "llm_provider", "openai")
    monkeypatch.setattr(llm.settings, "llm_max_retries", 3)
    calls = []
    monkeypatch.setattr(llm, "openai_text", lambda *a, **k: calls.append(1) or "{}")
    with pytest.raises(llm.InvalidBatch):
        llm.call_llm("", [], {}, lambda _: "invalid", split_on_invalid=True)
    assert len(calls) == 2
    with pytest.raises(llm.LLMError):
        llm.call_llm("", [], {}, lambda _: "invalid", last_attempt=True)
    assert len(calls) == 3
