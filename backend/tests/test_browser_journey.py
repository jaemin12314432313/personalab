"""탐색기 복귀·화면 기억·알림 검증. 외부 모델이나 실제 계정을 사용하지 않는다."""

import base64
import json

import pytest

from app.services import browser, browser_journey


def pages(*html):
    return {
        "kind": "html",
        "entry": "0.html",
        "files": [
            {"path": f"{i}.html", "data": base64.b64encode(page.encode()).decode()}
            for i, page in enumerate(html)
        ],
    }


async def run(source, decide, turns=8):
    saved = []

    async def save(turn, screen, image, action, row):
        saved.append((screen, action, row))

    async def cancelled():
        return False

    await browser.explore(
        source,
        {"exploration": "site", "viewport": "mobile"},
        {},
        "Explore",
        turns,
        save,
        cancelled,
        decide=decide,
        allow_revisit=True,
    )
    return saved


def click(screen, text):
    element = next(e for e in screen["elements"] if e["text"] == text and e["in_view"])
    return {"action": "click", "target": element["id"], "reason": "선택"}


def stop():
    return {"action": "abandon", "target": None, "drop_reason": "NAVIGATION_LOST"}


@pytest.mark.parametrize(
    "surface",
    [
        '<canvas style="cursor:grab"></canvas>',
        '<canvas style="cursor:grab"></canvas><canvas style="cursor:grab"></canvas>',
    ],
)
async def test_map_has_one_live_target_and_tapping_never_commits_the_pin(surface):
    source = pages(
        """
      <div style="height:200vh"><button>Below layer</button></div>
      <div style="position:fixed;inset:0;background:white">
        <div tabindex="0" aria-label="Location map" style="width:600px">
          SURFACE
        </div>
        <button disabled onclick="this.innerText='Saved'">Save location</button>
        <script>
          document.querySelector('[tabindex]').addEventListener('click', () => {
            document.querySelector('[disabled]').disabled=false;
          });
        </script>
      </div>""".replace("SURFACE", surface)
    )
    visits = []

    def decide(persona, task, screen, image, history):
        visits.append(screen)
        if history:
            return stop()
        return click(screen, "지도 중앙 지점")

    await run(source, decide)
    original, selected = visits
    assert not original["can_scroll_down"]
    targets = [e for e in original["elements"] if e["in_view"]]
    assert len(targets) == 1 and targets[0]["map_surface"] and targets[0]["clickable"]
    assert any(e["in_view"] and e["text"] == "Save location" for e in selected["elements"])


@pytest.mark.parametrize("nested", [False, True])
async def test_scroll_up_recovers_previously_visible_choice(nested):
    style = "height:92vh;overflow:auto;overscroll-behavior:contain" if nested else ""
    source = pages(f"""<main style="{style}">
       <p>Please complete your profile first.</p>
       <button>Choose file</button><div style="height:110vh"></div>
       <div>Before you continue, check the total.</div><button>End</button>
       <p hidden>Required to stay secret</p>
    </main>""")
    visits = []

    def decide(persona, task, screen, image, history):
        visits.append(screen)
        return [{"action": "scroll"}, {"action": "scroll_up"}, stop()][len(history)]

    saved = await run(source, decide)
    top, bottom, again = visits
    assert top["can_scroll_down"] and not top["can_scroll_up"]
    assert bottom["can_scroll_up"] and not bottom["can_scroll_down"]
    assert not again["can_scroll_up"] and again["can_scroll_down"]
    assert "Choose file" in bottom["journey_memory"]["previously_seen_controls"]
    assert "complete your profile" in str(bottom["journey_memory"])
    assert "check the total" not in str(top["journey_memory"])
    assert "stay secret" not in str(visits[-1]["journey_memory"])
    assert saved[1][1]["direction"] == "up" and saved[1][2]["action"] == "scroll"
    assert saved[1][2]["target"] == "위로 스크롤"
    assert all("journey_memory" not in s and "visible_messages" not in s for s, _, _ in saved)


async def test_return_to_observed_page_and_keep_real_alert_out_of_other_sessions():
    source = pages(
        '<a href="1.html">Start</a>',
        """<button onclick="alert('Complete details first. 010-1234-5678')">Apply</button>""",
    )
    seen = []

    def decide(persona, task, screen, image, history):
        seen.append((screen, list(history)))
        if len(history) < 2:
            return click(screen, ["Start", "Apply"][len(history)])
        return {"action": "back"} if len(history) == 2 else stop()

    saved = await run(source, decide)
    assert [s["can_go_back"] for s, _ in seen] == [False, True, True, False]
    assert saved[1][1]["browser_alerts"] == ["Complete details first. [가림]"]
    assert "010-1234" not in str(saved)
    assert "Complete details first" in str(seen[2][1][-1]["browser_alerts"])
    assert "Complete details first" in str(seen[-1][0]["journey_memory"])
    assert saved[2][1]["browser_back"] and saved[2][2]["target"] == "브라우저 뒤로 가기"
    assert saved[3][0]["url"] == "/0.html"
    assert not browser_journey.JourneyMemory().notices


