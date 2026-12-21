import json

import pytest

from app.core.config import settings
from app.services import team_workspace as team

URL = "http://localhost:3000/rehearsal.html?role=merchant&ux=before"


@pytest.fixture
def managed(monkeypatch, tmp_path):
    fixture = tmp_path / "defaults.json"
    fixture.write_text(json.dumps({"items": [{"name": "test"}]}), encoding="utf-8")
    monkeypatch.setattr(settings, "local_tools_enabled", True)
    monkeypatch.setattr(settings, "sandbox_origins", "http://localhost:3000")
    monkeypatch.setenv("MARKETLOG_TEAM_URL", URL)
    monkeypatch.setenv("MARKETLOG_TEAM_PASSWORD", "local-only")
    monkeypatch.setenv("MARKETLOG_TEAM_DEFAULTS", str(fixture))
    return {"kind": "web", "url": URL}


def test_local_login_only_for_managed_source(managed, monkeypatch):
    assert team.login_for(managed).username == "demo"
    for url in (URL + "&next=elsewhere", URL.replace("localhost", "example.com"), URL[:-1]):
        assert team.login_for(dict(managed, url=url)) is None
        monkeypatch.setenv("MARKETLOG_TEAM_URL", url)
        assert team.login_for(dict(managed, url=url)) is None
    monkeypatch.setenv("MARKETLOG_TEAM_URL", URL)
    monkeypatch.setattr(settings, "local_tools_enabled", False)
    assert team.login_for(managed) is None


def test_reference_preserves_fresh_captures_and_user_selection(managed):
    site = {"pages": [{"url": URL, "image": "fresh"}]}
    assert not team.apply_review(managed, site)
    managed["team_setup"] = True
    assert team.apply_review(managed, site)
    assert site["feature_review"]["engine"] == "reference"
    assert site["pages"][0]["image"] == "fresh"
    site["feature_review"]["selected"] = ["test"]
    assert team.apply_review(managed, site)
    assert site["feature_review"]["selected"] == ["test"]
    assert "local-only" not in json.dumps(site)


def test_only_published_fixture_ids_have_stable_display_names(monkeypatch):
    from app.schemas.persona_library import LibraryPersonaOut
    from app.services.persona_display import public_attributes

    raw = {"source": {"persona_id": "private", "library_entry_id": 14}, "card_text": "hidden"}
    card = LibraryPersonaOut(
        id=14, panel_id=1, source_persona_id="private", profile_hash="hidden", attributes=raw
    )
    monkeypatch.setenv("MARKETLOG_TEAM_ALIASES", '{"14":"E0832"}')
    monkeypatch.setattr(settings, "local_tools_enabled", False)
    assert card.model_dump()["source_persona_id"] == "P0014"
    monkeypatch.setattr(settings, "local_tools_enabled", True)
    assert card.model_dump()["source_persona_id"] == "E0832"
    assert public_attributes(raw, "P0444")["source"]["persona_id"] == "E0832"
    assert "private" not in card.model_dump_json() and "hidden" not in card.model_dump_json()
    raw["source"]["library_entry_id"] = 15
    assert public_attributes(raw, "P0444")["source"]["persona_id"] == "P0444"
