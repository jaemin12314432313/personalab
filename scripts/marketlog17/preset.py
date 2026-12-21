"""Seed a fresh study with the selected 17 features, never with past run outcomes."""

import base64
import hashlib
import json
from pathlib import Path
from uuid import uuid4
import zipfile

from install import ROOT, WEB

URL = "http://localhost:3000/rehearsal.html?role=merchant&ux=before"
INPUT = Path(__file__).with_name("preset.json")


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
        entries.append(
            dict(source_persona_id=tag, profile_hash=digest(a), attributes_json=a)
        )
    panel = dict(
        panel_key="marketlog17",
        version_hash=digest(entries),
        source_commit="6f2cb2b",
        metadata={"synthetic": True},
        entries=entries,
    )
    if (
        len({i["name"] for i in features}) != 17
        or len(set(selected)) != 3
        or len(entries) != 10
    ):
        raise ValueError("Invalid team fixture")
    return config, features, panel, selected


def checked_photo():
    raw = (WEB / "public/rehearsal/sample-apples.jpg").read_bytes()
    if hashlib.sha256(raw).hexdigest() != (
        "3adf87efa881bf73beefd996076681a256195088a6032150a1f7e848e09da615"
    ):
        raise ValueError("The demo photo does not match the reference image.")
    return "data:image/jpeg;base64," + base64.b64encode(raw).decode()


async def prepare_workspace(origin, path):
    """Install the local library and defaults without creating any study or run."""
    from app.core.db import SessionLocal, engine
    from app.repositories import persona_library

    config, items, panel, tags = inputs(5)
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
    for item in items:
        item["url"] = item["url"].replace("http://localhost:3000", origin)
    path.write_text(
        json.dumps(dict(scope=config, items=items, image=checked_photo())),
        encoding="utf-8",
    )
    return json.dumps(
        {ids[e["source_persona_id"]]: e["source_persona_id"] for e in panel["entries"]}
    )


async def seed(study_id, group, password, origin):
    from sqlalchemy import select
    from app.api.workflow import set_browser_task
    from app.core.db import SessionLocal
    from app.models.persona_library import PersonaLibraryEntry
    from app.repositories import study, persona_library, workflow
    from app.schemas.workflow import ScopeIn
    from app.services import (
        browser,
        exploration,
        feature_plan,
        feature_review,
        test_photo,
    )

    config, items, panel, tags = inputs(group)
    photo = checked_photo()
    metadata, _ = test_photo.decode(photo)
    url = URL.replace("http://localhost:3000", origin)
    for item in items:
        item["url"] = item["url"].replace("http://localhost:3000", origin)
    entry = {}
    state = await browser.login(url, "demo", password, "mobile", entry_capture=entry)
    with browser.with_session_state(state):
        src = await browser.inspect(
            {"kind": "web", "title": "마켓로그", "url": url, "viewport": "mobile"},
            "mobile",
        )
    src["entry_preview"] = entry["preview"]
    src["inspection"]["authenticated"] = True
    src["restrictions"] = [
        "로그인 상태로 화면 확인",
        "조회 및 화면 전환",
        "서버 데이터 변경 요청 제외",
    ]
    review = {
        "items": items,
        "engine": "ai",
        "last_request": [],
        "recheck_failed": False,
    }
    job = exploration.new_job(status="done")
    job.update(phase="done", states=1, pages_checked=1, pages_found=1)
    src.update(
        site_map={
            "mode": "snapshot",
            "pages": [
                dict(
                    url=url, label="판매자 홈", state="loaded", image=src.get("preview")
                )
            ],
            "edges": [],
            "actions": [],
            "feature_review": review,
        },
        exploration=job,
        _test_photo={"image": photo, "metadata": metadata},
    )
    async with SessionLocal() as session:
        panel_id, _ = await persona_library.store_panel(session, panel)
        rows = await session.scalars(
            select(PersonaLibraryEntry).where(PersonaLibraryEntry.panel_id == panel_id)
        )
        by_tag = {r.source_persona_id: r for r in rows}
        people = []
        for tag in tags:
            row = by_tag[tag]
            attrs = dict(row.attributes_json)
            attrs["source"] = dict(
                attrs["source"], library_panel_id=panel_id, library_entry_id=row.id
            )
            people.append(attrs)
        config["audience"].update(
            entry_ids=[by_tag[tag].id for tag in tags], requested_count=3
        )
        scope = ScopeIn(
            **config,
            product_id="m17-" + uuid4().hex,
            test_title=f"마켓로그 17개 · 그룹 {group}",
            reviewed_exploration_id=job["id"],
        ).model_dump(mode="json")
        names = [i["name"] for i in items]
        scope["priorities"] = feature_review.apply_selection(review, scope, names)
        if (
            not browser.is_authorized_test_source(src)
            or exploration.blocking_reason(src, scope)
            or feature_plan.Visit(src, scope).shared != set(names)
        ):
            raise RuntimeError("시연 환경이나 기능 17개를 확인할 수 없습니다.")
        await study.set_prototype(session, study_id, None, [src["observed_screen"]])
        await workflow.save(session, study_id, source=src, scope=scope)
        await set_browser_task(session, study_id, src, scope)
        await study.replace_personas(session, study_id, people)
    return tags
