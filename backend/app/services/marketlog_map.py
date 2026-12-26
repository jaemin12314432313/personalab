"""Verify the local rehearsal map in an isolated browser without saving a pin."""

import asyncio
import re


async def check_picker(page, observe):
    page.set_default_timeout(15000)
    await page.locator("button:visible").filter(has_text="내 정보").last.click()
    editor = page.get_by_role("button", name="점포 상세 정보 수정")
    register = page.get_by_text("지도에서 점포 위치 등록하기", exact=True)
    await editor.or_(register).first.wait_for()
    if not await register.is_visible():
        await editor.click()
    await (
        page.locator("[role=button]:visible, button:visible")
        .filter(has_text=re.compile("지도 수정|지도에서 점포 위치 등록하기"))
        .last.click()
    )
    await page.get_by_role("button", name="지도 확대").wait_for()
    # Loaded SDK alone is insufficient. Require a rendered tile and an agent-visible surface.
    for _ in range(20):
        frame = await observe(page)
        target = next((e for e in frame["elements"] if e.get("map_surface")), None)
        if target:
            break
        await asyncio.sleep(0.25)
    if not target:
        raise ValueError("Missing interactive map")
    surface = page.locator(f'[data-personalab-element="{target["id"]}"]')
    await page.wait_for_function(
        """selector =>
        [...document.querySelectorAll(selector + ' img')].some(img => img.complete
            && img.naturalWidth >= 128 && img.getBoundingClientRect().width >= 100
            && /naver/.test(img.src))""",
        arg=f'[data-personalab-element="{target["id"]}"]',
    )
    box = await surface.bounding_box()
    if not box:
        raise ValueError("Map hidden")
    coord = page.get_by_text(re.compile(r"위도 .*경도"))
    before = await coord.first.inner_text() if await coord.count() else ""
    await surface.click(position={"x": box["width"] * 0.40, "y": box["height"] * 0.55})
    await page.wait_for_function(
        """previous => document.body.innerText.split('\\n')
        .some(s=>/위도 .*경도/.test(s) && s.trim()!==previous)""",
        arg=before.strip(),
    )
    if not await page.get_by_role("button", name=re.compile("이 위치로 등록하기")).is_enabled():
        raise ValueError("Pin selection failed")


async def verify_map(source, study_id):
    from app.services import browser, marketlog_fixture, team_workspace

    if not (marketlog_fixture.verified(source) or team_workspace.matches(source)):
        return
    try:
        with browser.session_for(study_id):
            if not browser.session_active():
                raise ValueError("Missing test session")
            async with browser.open_page(source, "mobile", navigation_timeout_ms=55000) as (
                page,
                _,
                _,
            ):
                await check_picker(page, browser.observe_structure)
    except (browser.BrowserError, ValueError) as error:
        raise ValueError(
            "마켓로그 점포 위치 선택을 확인하지 못해 실행을 중단했어요. "
            "네이버 지도 키와 등록 주소를 확인하고 판매자 계정을 다시 연결해 주세요."
        ) from error
