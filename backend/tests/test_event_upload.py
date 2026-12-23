import json

import httpx
import pytest

from app.services.event_upload import Uploader


def test_profile_upload_is_opt_in_and_persists_in_dotenv(tmp_path, monkeypatch):
    from app.core.config import Settings

    key = "PERSONALAB_UPLOAD_SYNTHETIC_PROFILES"
    monkeypatch.delenv(key, raising=False)
    assert not Settings(_env_file=None).personalab_upload_synthetic_profiles
    env = tmp_path / ".env"
    env.write_text(f"{key}=1\n", encoding="utf-8")
    assert Settings(_env_file=env).personalab_upload_synthetic_profiles
    monkeypatch.setenv(key, "0")
    assert not Settings(_env_file=env).personalab_upload_synthetic_profiles


@pytest.mark.parametrize("status", [201, 401, 409, 413, 422, 503])
async def test_delivery(tmp_path, status):
    import asyncio

    uploader = Uploader()
    uploader.wake = asyncio.Event()
    uploader.queue = tmp_path / ".upload"
    src = tmp_path / "run-7.json"
    src.write_text('[{"event_name":"ui_click"}]', encoding="utf-8")
    await uploader.enqueue(src, 3)
    path = uploader.queue / "study-3-run-7.pending"

    def handle(request):
        assert json.loads(request.content) == {
            "study_id": 3,
            "events": [{"event_name": "ui_click"}],
        }
        return httpx.Response(status)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        await uploader.send(client, path)
    assert src.exists()
    if status == 201:
        assert not list(uploader.queue.iterdir())
    elif status in {401, 503}:
        assert path.exists()
    else:
        assert path.with_suffix(f".http-{status}").exists()


async def test_no_key_no_queue(tmp_path, monkeypatch):
    monkeypatch.setattr("app.services.event_upload.device_key", lambda: "")
    uploader = Uploader()
    async with uploader.running():
        await uploader.enqueue(tmp_path / "run-7.json", 3)
    assert uploader.queue is None


async def test_csv_delivery_separate_from_events(tmp_path):
    import asyncio

    uploader = Uploader()
    uploader.wake = asyncio.Event()
    uploader.queue = tmp_path / ".upload"
    src = tmp_path / "run-7.json"
    src.write_text("[]")
    src.with_suffix(".csv").write_text("페르소나,행동 순서\nP001,1\n", encoding="utf-8-sig")
    await uploader.enqueue(src, 3)
    path = uploader.queue / "study-3-run-7-actions.pending"

    def handle(request):
        assert request.url.path == "/v1/actions"
        assert json.loads(request.content) == {
            "study_id": 3,
            "run_id": 7,
            "csv_text": "페르소나,행동 순서\nP001,1\n",
        }
        return httpx.Response(201)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        await uploader.send(client, path)
    assert not path.exists()
    assert (uploader.queue / "study-3-run-7.pending").exists()
    assert src.with_suffix(".csv").exists()


async def test_two_files_share_instance_and_only_csv_gets_profiles(tmp_path):
    import asyncio

    uploader = Uploader()
    uploader.wake = asyncio.Event()
    uploader.queue = tmp_path / ".upload"
    src = tmp_path / "run-7.json"
    src.write_text("[]")
    src.with_suffix(".csv").write_text("header")
    profiles = {"s3-r7-34": {"age": 21}}
    await uploader.enqueue(src, 3, profiles=profiles)
    paths = list(uploader.queue.glob("*.pending"))
    assert len(paths) == 2
    assert len({json.loads(p.read_bytes())["instance"] for p in paths}) == 1
    path = next(uploader.queue.glob("*-actions.pending"))
    assert "profiles" not in json.loads(next(p for p in paths if p != path).read_bytes())
    assert json.loads(path.read_bytes())["profiles"] == profiles
    original = path.read_bytes()

    def handle(request):
        assert request.url.path == "/v1/actions"
        assert request.content == original
        return httpx.Response(503)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        await uploader.send(client, path)
    assert path.read_bytes() == original
    await uploader.enqueue(src, 3, profiles=profiles)
    assert len(list(uploader.queue.glob("*.pending"))) == 4
