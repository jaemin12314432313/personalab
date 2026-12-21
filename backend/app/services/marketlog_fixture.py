"""Shared, public inputs for a fresh local seller rehearsal. No run data."""

import hashlib
import json
import zipfile
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from urllib.parse import urlsplit

import httpx

ROOT = Path(__file__).resolve().parents[3]
INPUT = ROOT / "scripts/marketlog17/preset.json"
URL = "http://localhost:3000/rehearsal.html?role=merchant&ux=before"
PHOTO_HASH = "3adf87efa881bf73beefd996076681a256195088a6032150a1f7e848e09da615"
ORIGINS = ("http://localhost:3000", "http://127.0.0.1:3000", "http://127.0.0.1:8100")
_active = ContextVar("local_marketlog_page", default=False)
_aliases: dict[int, str] = {}
_approved_run = ContextVar("approved_local_marketlog_run", default=None)


def paid_option(source):
    from app.core.config import SOL_LITE_MODEL, settings

    if not verified(source) or settings.agent_engine == "rule":
        return None
    if settings.llm_provider != "openai" or not settings.llm_api_key:
        return None
    if (
        not settings.allow_persona_transmission
        and "allow_persona_transmission" in settings.model_fields_set
    ):
        return None
    return {"model": SOL_LITE_MODEL, "limit": min(3.0, settings.sol_lite_estimate_stop_usd)}


def panel_matches(people):
    if not people:
        return False
    _, _, panel, _ = inputs(5)
    cards = {e["source_persona_id"]: e["attributes_json"] for e in panel["entries"]}
    for person in people:
        attrs = person.attributes_json
        tag = alias(attrs.get("source", {}).get("library_entry_id"))
        if tag not in cards or any(
            attrs.get(k) != v for k, v in cards[tag].items() if k != "source"
        ):
            return False
    return True


async def launch_once(launch, run_id):
    token = _approved_run.set(run_id)
    try:
        await launch(run_id)
    finally:
        _approved_run.reset(token)


def approved(run_id):
    return run_id is not None and _approved_run.get() == run_id


def local_url(url):
    return url in (URL, URL.replace("localhost", "127.0.0.1"))


def verified(source):
    return bool(
        source.get("local_marketlog")
        and source.get("kind") == "web"
        and local_url(source.get("url"))
    )


def page_active():
    return _active.get()


@contextmanager
def page_scope(source):
    token = _active.set(verified(source) or page_active())
    try:
        yield
    finally:
        _active.reset(token)


async def check_server():
    # Never follow a redirect, use a proxy, or fetch an address supplied in the form.
    async with httpx.AsyncClient(trust_env=False, follow_redirects=False, timeout=5) as client:
        health = await client.get("http://127.0.0.1:8100/api/health")
        if health.status_code != 200 or health.json().get("rehearsal") is not True:
            raise ValueError("Not the local rehearsal API")
        async with client.stream("GET", "http://127.0.0.1:3000/rehearsal/sample-apples.jpg") as r:
            raw = bytearray()
            async for chunk in r.aiter_bytes():
                raw.extend(chunk)
                if len(raw) > 103264:
                    raise ValueError("Unexpected image size")
            if r.status_code != 200 or hashlib.sha256(raw).hexdigest() != PHOTO_HASH:
                raise ValueError("Unexpected photo")
            return bytes(raw)


def alias(entry_id):
    return _aliases.get(entry_id)


async def panel_ids(session, panel_id, entries):
    from app.repositories import persona_library

    rows = await persona_library.list_entries(session, panel_id)
    ids = {row.source_persona_id: row.id for row in rows}
    _aliases.update({ids[e["source_persona_id"]]: e["source_persona_id"] for e in entries})
    return ids


async def restore_aliases(session):
    from app.repositories import persona_library

    for panel, _ in await persona_library.list_panels(session):
        if panel.panel_key == "marketlog17":
            _, _, reference, _ = inputs(5)
            if panel.version_hash == reference["version_hash"]:
                await panel_ids(session, panel.id, reference["entries"])


async def initialize(session, source, scope, photo):
    import base64

    from app.repositories import persona_library
    from app.services import test_photo

    config, _, panel, tags = inputs(5)
    panel_id, _ = await persona_library.store_panel(session, panel)
    ids = await panel_ids(session, panel_id, panel["entries"])
    config["audience"].update(entry_ids=[ids[tag] for tag in tags], requested_count=len(tags))
    scope.update(config)
    image = "data:image/jpeg;base64," + base64.b64encode(photo).decode()
    metadata, _ = test_photo.decode(image)
    source["_test_photo"] = {"image": image, "metadata": metadata}


def checklist(source):
    items = json.loads(INPUT.read_text(encoding="utf-8"))["features"]
    host = urlsplit(source["url"]).netloc
    for item in items:
        item["url"] = item["url"].replace("localhost:3000", host)
    return items


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def inputs(group):
    config = json.loads(INPUT.read_text(encoding="utf-8"))
    selected = config.pop("groups")[group - 1]
    features = config.pop("features")
    cards = config.pop("personas")
    with zipfile.ZipFile(ROOT / "frontend/samples/marketlog.zip") as z:
        sample = json.loads(z.read("record.json"))
    entries = []
    for p in sample["personas"]:
        a = p["attributes"]
        tag = a["source"]["persona_id"]
        card = cards[tag]
        a["card_text"] = card["card_text"]
        a["profile"]["region"] = card["region"]
        a["traits"] = card["traits"]
        a["source"] = {"persona_id": tag, "synthetic": True}
        entries.append(dict(source_persona_id=tag, profile_hash=digest(a), attributes_json=a))
    panel = dict(
        panel_key="marketlog17",
        version_hash=digest(entries),
        source_commit="6f2cb2b",
        metadata={"synthetic": True},
        entries=entries,
    )
    if len({i["name"] for i in features}) != 17 or len(set(selected)) != 3 or len(entries) != 10:
        raise ValueError("Invalid team fixture")
    return config, features, panel, selected
