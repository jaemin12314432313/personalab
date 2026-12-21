"""Free browser regression check. No API key, no actual run."""

from install import RT
from preset import inputs

# Expected output for the full test site. Never used by the application.
EXPECTED = ['사진으로 상품 등록', '등록 상품 목록 확인', '등록 상품 상세 확인', '상품 정보 수정', '상품 삭제', '상품 사진 다시 스캔', '상품 사진 삭제', '가게 정보 확인', '점포 상세 정보 수정', '점포 위치 등록', '영업시간 설정', '주요 판매 품목 선택', '내 정보 관리', '로그아웃', '계정 정보 수정', '레시피 추천 확인', '재료 위치 확인']


async def check_workspace(page, ui, api, caps, *, direct_url=None, group=5):
    config, panel, tags = inputs(group)
    names = EXPECTED
    page.on("pageerror", lambda e: print("Page error", str(e)[:150]))
    page.on(
        "response",
        lambda r: print(r.status, r.url.split("?")[0]) if r.status >= 400 else None,
    )
    if not direct_url:
        await page.route(
            "**/api/capabilities",
            lambda r: r.fulfill(
                json={**caps, "llm_ready": True, "persona_transmission_allowed": True}
            ),
        )
    await page.route("**/runs", lambda r: r.abort())
    await page.set_viewport_size({"width": 1480, "height": 940})
    page.set_default_timeout(12000)
    try:
        await page.goto(ui + "/#workspace")
        await page.locator(".ws-home-new:visible").first.click()
        await page.locator("input:focus").fill("마켓로그")
        await page.get_by_role("button", name="만들기", exact=True).click()
        await page.wait_for_url("**/#product")
        print("New project from workspace")
        async with page.expect_response("**/sources/web", timeout=65000) as pending:
            if direct_url:
                assert not await page.locator("#connectTeam").count()
                await page.locator("#sourceUrl").fill(direct_url)
                await page.locator("#connectWeb").click()
            else:
                await page.locator("#connectTeam").click()
        response = await pending.value
        assert response.ok, response.status
        data = await response.json()
        sid = data["study_id"]
        if direct_url:
            assert data["source"]["local_run"] == {"model": "gpt-6.2-sol", "limit": 3}
        else:
            assert data["source"]["inspection"]["authenticated"]
        assert data["source"]["team_setup"]
        assert data["scope"]["audience"]["requested_count"] == 3
        print("Login and source OK", sid)
        await page.locator("#v-product [data-step-next]").click()
        await page.wait_for_url("**/#source-review")
        await page.locator("[data-feature-name]").first.wait_for(timeout=390000)
        checked = await page.locator("[data-feature-name]:checked").count()
        print("Checked", checked)
        assert checked == 17
        await page.locator("#sourceReviewContinue").click()
        for step in ("panel", "personas", "scope"):
            await page.wait_for_url("**/#" + step)
            await page.wait_for_timeout(900)
            print(step)
            await page.locator("#panelContinue").click()
        await page.wait_for_url("**/#run")
        await page.wait_for_timeout(800)
        await page.screenshot(path=RT / "check.png")
        if direct_url:
            assert "gpt-6.2-sol" in await page.locator("#llmNotice").inner_text()
            page.once("dialog", lambda d: d.accept())
        async with page.expect_request(f"**/studies/{sid}/runs") as pending:
            await page.locator("#startRun").click()
        expected = {"mode": "act"}
        if direct_url:
            expected["confirm_local_marketlog"] = True
        assert (await pending.value).post_data_json == expected
        report = await (await page.request.get(f"{api}/studies/{sid}")).json()
        flow = await (await page.request.get(f"{api}/studies/{sid}/workflow")).json()
        scope, source = flow["scope"], flow["source"]
        assert not report["runs"] and report["product"] is None
        assert source["test_photo"]["size"] == 103264
        selected = source["site_map"]["feature_review"]["selected"]
        review = source["site_map"]["feature_review"]
        assert review["engine"] in {"ai", "rules", "fallback"}
        assert all(i["url"] and i["label"] for i in review["items"])
        assert set(names) == set(selected) and selected == scope["priorities"], selected
        assert all(n in report["task"]["description"] for n in names)
        people = [p["attributes"] for p in report["personas"]]
        assert [a["source"]["persona_id"] for a in people] == tags
        # The public API returns a short display profile. Compare full model input locally.
        from app.core.db import SessionLocal
        from app.repositories.study import list_personas

        async with SessionLocal() as session:
            rows = await list_personas(session, sid)
        for tag, row in zip(tags, rows, strict=True):
            attrs = row.attributes_json
            assert attrs["source"]["persona_id"] == tag
            ref = next(
                i["attributes_json"]
                for i in panel["entries"]
                if i["source_persona_id"] == tag
            )
            for k in ("profile", "traits", "card_text"):
                assert attrs[k] == ref[k], k
        for k, value in config.items():
            if k == "audience":
                for key, text in value.items():
                    assert scope[k][key] == text, key
            else:
                assert scope[k] == value, k
        print(
            "Manual UI OK: 17 features, 3 profiles, photo, location and task. Run blocked."
        )
    finally:
        await page.screenshot(path=RT / "last-web.png")
