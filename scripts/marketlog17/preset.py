"""Install participant and environment defaults only. Features come from the live site."""

import base64
import hashlib
import json
import sys

from install import ROOT, WEB

sys.path.insert(0, str(ROOT / "backend"))
from app.services.marketlog_fixture import PHOTO_HASH, inputs  # noqa: E402


def checked_photo():
    raw = (WEB / "public/rehearsal/sample-apples.jpg").read_bytes()
    if hashlib.sha256(raw).hexdigest() != (PHOTO_HASH):
        raise ValueError("The demo photo does not match the reference image.")
    return "data:image/jpeg;base64," + base64.b64encode(raw).decode()


async def prepare_workspace(group, path):
    """Install the local library and defaults without creating any study or run."""
    from app.core.db import SessionLocal, engine
    from app.repositories import persona_library

    config, panel, tags = inputs(group)
    try:
        async with SessionLocal() as session:
            panel_id, _ = await persona_library.store_panel(session, panel)
            rows = await persona_library.list_entries(session, panel_id)
            ids = {row.source_persona_id: row.id for row in rows}
            config["audience"].update(
                entry_ids=[ids[t] for t in tags], requested_count=len(tags)
            )
            await session.commit()
    finally:
        await engine.dispose()
    path.write_text(
        json.dumps(dict(scope=config, image=checked_photo())),
        encoding="utf-8",
    )
    return json.dumps(
        {ids[e["source_persona_id"]]: e["source_persona_id"] for e in panel["entries"]}
    )
