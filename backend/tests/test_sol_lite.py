import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.services import browser, llm, runner


def test_profile_requires_openai_and_finite_positive_estimate():
    for value in (0, -1, float("inf")):
        with pytest.raises(ValidationError):
            Settings(_env_file=None, sol_lite_estimate_stop_usd=value)
    with pytest.raises(ValidationError, match="LLM_PROVIDER"):
        Settings(_env_file=None, llm_provider="gemini", browser_run_profile="sol-lite1")


async def test_shared_usage_stays_with_its_run():
    async def worker(enabled):
        with llm.run_usage() as sink:
            sink.sol_lite = enabled
            assert await asyncio.to_thread(llm.sol_lite_active) is enabled
            sink.record_openai(
                {
                    "input_tokens": 100,
                    "output_tokens": 12,
                    "input_tokens_details": {"cached_tokens": 40, "cache_write_tokens": 10},
                }
            )
            return sink.snapshot().get("estimated_usd")

    assert await asyncio.gather(worker(True), worker(False)) == [0.000249, None]
    assert not llm.sol_lite_active()


@pytest.mark.parametrize(
    "kind,engine,profile,active",
    [
        ("web", "llm", "sol-lite1", True),
        ("html", "llm", "sol-lite1", True),
        ("figma", "llm", "sol-lite1", False),
        ("web", "llm", "standard", False),
        ("web", "rule", "sol-lite1", False),
    ],
)
async def test_profile_only_applies_to_llm_browser_runs(monkeypatch, kind, engine, profile, active):
    monkeypatch.setattr(runner.settings, "browser_run_profile", profile)
    monkeypatch.setattr(runner.settings, "agent_engine", engine)
    monkeypatch.setattr(runner, "require_persona_transmission", lambda: None)
    run = SimpleNamespace(study_id=1, mode="act")
    workflow = SimpleNamespace(source_json={"kind": kind}, scope_json={})
    monkeypatch.setattr(runner.run_repo, "claim_run", AsyncMock(return_value=run))
    monkeypatch.setattr(runner.study_repo, "study_source", AsyncMock(return_value="live"))
    monkeypatch.setattr(runner.study_repo, "list_personas", AsyncMock(return_value=[]))
    monkeypatch.setattr(runner.workflow_repo, "get", AsyncMock(return_value=workflow))
    observed = []

    async def stop_before_browser(*args):
        observed.append(llm.sol_lite_active())
        raise asyncio.CancelledError

    monkeypatch.setattr(runner.study_repo, "get_prototype", stop_before_browser)
    with pytest.raises(asyncio.CancelledError):
        await runner.execute_run(None, 1)
    assert observed == [active]
    assert not llm.sol_lite_active()


def test_lite_prompt_preserves_facts_and_available_actions(monkeypatch):
    calls = []

    def capture(system, contents, schema, *args, **kwargs):
        calls.append((system, json.loads(contents[0]), schema))
        return {}

    monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(browser, "call_llm", capture)
    screen = {
        "id": "S",
        "elements": [{"id": "pl-0", "text": "지도", "kind": "button", "in_view": True}],
        "scenario_progress": {
            "원래 방문 목적": "등록",
            "사진 시작 영역": "등록",
            "상품 등록 화면 기억": "상품",
        },
        "feature_progress": {"done": 1},
    }
    for enabled in (False, True):
        with llm.run_usage() as sink:
            sink.sol_lite = enabled
            browser.decide_browser({"card_text": "테스트"}, "과제", screen, "", [])
    (full, facts, schema), (lite, reduced, allowed) = calls
    assert facts.pop("현재 판단 기준")
    assert reduced == facts
    assert allowed == schema
    assert "사진 시작 영역은 직접 본" in full
    assert "사진 시작 영역은 직접 본" not in lite
    assert "이미 완료한 작업을 중복 실행하지 않는다" in lite
    assert "tel은 가상 번호를 사용할 수 있다" in lite
