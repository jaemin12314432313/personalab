from contextlib import asynccontextmanager

import pytest

from app.services import browser, marketlog_fixture, marketlog_map, sessions


async def test_map_check_for_paid_seller_session(monkeypatch):
    source = {"kind": "web", "local_marketlog": True, "url": marketlog_fixture.URL}
    calls = []

    @asynccontextmanager
    async def open_page(source, viewport, **kwargs):
        assert browser.session_active() and viewport == "mobile"
        calls.append("open")
        yield object(), None, None

    async def missing_tile(page, observe):
        calls.append("picker")
        raise browser.BrowserError("not loaded")

    monkeypatch.setattr(browser, "open_page", open_page)
    monkeypatch.setattr(marketlog_map, "check_picker", missing_tile)
    monkeypatch.setattr(sessions, "get", lambda sid: {"cookies": []} if sid == 1 else None)

    await marketlog_map.verify_map({"kind": "web", "url": "https://example.org"}, 1)
    with pytest.raises(ValueError, match="판매자 계정"):
        await marketlog_map.verify_map(source, 2)
    assert not calls
    with pytest.raises(ValueError, match="네이버 지도"):
        await marketlog_map.verify_map(source, 1)
    assert calls == ["open", "picker"]
    assert not browser.session_active()
