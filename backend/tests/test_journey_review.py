import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.schemas.report import PersonaResultOut, ReviewFix, UXReview
from app.services import (
    journey_review,
    review_guides,
    review_signals,
    runner,
    ux_improve,
    ux_review,
)
from app.services.llm import LLMError

SCREENS = {k: {"id": k, "label": k, "url": "/" + k, "elements": []} for k in "ABC"}


def people():
    return [
        PersonaResultOut.model_validate(
            {
                "id": i,
                "persona_id": f"P{i}",
                "act": {
                    "events": [
                        {
                            "turn": 1,
                            "screen": "A",
                            "action": "click",
                            "target": "정보",
                            "observations": [
                                {
                                    "dimension": "길찾기",
                                    "polarity": "issue",
                                    "note": "진입점이 안 보여요",
                                },
                                {
                                    "dimension": "시각",
                                    "polarity": "good",
                                    "note": "제목은 잘 보여요",
                                },
                            ],
                        },
                        {"turn": 2, "screen": "B", "action": "click", "target": "돌아가기"},
                        {"turn": 3, "screen": "A", "action": "scroll", "target": "아래로 스크롤"},
                    ],
                    "path": ["A", "B", "A"],
                    "end": {"result": "drop", "screen": "A", "drop_reason": "MAX_TURNS"},
                },
            }
        )
        for i in (1, 2)
    ]


def response(anchor="P1T1", later="P1T3"):
    return {
        "links": [
            dict(
                anchor=anchor,
                later=later,
                principle="5.4",
                interpretation="홈으로 돌아와 아래쪽을 살폈어요.",
                summary="제목이 잘 보임" if anchor.endswith("N2") else "진입점을 찾기 어려움",
                source_id="invented",
                quote="근거가 없는 문장입니다.",
            )
        ]
    }


def test_journey_requires_same_person_later_action_and_rejects_duplicate(monkeypatch):
    _, signals = review_signals.collect(people(), SCREENS)
    (batch,) = journey_review.batches(signals)
    monkeypatch.setattr(review_guides, "for_evaluation", lambda _: ({}, {}))

    def answer(system, content, schema, check, **kwargs):
        paths = json.loads(content[0])["paths"]
        assert [r["screen"] for r in paths[0]] == ["A", "B", "A"]
        assert len(paths[0][0]["notes"]) == 2
        assert paths[0][0]["next_action_id"] == "P1T2"
        assert "next_action_id" not in paths[0][-1]
        assert schema["properties"]["links"]["maxItems"] == len(paths) * 2
        assert check(response(later="P2T3"))
        assert check(response(later="P1T1"))
        assert check(response(anchor="P1T2"))
        assert check({"links": response()["links"] * 2})
        for summary in ("", "요약\n두 줄", "가" * 31):
            invalid = response()
            invalid["links"][0]["summary"] = summary
            assert check(invalid)
        return {"links": response()["links"] + response(anchor="P1T1N2")["links"]}

    monkeypatch.setattr(journey_review, "call_llm", answer)
    first, second = journey_review.evaluate("탐색", batch, signals)
    assert first.polarity == "issue" and first.guideline is None
    assert second.polarity == "good" and second.observation_index == 1
    assert first.summary == "진입점을 찾기 어려움"
    assert second.summary == "제목이 잘 보임"
    legacy = first.model_dump(exclude={"summary"})
    assert type(first).model_validate(legacy).summary is None


@pytest.mark.parametrize("failed", [True, False])
async def test_run_preserves_screen_issues_and_passes_verified_links_to_improvement(
    monkeypatch, failed
):
    monkeypatch.setattr(runner, "build_results", lambda *_: people())
    monkeypatch.setattr(runner.run_repo, "list_act_logs", AsyncMock(return_value=[]))
    monkeypatch.setattr(runner.workflow_repo, "annotations", AsyncMock(return_value=[]))
    monkeypatch.setattr(
        runner.workflow_repo,
        "observed_screens_meta",
        AsyncMock(return_value=list(SCREENS.values())),
    )
    monkeypatch.setattr(runner.workflow_repo, "review_images", AsyncMock(return_value={}))
    monkeypatch.setattr(runner.workflow_repo, "audit_frames", AsyncMock(return_value={}))
    monkeypatch.setattr(runner.review_audit, "apply", lambda *_: None)
    monkeypatch.setattr(
        runner.review_audit,
        "check_fixes",
        lambda items, _, signals: {i.key: "accept" for i in items},
    )
    monkeypatch.setattr(review_guides, "for_evaluation", lambda _: ({}, {}))
    monkeypatch.setattr(
        ux_review,
        "evaluate",
        lambda *_: [
            ux_review.Draft(
                title="진입점 발견 어려움",
                principle="5.4",
                kind="discovery",
                element="",
                hypothesis="진입점이 가려져 있다",
                evidence=["P1T1", "P2T1"],
            )
        ],
    )

    def model(*args, **kwargs):
        if failed:
            raise LLMError("흐름 평가 실패")
        return response()

    monkeypatch.setattr(journey_review, "call_llm", model)

    def improve(issues, signals, journeys=()):
        assert len(journeys) == int(not failed)
        return {i.key: ReviewFix(change="진입점 표시", retest="경로 확인") for i in issues}

    monkeypatch.setattr(ux_improve, "improve", improve)
    review = await runner.review_run(
        None, SimpleNamespace(id=1), [], SCREENS, "탐색", True, AsyncMock(return_value=False)
    )
    assert review.journey_evaluation == ("failed" if failed else "ready")
    assert review.evaluation == "ready" and review.improvement == "ready"
    assert len(review.issues) == 1 and review.issues[0].affected == 2
    assert review.metrics.stopped == 2 and not review.metrics.abandoned
    assert UXReview.model_validate_json(review.model_dump_json()) == review
