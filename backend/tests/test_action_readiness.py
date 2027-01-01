"""실제 브라우저에서 대기 화면, 캡처 경합, 판단 중 화면 교체를 재현한다."""

import asyncio

import pytest

from app.services import browser
from tests.test_browser_workflow import TEST_PHOTO, _photo_site, bundle


async def active():
    return False


async def test_status_disappears_before_capture_and_stuck_status_is_not_an_exit(monkeypatch):
    async with browser.open_page(bundle(), "mobile") as (page, _, _):
        await page.set_content("""
            <div role="status" aria-live="polite">스캔 중입니다...</div>
            <button>닫기</button>
            <script>setTimeout(() => {
              document.body.innerHTML='<div role="status">스캔 완료</div>'+
                '<div role="status" hidden>스캔 중</div><button>수정</button>';
            }, 180)</script>""")
        screen, _ = await browser.observe_for_action(page, active)
        assert [e["text"] for e in screen["elements"]] == ["수정"]
        monkeypatch.setattr(browser, "BROWSER_SETTLE_MS", 120)
        await page.set_content('<p role="status">Loading...</p><button>Close</button>')
        with pytest.raises(browser.BrowserError, match="처리 중인 화면"):
            await browser.observe_for_action(page, active)


async def test_capture_during_transition_replaces_the_whole_pair(monkeypatch):
    async with browser.open_page(bundle(), "mobile") as (page, _, _):
        await page.set_content("<button>닫기</button>")
        original = page.screenshot
        captures = []

        async def switch(**options):
            if not captures:
                await page.set_content(
                    '<!doctype html><meta name="viewport" content="width=device-width">'
                    '<button>사진 확인</button><div style="height:300vh"></div>'
                )
            captures.append(await original(**options))
            return captures[-1]

        monkeypatch.setattr(page, "screenshot", switch)
        screen, _ = await browser.observe_for_action(page, active)
        assert len(captures) == 2
        assert screen["can_scroll_down"]
        assert screen["elements"][0]["text"] == "사진 확인"


async def test_several_transitions_before_scan_result(monkeypatch):
    async with browser.open_page(bundle(), "mobile") as (page, _, _):
        await page.set_content("<button>스캔</button>")
        original = page.screenshot
        transitions = iter(["사진 불러오기", "사진 확인", "상품 정보"])

        async def switch(**options):
            if label := next(transitions, None):
                await page.set_content(f"<button>{label}</button>")
            return await original(**options)

        monkeypatch.setattr(page, "screenshot", switch)
        screen, _ = await browser.observe_for_action(page, active)
        assert screen["elements"][0]["text"] == "상품 정보"


@pytest.mark.parametrize("stale_action", ["abandon", "hover"])
async def test_upload_changed_during_decision_never_replays_upload(monkeypatch, stale_action):
    server, url = _photo_site()
    monkeypatch.setattr(browser.settings, "sandbox_origins", url)
    source = {"kind": "web", "url": url, "_test_photo": {"image": TEST_PHOTO}}
    loop = asyncio.get_running_loop()
    original = browser.observe_for_action
    pages, saved, history_sizes = [], [], []

    async def capture(page, cancelled):
        pages.append(page)
        return await original(page, cancelled)

    async def save(turn, screen, image, action, row):
        saved.append((turn, row["action"]))

    def decide(persona, task, screen, image, history):
        history_sizes.append(len(history))
        if not history:
            upload = next(e for e in screen["elements"] if e["type"] == "file")
            return {"action": "fill", "target": upload["id"]}
        if len(history_sizes) == 2:
            assert "Photo received" in screen["description"]
            asyncio.run_coroutine_threadsafe(
                pages[-1].set_content('<button onclick="this.innerText=123">Proceed</button>'),
                loop,
            ).result(timeout=5)
            return {"action": stale_action, "target": screen["elements"][0]["id"]}
        assert screen["elements"][0]["text"] == "Proceed"
        return {"action": "click", "target": screen["elements"][0]["id"]}

    monkeypatch.setattr(browser, "observe_for_action", capture)
    try:
        await browser.explore(source, {"goal_text": "123"}, {}, "사진 첨부", 2, save,
                              active, decide=decide)
    finally:
        server.shutdown()
    assert len(server.uploads) == 1
    assert history_sizes == [0, 1, 1]
    assert saved == [(0, "fill"), (1, "click"), (2, "complete")]