async def test_unobserved_or_replaced_history_entries_do_not_allow_back():
    async with browser.open_page(pages("<title>Home</title>")) as (page, _, _):
        nav = browser_journey.VisitHistory(page)
        assert not await nav.observe()
        await page.evaluate("history.pushState({}, '', '#first')")
        assert await nav.observe()
        await page.evaluate("history.pushState({}, '', '#second')")
        assert not await nav.back()
        assert await nav.observe()
        await page.evaluate("history.pushState({}, '', '#not-seen')")
        await page.evaluate("history.pushState({}, '', '#third')")
        assert not await nav.observe()
        assert not await nav.back()


def test_decision_schema_offers_only_available_navigation(monkeypatch):
    seen = {}

    def fake(system, contents, schema, check, **kwargs):
        seen.update(
            actions=schema["properties"]["action"]["enum"],
            check=check,
            shown=json.loads(contents[0])["current_screen"],
        )
        return {}

    monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(browser, "call_llm", fake)
    screen = {
        "id": "s",
        "elements": [],
        "can_scroll_up": True,
        "can_scroll_down": False,
        "can_go_back": True,
        "viewport": {"width": 390, "height": 844},
    }
    browser.decide_browser({"card_text": "tester"}, "Explore", screen, "", [])
    assert set(seen["actions"]) == {"scroll_up", "back", "abandon"}
    for action in ("scroll_up", "back"):
        args = {"action": action, "observations": [], "target": None}
        assert seen["check"](args) is None
        assert seen["check"]({**args, "target": "pl-1"})
    screen.update(can_scroll_up=False, can_go_back=False)
    browser.decide_browser({"card_text": "tester"}, "Explore", screen, "", [])
    assert seen["actions"] == ["abandon"]


async def test_sandbox_alert_reaches_next_decision_but_protected_confirmation_stays_closed(
    monkeypatch,
):
    from tests.test_snapshots import _web_fixture

    server, url = _web_fixture("""
        <button onclick="alert('Complete the profile before continuing')">Continue</button>
        <button onclick="if(confirm('Delete this item?')) fetch('/remove',{method:'POST'})">
          Review
        </button>
    """)
    monkeypatch.setattr(browser.settings, "sandbox_origins", url)
    steps = []

    def decide(persona, task, screen, image, history):
        steps.append((screen, list(history)))
        if len(history) < 2:
            return click(screen, ["Continue", "Review"][len(history)])
        return stop()

    try:
        saved = await run({"kind": "web", "url": url}, decide)
    finally:
        server.shutdown()
    assert "Complete the profile" in str(steps[1][0]["journey_memory"])
    assert saved[0][1]["browser_alerts"] == ["Complete the profile before continuing"]
    assert saved[1][1]["browser_confirmation"]["status"] == "blocked"
    assert not saved[1][1].get("browser_alerts") and not server.write_requests


def test_memory_does_not_expose_credentials_or_invent_actions():
    memory = browser_journey.JourneyMemory()
    memory.private.add("test-private-id")
    screen = {
        "id": "first",
        "visible_messages": ["test-private-id 계정에서 먼저 인증해 주세요."],
        "elements": [
            {"kind": "button", "text": "한 번 본 메뉴", "id": "one", "in_view": True},
            {"kind": "button", "text": "안 보이는 메뉴", "id": "two", "in_view": False},
        ],
    }
    first = memory.view(screen, 0)
    memory.after({"observations": [{"polarity": "issue", "note": "설명이 작아요"}]}, 0)
    current = memory.view({"id": "second", "elements": []}, 1)
    assert "test-private-id" not in str([first, current])
    assert current["elements"] == []
    assert current["journey_memory"]["previously_seen_controls"] == ["한 번 본 메뉴"]
    assert current["journey_memory"]["recent_reactions"] == ["설명이 작아요"]
    assert "먼저 인증" in str(current)


def test_returning_to_a_screen_recalls_only_its_own_choices():
    memory = browser_journey.JourneyMemory()
    memory.private.update({"private", "private  account"})
    screen = {
        "id": "a",
        "elements": [{"text": "Close\nwindow", "id": "one", "kind": "button", "in_view": True}],
    }
    memory.view(screen, 0)
    memory.view({"id": "b", "elements": []}, 1)
    history = [
        {"screen_id": "a", "target": "Close\nwindow", "action": "click"},
        {"screen_id": "b", "target": "Open", "action": "click"},
    ]
    m = memory.view(screen, 2, history)["journey_memory"]
    assert m["tried_here"] == [{"action": "click", "target": "Close window"}]
    assert not m["previously_seen_controls"] and not m["same_as_previous"]
    assert browser_journey.public_notice("private account", memory.private) == "[가림]"
