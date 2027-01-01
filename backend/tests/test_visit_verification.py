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


async def test_native_validation_identifies_field_without_recording_value():
    def decide(persona, task, s, image, h):
        if not h:
            assert "form_feedback" not in s
            return click(s, "Save")
        field = next(e for e in s["elements"] if e["kind"] == "input")
        assert s["form_feedback"] == {"상태": "필수 입력 누락", "오류 표시 대상": field["id"]}
        return stop()

    await run(
        pages('<form><input placeholder="Origin" required><button>Save</button></form>'), decide
    )


def test_hidden_validation_uses_only_an_already_seen_label():
    from app.services.browser_journey import JourneyMemory

    m = JourneyMemory()
    field = dict(
        id="f", kind="input", in_view=False, text="Origin", rect={"y": 0}, invalid_focus="missing"
    )
    page = dict(id="a", viewport={"height": 800}, elements=[field])
    assert m.view(page, 0)["form_feedback"] == {"상태": "필수 입력 누락", "위치": "위쪽에 가려짐"}
    m.view(dict(page, elements=[dict(field, in_view=True)]), 1)
    assert m.view(page, 2)["form_feedback"]["앞서 본 항목"] == "Origin"


def test_navigation_recall_resolves_only_a_current_visible_menu():
    from app.services.browser_journey import JourneyMemory

    m = JourneyMemory()
    msg = "점포 정보 저장 완료 · 홈에서 점포 상품 등록을 열어 주세요."
    button = dict(id="old", kind="button", text="홈", nav_kind="global", in_view=True)
    view = dict(id="s", elements=[button], visible_messages=[msg])
    first = m.view(view, 1)["journey_memory"]["navigation_notice"]
    assert first["visible_target"] == "old"
    other = dict(view, elements=[dict(button, id="new")], visible_messages=[])
    assert m.view(other, 2)["journey_memory"]["navigation_notice"]["visible_target"] == "new"
    assert (
        "navigation_notice"
        not in m.view(other, 3, [dict(target="홈", action="click")])["journey_memory"]
    )
    m.view(view, 4)
    hidden = dict(view, elements=[dict(button, in_view=False)])
    assert "navigation_notice" not in m.view(hidden, 5)["journey_memory"]


async def test_busy_signup_button_settles_before_observation():
    source = pages("<button disabled>가입 처리 중...</button><button>돌아가기</button>")
    async with browser.open_page(source, "mobile") as (page, _, _):
        await page.evaluate("""() => {setTimeout(() => {
           document.body.innerHTML='<button>가입 완료</button><button disabled>비활성</button>';
        }, 900)}""")
        await browser.settle(page)
        assert await page.get_by_text("가입 완료").is_visible()


async def test_example_store_name_is_not_shared_between_sellers(monkeypatch):
    monkeypatch.setattr(browser, "is_authorized_test_source", lambda _: True)
    source = pages('<div><label>상호명</label><input type="text" placeholder="예: ABC"></div>')
    async with browser.open_page(source, "mobile") as (page, _, _):
        screen, _ = await browser.observe(page, read_messages=True)
    key = browser.signup_field(screen["elements"][0])
    assert key == "shop_name"
    scope = {"scenario": "판매자 회원가입 후 상품 등록"}
    assert browser.signup_inputs(source, scope)[key] != browser.signup_inputs(source, scope)[key]
    assert key not in browser.signup_inputs(source, dict(scope, focus="상호명은 가나다로 등록"))
    assert browser.signup_field({"type": "text", "text": "상품명"}) is None
