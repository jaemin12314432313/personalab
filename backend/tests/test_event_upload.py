import json

import httpx
import pytest

from app.services.event_upload import Uploader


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
