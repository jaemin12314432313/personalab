"""Optional local Windows workspace. No overrides on regular deployments."""

import json
import os
from pathlib import Path

from app.core.config import settings
from app.schemas.workflow import LoginIn
from app.services import browser, marketlog_fixture, test_photo


def matches(source):
    url = os.getenv("MARKETLOG_TEAM_URL")
    return (
        settings.local_tools_enabled
        and url
        in {f"http://localhost:{p}/rehearsal.html?role=merchant&ux=before" for p in (3000, 3017)}
        and source.get("kind") == "web"
        and source.get("url") == url
        and browser.is_authorized_test_source(source)
        and bool(os.getenv("MARKETLOG_TEAM_DEFAULTS"))
    )


def login_for(source):
    password = os.getenv("MARKETLOG_TEAM_PASSWORD")
    if password and matches(source):
        return LoginIn(username="demo", password=password)
    return None


def defaults():
    return json.loads(Path(os.environ["MARKETLOG_TEAM_DEFAULTS"]).read_text(encoding="utf-8"))


def initialize(observed, scope):
    data = defaults()
    scope.update(data["scope"])
    metadata, _ = test_photo.decode(data["image"])
    observed["_test_photo"] = {"image": data["image"], "metadata": metadata}


def apply_review(source, site):
    """Attach the reference checklist to fresh captures, never copy execution evidence."""
    local = marketlog_fixture.verified(source)
    if not source.get("team_setup") or not (local or matches(source)):
        return False
    if not site.get("feature_review"):
        site["feature_review"] = {
            "engine": "reference",
            "items": marketlog_fixture.checklist(source) if local else defaults()["items"],
            "selected": [],
            "inserted": [],
            "last_request": [],
            "recheck_failed": False,
        }
    return True
