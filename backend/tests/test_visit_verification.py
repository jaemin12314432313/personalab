from types import SimpleNamespace

import pytest

from app.schemas.report import FollowupCheck
from app.services import browser, evidence_rules
from tests.test_browser_journey import click, pages, run, stop


@pytest.mark.parametrize(
    "enabled,code,expected",
    [
        (False, "NAVIGATION_LOST", 0),
        (True, "PRIVACY", 0),
        (True, "NAVIGATION_LOST", 1),
    ],
)
async def test_optional_followup_keeps_original_exit(monkeypatch, enabled, code, expected):
    monkeypatch.setattr(browser, "is_authorized_test_source", lambda _: True)
    source = pages("<button onclick=\"this.innerText='Finished'\">Check</button>")
    check = FollowupCheck(persona_id=9, exit_turn=0)
    saved = []

    async def save(turn, screen, image, action, row):
        saved.append(action)

    async def cancel():
        return False

    def decide(persona, task, s, image, h):
        if not s.get("verification_only"):
            return dict(stop(), drop_reason=code, reason="길을 잃었다")
        if not h:
            return click(s, "Check")
        assert "Finished" in str(s["elements"])
        return stop()

    rows = await browser.explore(
        source,
        {"exploration": "site", "verify_after_exit": enabled},
        {},
        "test",
        5,
        save,
        cancel,
        decide=decide,
        allow_revisit=True,
        followup=check,
    )
    assert len(rows) == len(saved) == 1
    assert saved[0]["drop_reason"] == code and rows[0]["action"] == "abandon"
    assert check.actions == expected


async def test_verification_disconnect_preserves_exit_and_respects_cancellation():
    check = FollowupCheck(persona_id=9, exit_turn=0)
    with pytest.raises(browser.BrowserError):
        async with browser._preserve_exit(check):
            raise browser.BrowserError("before exit")
    check.exit_turn = 3
    async with browser._preserve_exit(check):
        raise browser.BrowserError("closed after exit")
    assert check.status == "브라우저 오류"
    with pytest.raises(browser.BrowserCancelled):
        async with browser._preserve_exit(check):
            raise browser.BrowserCancelled("cancel")


async def test_icon_names_are_not_rendered_words():
    def decide(persona, task, s, image, h):
        button = s["elements"][0]
        assert button["icon_only"] and button["text"] == "닫기 아이콘"
        return stop()

    await run(
        pages('<button><span class="material-symbols-outlined">close</span></button>'), decide
    )
    assert evidence_rules.evidence_gap(
        SimpleNamespace(title="닫기 안내"), SimpleNamespace(icon_only=True), "영어라서 어렵다"
    )


def test_menu_values_and_map_bounds():
    opts = [{"value": "x", "text": "선택 항목"}]
    assert browser.menu_option(opts, "선택항목") == "x"
    assert browser.menu_option(opts * 2, "선택항목") is None
    assert browser.menu_option(opts, "임의 항목") is None
    assert browser.map_point("37, 50") == (37, 50)
    assert browser.map_point("0,100") is None


async def test_distinct_search_values_get_independent_revisit_counters(monkeypatch):
    monkeypatch.setattr(browser, "is_authorized_test_source", lambda _: True)

    def decide(persona, task, s, image, h):
        return dict(
            action="fill", target=s["elements"][0]["id"], value="city" + str(min(4, len(h)))
        )

    saved = await run(pages('<input type="search">'), decide, turns=12)
    assert len(saved) == 9 and saved[-1][1]["drop_reason"] == "NAVIGATION_LOST"
    assert "city" not in str(saved)
