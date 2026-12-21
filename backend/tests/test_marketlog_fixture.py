import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.core.config import Settings
from app.services import browser, llm, runner
from app.services import marketlog_fixture as demo

SOURCE = {"local_marketlog": True, "url": demo.URL, "kind": "web", "team_setup": True}


def test_public_input_includes_expected_seller_profiles_and_features():
    config, features, panel, tags = demo.inputs(5)
    assert config["max_turns"] == 80 and config["verify_after_exit"]
    assert demo.checklist(SOURCE) == features and len(features) == 17
    assert tags == ["E0832", "E0030", "P042"]
    assert len(panel["entries"]) == 10


def test_explicit_refusal_and_other_sources_never_enable_single_run(monkeypatch):
    from app.core import config

    local = Settings(
        _env_file=None, llm_provider="openai", llm_api_key="dummy", allow_persona_transmission=False
    )
    monkeypatch.setattr(config, "settings", local)
    assert demo.paid_option(SOURCE) is None
    local.allow_persona_transmission = True
    assert demo.paid_option(dict(SOURCE, url=demo.URL + "&next=x")) is None
    assert demo.paid_option(dict(SOURCE, local_marketlog=False)) is None
    local.sol_lite_estimate_stop_usd = 1
    assert demo.paid_option(SOURCE) == {"model": "gpt-6.2-sol", "limit": 1}


async def test_page_permission_is_scoped_and_keeps_registration(monkeypatch):
    monkeypatch.setattr(browser.settings, "sandbox_origins", "")
    ordinary = {"kind": "web", "url": demo.URL}

    async def other():
        assert not browser.is_authorized_test_source(ordinary)

    task = asyncio.create_task(other())
    with demo.page_scope(SOURCE):
        assert all(browser.origin(url) in browser.sandbox_origins() for url in demo.ORIGINS)
        assert browser.signup_inputs(SOURCE, {"exploration": "site"})
        await task
    assert not browser.sandbox_origins()
    assert not browser.is_authorized_test_source(ordinary)


def test_only_exact_public_cards_can_use_local_opt_in(monkeypatch):
    _, _, panel, _ = demo.inputs(5)
    entry = panel["entries"][0]
    monkeypatch.setattr(demo, "_aliases", {54: entry["source_persona_id"]})
    card = entry["attributes_json"]
    card["source"]["library_entry_id"] = 54
    person = SimpleNamespace(attributes_json=card)
    assert demo.panel_matches([person])
    card["card_text"] = "different"
    assert not demo.panel_matches([person])


async def test_direct_run_is_isolated_from_normal_requests(monkeypatch):
    from app.core import config

    local = Settings(_env_file=None, llm_provider="openai", llm_api_key="dummy")
    local.__pydantic_fields_set__.discard("allow_persona_transmission")
    monkeypatch.setattr(config, "settings", local)
    monkeypatch.setattr(llm.settings, "allow_persona_transmission", False)
    run = SimpleNamespace(study_id=1, mode="act")
    workflow = SimpleNamespace(source_json=SOURCE, scope_json={})
    monkeypatch.setattr(runner.run_repo, "claim_run", AsyncMock(return_value=run))
    monkeypatch.setattr(runner.study_repo, "study_source", AsyncMock(return_value="live"))
    monkeypatch.setattr(runner.study_repo, "list_personas", AsyncMock(return_value=[]))
    monkeypatch.setattr(runner.workflow_repo, "get", AsyncMock(return_value=workflow))
    observed = []

    async def stop(*args):
        llm.require_persona_transmission()
        observed.append((llm.sol_lite_active(), llm._USAGE.get().estimate_limit))
        raise asyncio.CancelledError

    async def dispatch(run_id):
        assert not demo.approved(43)
        await runner.execute_run(None, run_id)

    monkeypatch.setattr(runner.study_repo, "get_prototype", stop)
    with pytest.raises(asyncio.CancelledError):
        await demo.launch_once(dispatch, 42)
    assert observed == [(True, 3)]
    assert not demo.approved(42)
    with pytest.raises(llm.FatalLLMError):
        llm.require_persona_transmission()
