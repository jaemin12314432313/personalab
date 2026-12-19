import base64
import socket

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.studies import run_launcher
from app.api.workflow import exploration_launcher
from app.core.config import settings
from app.core.db import get_session
from app.main import app
from app.repositories import run as run_repo
from app.repositories import study as study_repo
from app.repositories import workflow as repo
from app.services import browser

HTML = (
    '<html lang="ko"><head><title>가상 화면 점검</title></head><body><h1>시작 화면</h1><a '
    'href="done.html">결과 보기</a><input aria-label="이름" /></body></html>'
)
DONE = "<html><head><title>완료 화면</title></head><body><h1>점검 완료</h1></body></html>"


def bundle():
    return {
        "kind": "html",
        "entry": "index.html",
        "files": [
            {"path": name, "data": base64.b64encode(content.encode()).decode()}
            for name, content in [("index.html", HTML), ("done.html", DONE)]
        ],
    }


async def test_locked_field_evidence_is_visible_value_free_and_not_a_fill_target(monkeypatch):
    async with browser.open_page(bundle(), "mobile") as (page, _, _):
        await page.set_content("""
        <label>상품명 *</label><input value="private-value" disabled><br>
        <label for="n">수량</label><input readonly id="n" value="77777"><br>
        <label>암호</label><input type="password" disabled><br>
        <fieldset disabled><label>기준일</label><input></fieldset>
        <div hidden><label>가려짐</label><input disabled></div>
        <div style="height:150vh"></div><label>아래</label><input disabled>
        """)
        screen = await browser.observe_structure(page, read_messages=True)
        assert screen["locked_fields"] == [
            {"label": "상품명", "state": "disabled"},
            {"label": "수량", "state": "readonly"},
            {"label": "기준일", "state": "disabled"},
        ]
        assert "private-value" not in str(screen) and "77777" not in str(screen)
        assert [e["text"] for e in screen["elements"]] == ["수량"]
        assert screen["elements"][0]["read_only"]
        seen = {}

        def fake(system, contents, schema, *args, **kwargs):
            seen.update(schema["properties"])
            return {}

        monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
        monkeypatch.setattr(browser, "call_llm", fake)
        monkeypatch.setattr(browser, "image_part", lambda _: {"type": "input_image"})
        browser.decide_browser({"card_text": "가상"}, "테스트", screen, "img", [])
        assert "fill" not in seen["action"]["enum"]
        await page.locator("#n").evaluate("e => e.readOnly = false")
        updated = await browser.observe_structure(page, read_messages=True)
        assert updated["id"] != screen["id"]
        assert not any(f["label"] == "수량" for f in updated["locked_fields"])


async def test_open_page_separates_runtime_failure_from_navigation():
    with pytest.raises(browser.BrowserError, match="화면을 연 뒤") as failure:
        async with browser.open_page(bundle(), "mobile"):
            raise RuntimeError("private data")
    assert "private data" not in str(failure.value)


async def test_real_html_observation_and_scoped_navigation_without_model():
    source = bundle()
    preview = await browser.inspect(source, "desktop")
    assert preview["title"] == "가상 화면 점검"
    assert preview["preview"].startswith("data:image/jpeg;base64,")
    assert preview["suggestions"][0]["url"] == "/done.html"
    saved = []

    async def save(*args):
        saved.append(args)

    async def cancelled():
        return False

    def decide(persona, task, screen, image, history):
        target = next(e for e in screen["elements"] if e["text"] == "결과 보기")
        return {
            "action": "click",
            "target": target["id"],
            "value": None,
            "drop_reason": None,
            "reason": "검증용 가상 판단",
        }

    rows = await browser.explore(
        source,
        {"viewport": "desktop", "goal_url": "/done.html"},
        {"card_text": "원본 카드가 아닌 단위 검증용 가상 인물"},
        "완료 화면 열기",
        3,
        save,
        cancelled,
        decide,
    )
    assert [r["action"] for r in rows] == ["click", "complete"]
    assert len(saved) == 2 and "점검 완료" in saved[-1][1]["description"]
    assert saved[0][2].startswith("data:image/jpeg;base64,")


async def test_browser_cancellation_never_calls_model():
    async def cancelled():
        return True

    async def save(*a):
        pytest.fail("Cancellation must happen before observation")

    def decide(*a):
        pytest.fail("No model after cancellation")

    with pytest.raises(browser.BrowserCancelled):
        await browser.explore(
            bundle(),
            {"viewport": "mobile", "goal_url": "/done.html"},
            {"card_text": "가상"},
            "검증",
            3,
            save,
            cancelled,
            decide,
        )


async def test_browser_loop_and_turn_guards():
    async def cancelled():
        return False

    async def save(*a):
        pass

    def stay(persona, task, screen, image, history):
        return {
            "action": "scroll",
            "target": None,
            "value": None,
            "drop_reason": None,
            "reason": "가상 스크롤",
        }

    rows = await browser.explore(
        bundle(),
        {"goal_url": "/missing.html"},
        {"card_text": "가상"},
        "검증",
        3,
        save,
        cancelled,
        stay,
    )
    assert rows[-1]["drop_reason"] == "NAVIGATION_LOST"
    rows = await browser.explore(
        bundle(),
        {"goal_url": "/missing.html"},
        {"card_text": "가상"},
        "검증",
        0,
        save,
        cancelled,
        stay,
    )
    assert rows[-1]["drop_reason"] == "MAX_TURNS"

    def abandon(*args):
        return {
            "action": "abandon",
            "target": None,
            "value": None,
            "drop_reason": "PRIVACY",
            "reason": "검증용 중단",
        }

    rows = await browser.explore(
        bundle(), {}, {"card_text": "가상"}, "검증", 3, save, cancelled, abandon
    )
    assert rows[-1]["action"] == "abandon" and rows[-1]["drop_reason"] == "PRIVACY"


async def test_source_validation_blocks_private_targets_and_bad_files(monkeypatch):
    monkeypatch.setattr(settings, "local_tools_enabled", False)
    for url in [
        "http://127.0.0.1:8000/",
        "file:///C:/secrets",
        "http://user:pass@example.com",
        "http://169.254.169.254/",
    ]:
        with pytest.raises(browser.BrowserError):
            await browser.validate_url(url)
    for name in ["../index.html", "/index.html", "C:/index.html", "run.exe"]:
        with pytest.raises(browser.BrowserError):
            browser.decode_files([{"path": name, "data": "YQ=="}], name)


@pytest.fixture
async def client(session, monkeypatch):
    monkeypatch.setattr(settings, "allow_persona_transmission", False)
    app.dependency_overrides[get_session] = lambda: session

    async def queue_only(*args):
        pass

    app.dependency_overrides[exploration_launcher] = lambda: queue_only
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
            headers={"X-Requested-With": "PersonaLab"},
        ) as c:
            assert (
                await c.post(
                    "/auth/register",
                    json={"email": "workflow-check@example.com", "password": "1234"},
                )
            ).status_code == 201
            yield c
    finally:
        app.dependency_overrides.clear()


async def test_saved_marketlog_is_one_project_with_an_editable_second_round(client):
    url = "/studies/samples/marketlog"
    first = (await client.post(url)).json()
    assert first["status"] == "done" and first["saved_sample"] == "marketlog"
    assert (await client.post(url)).json()["id"] == first["id"]
    second = await client.post(
        f"/studies/{first['id']}/revisions", json={"carry": False, "note": "화면 수정"}
    )
    assert second.status_code == 201
    assert (await client.post(url)).json()["id"] == first["id"]
    rows = sorted((await client.get("/studies")).json(), key=lambda row: row["revision"])
    assert len(rows) == 2
    assert rows[0]["saved_sample"] == "marketlog"
    assert rows[1]["status"] == "draft" and not rows[1]["saved_sample"]
    assert rows[1]["root_study_id"] == rows[0]["id"]
    assert rows[1]["revision"] == 2 and rows[1]["product_id"] == first["product_id"]
    assert rows[1]["round_note"] == "화면 수정"
    assert not (await client.get(f"/studies/{rows[1]['id']}")).json()["runs"]


async def test_authenticated_source_revisions_and_frozen_evidence(client, session, monkeypatch):
    sid = (await client.post("/studies", json={"name": "회차 검증"})).json()["id"]
    source = bundle()
    body = {k: source[k] for k in ("files", "entry")}
    response = await client.post(f"/studies/{sid}/sources/html", json=body)
    assert response.status_code == 200, response.text
    saved = response.json()
    assert saved["source"]["kind"] == "html" and "files" not in saved["source"]
    scope = {
        "mode": "focused",
        "focus": "안내 확인",
        "goal_url": "/done.html",
        "viewport": "desktop",
        "scenario": "완료 화면 보기",
    }
    assert (await client.post(f"/studies/{sid}/workflow", json={"scope": scope})).status_code == 200
    await study_repo.set_product(session, sid, "제품\n화면 검증", ["이동"], "")
    await study_repo.replace_personas(
        session,
        sid,
        [
            {
                "card_text": "가상의 테스트 인물",
                "profile": {"age": 30, "job_group": "검증"},
                "traits": {},
                "source": {"persona_id": "FIXTURE"},
            }
        ],
    )
    assert (await client.post(f"/studies/{sid}/runs", json={"mode": "act"})).status_code == 409
    run = await run_repo.create_run(session, sid, "act")
    await run_repo.set_run_state(session, run, status="done", progress=1)
    assert (await client.post(f"/studies/{sid}/workflow", json={"scope": scope})).status_code == 409
    child = (await client.post(f"/studies/{sid}/revisions", json={})).json()["id"]
    rows = (await client.get(f"/studies/{child}/revisions")).json()
    assert [r["revision"] for r in rows] == [2, 1]
    assert len((await client.get(f"/studies/{child}")).json()["personas"]) == 1
    assert (await client.get(f"/studies/{child}")).json()["runs"] == []
    assert (await client.get(f"/studies/{child}/workflow")).json()["root_study_id"] == sid
    # 수정 회차는 화면을 다시 받아야 하고, 다시 받아도 이전 회차의 탐색 범위는 그대로 이어진다
    carried = (await client.get(f"/studies/{child}/workflow")).json()
    assert carried["source"]["needs_reconnect"] is True
    redo = await client.post(f"/studies/{child}/sources/recapture")
    assert redo.status_code == 200, redo.text
    assert (
        "needs_reconnect" not in redo.json()["source"]
        and redo.json()["scope"]["focus"] == "안내 확인"
        and redo.json()["screens"]
    )
    assert (
        await client.post(f"/studies/{sid}/sources/recapture")
    ).status_code == 409  # 실행한 회차는 다시 연결할 수 없다
    renamed = await client.post(f"/studies/{child}/name", json={"name": "바뀐 테스트 이름"})
    assert renamed.status_code == 200 and renamed.json()["name"] == "바뀐 테스트 이름"
    assert (
        await client.post(f"/studies/{sid}/name", json={"name": "기록 변경 금지"})
    ).status_code == 409
    persona = (await study_repo.list_personas(session, sid))[0]
    await repo.add_evidence(
        session,
        run.id,
        persona.id,
        0,
        saved["screens"][0],
        saved["source"]["preview"],
        {"action": "complete"},
    )
    evidence = (await client.get(f"/runs/{run.id}/evidence")).json()[0]
    image = await client.get(evidence["image"].removeprefix("/api"))
    assert image.status_code == 200 and image.headers["content-type"] == "image/jpeg"
    assert image.headers["cache-control"] == "private, no-store"
    pending = await run_repo.create_run(session, child, "act")
    assert (await client.post(f"/runs/{pending.id}/cancel", json={})).json()[
        "cancel_requested"
    ] is True
    await client.post("/auth/logout", json={})
    await client.post(
        "/auth/register", json={"email": "workflow-other@example.com", "password": "1234"}
    )
    for path in [
        f"/studies/{sid}/workflow",
        f"/studies/{sid}/revisions",
        f"/runs/{pending.id}/evidence",
        f"/runs/{pending.id}/control",
        evidence["image"].removeprefix("/api"),
    ]:
        assert (await client.get(path)).status_code == 404
    assert (await client.post(f"/studies/{sid}/revisions", json={})).status_code == 404
    assert (await client.post(f"/runs/{pending.id}/cancel", json={})).status_code == 404


async def test_runner_stores_browser_evidence_report_and_scoped_interview(
    client, session, monkeypatch
):
    from app.repositories import interview as interview_repo
    from app.services import runner

    # 실제 패널이나 외부 모델을 사용하지 않는 독립 가상 데이터 경로다.
    sid = (await client.post("/studies", json={"name": "브라우저 실행 연결 점검"})).json()["id"]
    source = bundle()
    response = await client.post(
        f"/studies/{sid}/sources/html", json={"files": source["files"], "entry": source["entry"]}
    )
    assert response.status_code == 200
    await study_repo.set_product(session, sid, "가상 화면", ["이동"], "")
    await study_repo.replace_personas(
        session,
        sid,
        [
            {
                "card_text": "자체 검증용 가상 인물",
                "profile": {"age": 30},
                "traits": {},
                "source": {"persona_id": "FIXTURE"},
            }
        ],
    )
    persona = (await study_repo.list_personas(session, sid))[0]
    assert (
        await client.post(
            f"/studies/{sid}/workflow",
            json={"scope": {"exploration": "journey", "goal_url": "/done.html"}},
        )
    ).status_code == 200
    run = await run_repo.create_run(session, sid, "act")
    original = browser.explore

    def decide(persona, task, screen, image, history):
        element = next(e for e in screen["elements"] if e["text"] == "결과 보기")
        return {
            "action": "click",
            "target": element["id"],
            "value": None,
            "drop_reason": None,
            "reason": "가상 인물이 완료 화면을 선택한 검증 기록",
        }

    async def simulated(*args, **kw):
        return await original(*args, decide=decide, **kw)

    monkeypatch.setattr(runner, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(browser, "explore", simulated)
    monkeypatch.setattr(browser, "call_llm", lambda *a, **kw: pytest.fail("외부 모델 호출 금지"))
    await runner.execute_run(session, run.id)
    assert (await run_repo.get_run(session, run.id)).status == "done"
    evidence = (await client.get(f"/runs/{run.id}/evidence")).json()
    assert len(evidence) == 2 and evidence[-1]["screen"]["label"] == "완료 화면"
    res = await client.get(f"/runs/{run.id}/evidence", params={"after": evidence[0]["id"]})
    assert res.json() == evidence[1:]
    capture = await client.get(evidence[-1]["image"].removeprefix("/api"))
    assert capture.headers["content-type"] == "image/jpeg"
    assert capture.content.startswith(b"\xff\xd8")
    report = (await client.get(f"/runs/{run.id}/report")).json()
    assert report["results"][0]["act"]["end"]["result"] == "complete"
    owner = (await client.get("/auth/me")).json()["id"]
    context = await interview_repo.context(session, run.id, persona.id, owner)
    assert any(s["label"] == "완료 화면" for s in context["screens"])
    answer = await client.post(
        f"/runs/{run.id}/personas/{persona.id}/interview",
        json={"question": "어느 화면을 보았나요?", "mode": "records"},
    )
    assert answer.status_code == 201 and answer.json()["evidence"]
    assert (
        await client.post(
            f"/runs/{run.id}/personas/{persona.id}/interview",
            json={"question": "왜?", "mode": "llm"},
        )
    ).status_code == 409


@pytest.mark.parametrize("product_kind", ["ios", "android"])
async def test_app_html_inspects_mobile_and_preserves_kind_in_revision(
    client, product_kind, monkeypatch
):
    sid = (await client.post("/studies", json={"name": "App prototype fixture"})).json()["id"]
    source = bundle()
    observed_viewports = []
    inspect = browser.inspect

    async def record_viewport(source, viewport):
        observed_viewports.append(viewport)
        return await inspect(source, viewport)

    monkeypatch.setattr(browser, "inspect", record_viewport)
    response = await client.post(
        f"/studies/{sid}/sources/html",
        json={
            "files": source["files"],
            "entry": source["entry"],
            "product_kind": product_kind,
            "viewport": "desktop",
        },
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert observed_viewports == ["mobile"]
    assert result["source"]["kind"] == "html" and result["source"]["preview"].startswith(
        "data:image/jpeg;base64,"
    )
    assert (
        result["scope"]["product_kind"] == product_kind and result["scope"]["viewport"] == "mobile"
    )
    scope = {**result["scope"], "viewport": "desktop", "goal_url": "/done.html"}
    updated = (await client.post(f"/studies/{sid}/workflow", json={"scope": scope})).json()
    assert updated["scope"]["viewport"] == "mobile"
    child = (await client.post(f"/studies/{sid}/revisions", json={})).json()["id"]
    copied = (await client.get(f"/studies/{child}/workflow")).json()
    assert copied["scope"] == updated["scope"] and copied["source"]["kind"] == "html"


async def test_source_inspection_reports_observed_structure_and_missing_content_without_input_values():  # noqa: E501
    html = (
        '<html lang="ko"><title>예약 관리</title><body><header><nav aria-label="주 메뉴"><a '
        'href="done.html">예약 확인</a></nav></header><main><h1>예약 관리</h1><h2>이름 '
        '입력</h2><input aria-label="이름" '
        'value="DO_NOT_EXPOSE_FIELD_VALUE"><button>다음</button><img src="missing.png" '
        'width="40" height="40"><iframe src="done.html" title="별도 화면" width="100" '
        'height="60"></iframe></main><footer>문의</footer></body></html>'
    )
    source = bundle()
    source["files"][0]["data"] = base64.b64encode(html.encode()).decode()
    result = await browser.inspect(source, "mobile")
    meta = result["inspection"]
    assert meta["viewport"] == {"width": 390, "height": 844}
    assert [h["text"] for h in meta["headings"]] == ["예약 관리", "이름 입력"]
    assert {landmark["role"] for landmark in meta["landmarks"]} == {
        "banner",
        "navigation",
        "main",
        "contentinfo",
    }
    assert meta["element_count"] == 3 and meta["elements_truncated"] is False
    assert (
        meta["image_count"] == 1 and meta["unloaded_image_count"] == 1 and meta["frame_count"] == 1
    )
    assert meta["html_documents"] == ["index.html", "done.html"] and meta["captured_at"]
    link = next(e for e in result["observed_screen"]["elements"] if e.get("href"))
    assert link["href"] == "/done.html"
    import json

    assert "DO_NOT_EXPOSE_FIELD_VALUE" not in json.dumps(meta) + json.dumps(
        result["observed_screen"]
    )
    assert "127.0.0.1" not in json.dumps(result["observed_screen"])


async def test_inspection_reports_element_limit_without_changing_actor_limits(monkeypatch):
    monkeypatch.setattr(browser, "BROWSER_MAX_ELEMENTS", 2)
    source = bundle()
    source["files"][0]["data"] = base64.b64encode(
        b"<html><title>Limits</title><body><button>A</button><button>B</button><button>C</button></body></html>"
    ).decode()
    result = await browser.inspect(source, "desktop")
    assert (
        result["inspection"]["element_count"] == 3
        and result["inspection"]["elements_truncated"] is True
    )
    assert len(result["observed_screen"]["elements"]) == 2


async def test_native_menu_uses_explicit_option_even_when_value_differs_from_label(monkeypatch):
    def respond(system, contents, schema, check, **kwargs):
        option = schema["properties"]["target"]["enum"][0]
        assert option.endswith(":o1")
        decision = {
            "target": option.split(":")[0],
            "action": "click",
            "observations": [],
            "drop_reason": None,
            "value": None,
        }
        assert check(decision)
        decision.update(action="fill", value="없는 지역")
        assert check(decision)
        decision["value"] = "광주"
        assert check(decision) is None
        assert decision["value"] == "gwangju"
        # 메뉴 자체와 달리 옵션 target은 클릭만으로 선택된다. 다른 값과 섞어 보내면 거절한다.
        decision.update(action="click", target=option, value="서울")
        assert check(decision)
        decision.update(action="click", target=option, value=None)
        assert check(decision) is None
        assert decision["action"] == "fill" and decision["value"] == "gwangju"
        return decision

    monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(browser, "call_llm", respond)
    async with browser.open_page(bundle(), "mobile") as (page, _, _):
        await page.set_content("""
            <select aria-label="지역"><option value="seoul">서울</option>
            <option value="gwangju">광주</option></select>""")
        screen = await browser.observe_structure(page)
        decision = browser.decide_browser({"card_text": "가상"}, "지역 선택", screen, "", [])
        await browser.act(page, screen, decision)
        assert await page.locator("select").input_value() == "gwangju"


async def test_checkbox_selection_and_history_are_real_observed_states():
    html = """<meta charset="utf-8"><title>입력 검증</title><input type="checkbox" aria-label="안내 확인"><select aria-label="분류"><option value="a">전체</option><option value="b">책</option></select><a href="done.html">완료</a>"""  # noqa: E501
    source = bundle()
    source["files"][0]["data"] = base64.b64encode(html.encode()).decode()
    histories = []
    saved = []

    def decide(persona, task, screen, image, history):
        histories.append(list(history))
        elements = screen["elements"]
        checkbox = next(e for e in elements if e["type"] == "checkbox")
        selector = next(e for e in elements if e["kind"] == "select")
        if not checkbox["checked"]:
            target = checkbox
            action = "click"
            value = None
        elif selector["selected_options"] != ["b"]:
            target = selector
            action = "fill"
            value = "b"
        else:
            target = next(e for e in elements if e["text"] == "완료")
            action = "click"
            value = None
        return {
            "action": action,
            "target": target["id"],
            "value": value,
            "reason": "가상 상태 검증",
            "drop_reason": None,
        }

    async def save(*args):
        saved.append(args)

    async def cancelled():
        return False

    rows = await browser.explore(
        source,
        {"goal_url": "/done.html"},
        {"card_text": "단위 검증용"},
        "입력",
        3,
        save,
        cancelled,
        decide,
    )
    assert [r["action"] for r in rows] == ["click", "fill", "click", "complete"]
    assert histories[1][0]["action"] == "click" and histories[2][1]["target"] == "분류"
    assert saved[0][1]["viewport"] == {"width": 1365, "height": 900}
    assert saved[0][1]["elements"][0]["rect"]["width"] > 0


def test_scope_accepts_bounded_saved_turn_limit():
    from pydantic import ValidationError

    from app.schemas.workflow import ScopeIn

    assert ScopeIn(max_turns=12).max_turns == 12
    assert ScopeIn(max_turns=80).max_turns == 80
    assert ScopeIn().max_turns is None
    for value in (0, 81):
        with pytest.raises(ValidationError):
            ScopeIn(max_turns=value)


async def test_local_server_offline_leaves_setup_ready_for_retry(client, session, monkeypatch):
    sid = (await client.post("/studies", json={"name": "Local connection"})).json()["id"]
    await study_repo.set_prototype(session, sid, None, [{"id": "start", "elements": []}])
    await study_repo.set_task(session, sid, "화면 확인", "start")
    await study_repo.replace_personas(session, sid, [{"card_text": "fixture"}])
    launched = []

    async def launch(run_id):
        launched.append(run_id)

    app.dependency_overrides[run_launcher] = lambda: launch
    monkeypatch.setattr(settings, "allow_persona_transmission", True)
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        port = server.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        monkeypatch.setattr(settings, "sandbox_origins", url)
        await repo.save(session, sid, {"kind": "web", "url": url + "/?private=123"})
        response = await client.post(f"/studies/{sid}/runs", json={"mode": "act"})
        assert response.status_code == 409
        assert str(port) in response.json()["detail"] and "private" not in response.text
        assert not launched and await run_repo.latest_run(session, sid, "act") is None

        server.listen()
        response = await client.post(f"/studies/{sid}/runs", json={"mode": "act"})
        assert response.status_code == 202, response.text
        assert launched == [response.json()["id"]]


async def test_new_connection_defaults_to_site_mode_and_runs_without_goal(
    client, session, monkeypatch
):
    sid = (await client.post("/studies", json={"name": "Whole site fixture"})).json()["id"]
    src = bundle()
    result = (
        await client.post(
            f"/studies/{sid}/sources/html", json={"files": src["files"], "entry": src["entry"]}
        )
    ).json()
    assert result["scope"]["exploration"] == "site" and not result["scope"]["goal_url"]
    assert result["source"]["exploration"]["status"] == "ready"
    assert "preflight" not in result["source"] and "site_map" not in result["source"]
    assert result["scope"]["max_turns"] == 80
    saved = await client.post(
        f"/studies/{sid}/workflow",
        json={
            "scope": {
                "exploration": "site",
                "goal_url": "old-hidden-goal",
                "priorities": ["메뉴 이해"],
            }
        },
    )
    assert saved.status_code == 200 and saved.json()["scope"]["priorities"] == ["메뉴 이해"]
    assert saved.json()["scope"]["max_turns"] == 80
    await study_repo.replace_personas(
        session, sid, [{"card_text": "fixture", "profile": {"age": 30}, "traits": {}, "source": {}}]
    )
    launched = []

    async def launch(run_id):
        launched.append(run_id)

    app.dependency_overrides[run_launcher] = lambda: launch
    monkeypatch.setattr(settings, "allow_persona_transmission", True)
    assert (await client.post(f"/studies/{sid}/runs", json={"mode": "act"})).status_code == 409
    await client.post(f"/studies/{sid}/exploration", json={"action": "begin"})
    await client.post(f"/studies/{sid}/exploration", json={"action": "pause"})
    assert (
        await client.post(
            f"/studies/{sid}/exploration/review",
            json={"job_id": result["source"]["exploration"]["id"]},
        )
    ).status_code == 200
    response = await client.post(f"/studies/{sid}/runs", json={"mode": "act"})
    assert response.status_code == 202, response.text
    assert launched == [response.json()["id"]]


async def test_general_runner_assigns_unvisited_page_to_next_persona(client, session, monkeypatch):
    from app.services import runner

    sid = (await client.post("/studies", json={"name": "Coverage fixture"})).json()["id"]
    src = bundle()
    await client.post(
        f"/studies/{sid}/sources/html", json={"files": src["files"], "entry": src["entry"]}
    )
    from contextlib import asynccontextmanager

    from app.services import exploration

    @asynccontextmanager
    async def job_session():
        yield session

    await client.post(f"/studies/{sid}/exploration", json={"action": "begin"})
    connected = await repo.get(session, sid)
    await exploration.run_job(sid, connected.source_json["exploration"]["id"], job_session)
    await study_repo.replace_personas(
        session,
        sid,
        [
            {"card_text": "fixture", "profile": {"age": 30}, "traits": {}, "source": {}}
            for _ in range(2)
        ],
    )
    run = await run_repo.create_run(session, sid, "act")
    original = browser.explore

    def decide(*a):
        return {"action": "abandon", "reason": "fixture only", "drop_reason": "UNCLEAR_PURPOSE"}

    async def simulate(*args, **kw):
        assert args[4] == 80
        return await original(*args, decide=decide, **kw)

    monkeypatch.setattr(browser, "explore", simulate)
    monkeypatch.setattr(runner, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(browser, "call_llm", lambda *a, **k: pytest.fail("No external model"))
    await runner.execute_run(session, run.id)
    records = (await client.get(f"/runs/{run.id}/evidence")).json()
    assert [r["screen"]["url"] for r in records] == ["/index.html", "/done.html"]
    assert records[1]["screen"]["exploration"]["entry"] == "assigned"
    assert (await run_repo.get_run(session, run.id)).status == "done"


async def test_live_capture_waits_for_entry_fade_without_changing_agent_actions():
    import base64

    src = {
        "kind": "html",
        "entry": "index.html",
        "files": [
            {
                "path": "index.html",
                "data": base64.b64encode(
                    b"<title>Action fade</title><body style='opacity:0'><h1>Ready "
                    b"screen</h1><script>setTimeout(()=>document.body.style.opacity=1,650)</script>"
                ).decode(),
            }
        ],
    }
    saved = []

    async def save(*args):
        saved.append(args)

    async def cancelled():
        return False

    def decide(*args):
        return {
            "action": "abandon",
            "target": None,
            "reason": "fixture end",
            "drop_reason": "PRIVACY",
        }

    rows = await browser.explore(
        src,
        {"exploration": "site"},
        {"card_text": "self-authored fixture"},
        "fixture",
        1,
        save,
        cancelled,
        decide,
    )
    assert saved[0][1]["capture_ready"] is True
    assert saved[0][2].startswith("data:image/jpeg;base64,")
    assert [row["action"] for row in rows] == ["abandon"]


def test_passive_blocks_never_expand_request_permissions():
    from types import SimpleNamespace

    blocks = browser.BlockedRequests()
    for kind in ("image", "font", "stylesheet", "media", "script"):
        blocks.record(
            SimpleNamespace(method="GET", resource_type=kind, is_navigation_request=lambda: False)
        )
    assert len(blocks) == 5 and blocks.stop_count == 0
    for method, kind, nav in [
        ("POST", "image", False),
        ("GET", "document", True),
        ("GET", "fetch", False),
    ]:
        blocks.record(
            SimpleNamespace(
                method=method, resource_type=kind, is_navigation_request=lambda nav=nav: nav
            )
        )
    assert len(blocks) == 8 and blocks.stop_count == 3


def test_blocked_map_diagnostic_does_not_end_exploration():
    from types import SimpleNamespace

    blocks = browser.BlockedRequests()
    endpoint = "https://kr-col-ext.nelo.navercorp.com/_store"
    for url, navigation in [
        (endpoint, False),
        (endpoint, True),
        (endpoint + "/save", False),
        ("https://other.example/_store", False),
    ]:
        blocks.record(
            SimpleNamespace(
                url=url,
                method="POST",
                resource_type="xhr",
                is_navigation_request=lambda nav=navigation: nav,
            )
        )
    assert blocks == ["POST"] * 4
    assert blocks.stop_count == 3


async def test_failed_browser_action_preserves_capture_without_success_log(monkeypatch):
    saved = []

    async def save(*args):
        saved.append(args)

    async def cancelled():
        return False

    async def denied(*args):
        raise browser.BrowserError("검증용 차단")

    def decide(persona, task, screen, image, history):
        return {
            "action": "fill",
            "target": screen["elements"][0]["id"],
            "value": "must-not-be-saved",
            "reason": "검증용 판단",
        }

    monkeypatch.setattr(browser, "act", denied)
    with pytest.raises(browser.BrowserError, match="검증용 차단"):
        await browser.explore(
            bundle(), {}, {"card_text": "자체 작성 가상 카드"}, "검증", 3, save, cancelled, decide
        )
    assert len(saved) == 1 and saved[0][2].startswith("data:image/jpeg;base64,")
    assert saved[0][3]["status"] == "failed" and saved[0][3]["error"] == "검증용 차단"
    assert saved[0][3]["stage"] == "control"
    assert "value" not in saved[0][3] and saved[0][4] is None


async def test_real_input_and_navigation_save_matching_preaction_screen():
    saved = []

    async def save(*args):
        saved.append(args)

    async def cancelled():
        return False

    def decide(persona, task, screen, image, history):
        label = "이름" if not history else "결과 보기"
        target = next(e for e in screen["elements"] if e["text"] == label)
        return {
            "action": "fill" if not history else "click",
            "target": target["id"],
            "value": "Synthetic name",
            "reason": label,
        }

    rows = await browser.explore(
        bundle(),
        {"goal_url": "/done.html", "exploration": "journey"},
        {"card_text": "자체 작성 가상 카드"},
        "검증",
        3,
        save,
        cancelled,
        decide,
    )
    assert [row["action"] for row in rows] == ["fill", "click", "complete"]
    for _, screen, _image, action, row in saved[:2]:
        target = next(e for e in screen["elements"] if e["id"] == action["target"])
        assert target["text"] == row["target"] and target["rect"]["width"] > 0
    assert next(e for e in saved[1][1]["elements"] if e["text"] == "이름")["filled"]
    assert len({r[2] for r in saved}) == 3
    assert saved[-1][1]["label"] == "완료 화면"


async def test_runner_failed_action_keeps_owned_capture_without_inventing_report(
    client, session, monkeypatch
):
    from app.services import runner

    sid = (await client.post("/studies", json={"name": "자체 실패 검증"})).json()["id"]
    source = bundle()
    assert (
        await client.post(
            f"/studies/{sid}/sources/html",
            json={"files": source["files"], "entry": source["entry"]},
        )
    ).status_code == 200
    await study_repo.set_product(session, sid, "자체 가상 화면", ["이동"], "")
    await study_repo.replace_personas(
        session,
        sid,
        [
            {
                "card_text": "검증용 가상 인물",
                "profile": {"age": 30},
                "traits": {},
                "source": {"persona_id": "FIXTURE"},
            }
        ],
    )
    run = await run_repo.create_run(session, sid, "act")
    original = browser.explore

    def decide(persona, task, screen, image, history):
        return {"action": "click", "target": screen["elements"][0]["id"], "reason": "검증용 이동"}

    async def simulated(*args, **kw):
        return await original(*args, decide=decide, **kw)

    async def denied(*args):
        raise browser.BrowserError("검증용 실행 차단")

    monkeypatch.setattr(runner, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(browser, "explore", simulated)
    monkeypatch.setattr(browser, "act", denied)
    await runner.execute_run(session, run.id)
    assert (await run_repo.get_run(session, run.id)).status == "failed"
    evidence = (await client.get(f"/runs/{run.id}/evidence")).json()
    assert len(evidence) == 1 and evidence[0]["action"]["status"] == "failed"
    assert (await client.get(evidence[0]["image"].removeprefix("/api"))).status_code == 200
    report = (await client.get(f"/runs/{run.id}/report")).json()
    assert report["results"][0]["act"] is None
    pid = report["results"][0]["id"]
    assert (
        await client.post(
            f"/runs/{run.id}/personas/{pid}/interview", json={"question": "왜?", "mode": "records"}
        )
    ).status_code == 409


async def test_llm_mode_allows_revisit_up_to_the_screen_limit_but_rule_mode_stops_at_once():
    async def cancelled():
        return False

    async def save(*a):
        pass

    calls = []

    def stay(persona, task, screen, image, history):
        calls.append(1)
        return {
            "action": "scroll",
            "target": None,
            "value": None,
            "drop_reason": None,
            "reason": "가상 스크롤",
        }

    rows = await browser.explore(
        bundle(),
        {"goal_url": "/missing.html"},
        {"card_text": "가상"},
        "검증",
        80,
        save,
        cancelled,
        stay,
        allow_revisit=True,
    )
    # 같은 화면에서 최대 3번까지 판단한 뒤에만 NAVIGATION_LOST로 막는다(무한 반복·비용 방지)
    assert len(calls) == 3
    assert (
        rows[-1]["action"] == "stop"
        and rows[-1]["drop_reason"] == "NAVIGATION_LOST"
        and rows[-1]["reason"] is None
    )
    calls.clear()
    rows = await browser.explore(
        bundle(),
        {"goal_url": "/missing.html"},
        {"card_text": "가상"},
        "검증",
        9,
        save,
        cancelled,
        stay,
    )
    assert len(calls) == 1 and rows[-1]["drop_reason"] == "NAVIGATION_LOST"


async def _two_persona_run(client, session):
    sid = (await client.post("/studies", json={"name": "실패 격리 점검"})).json()["id"]
    source = bundle()
    assert (
        await client.post(
            f"/studies/{sid}/sources/html",
            json={"files": source["files"], "entry": source["entry"]},
        )
    ).status_code == 200
    await study_repo.set_product(session, sid, "가상 화면", ["이동"], "")
    await study_repo.replace_personas(
        session,
        sid,
        [
            {
                "card_text": "A 가상 인물",
                "profile": {"age": 30},
                "traits": {},
                "source": {"persona_id": "FIX-A"},
            },
            {
                "card_text": "B 가상 인물",
                "profile": {"age": 31},
                "traits": {},
                "source": {"persona_id": "FIX-B"},
            },
        ],
    )
    assert (
        await client.post(
            f"/studies/{sid}/workflow",
            json={"scope": {"exploration": "journey", "goal_url": "/done.html"}},
        )
    ).status_code == 200
    return sid, await run_repo.create_run(session, sid, "act")


async def test_one_persona_failure_does_not_stop_the_others(client, session, monkeypatch):
    from app.services import runner

    sid, run = await _two_persona_run(client, session)
    original = browser.explore

    def decide(persona, task, screen, image, history):
        if persona["card_text"].startswith("A"):
            raise runner.LLMError("LLM 응답 실패 (3회 시도): 가상 일시 오류")
        element = next(e for e in screen["elements"] if e["text"] == "결과 보기")
        return {
            "action": "click",
            "target": element["id"],
            "value": None,
            "drop_reason": None,
            "reason": "가상 인물의 선택",
        }

    async def simulated(*args, **kw):
        return await original(*args, decide=decide, **kw)

    monkeypatch.setattr(runner, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(browser, "explore", simulated)
    await runner.execute_run(session, run.id)
    assert (await run_repo.get_run(session, run.id)).status == "done"
    results = (await client.get(f"/runs/{run.id}/report")).json()["results"]
    by = {r["persona_id"]: r for r in results}
    assert by["FIX-A"]["act"] is None  # 실패한 사람은 '결과 없음'으로 남는다
    assert by["FIX-B"]["act"]["end"]["result"] == "complete"  # 나머지는 정상 완료
    evidence = (await client.get(f"/runs/{run.id}/evidence")).json()
    failed = [entry for entry in evidence if entry["persona_id"] == by["FIX-A"]["id"]]
    assert len(failed) == 1 and failed[0]["image"]
    assert failed[0]["action"]["stage"] == "decision"
    assert failed[0]["action"]["status"] == "failed"
    control = await repo.control(session, run.id)
    assert "1명은 실행 중 오류" in control.error


async def test_fatal_llm_error_still_stops_the_whole_run(client, session, monkeypatch):
    from app.services import runner
    from app.services.llm import FatalLLMError

    sid, run = await _two_persona_run(client, session)

    async def simulated(*args, **kw):
        raise FatalLLMError(
            "OpenAI API 크레딧 또는 결제 한도를 확인해 주세요. (insufficient_quota)"
        )

    monkeypatch.setattr(runner, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(browser, "explore", simulated)
    await runner.execute_run(session, run.id)
    assert (await run_repo.get_run(session, run.id)).status == "failed"
    assert "insufficient_quota" in (await repo.control(session, run.id)).error


async def test_all_personas_failing_marks_the_run_failed(client, session, monkeypatch):
    from app.services import runner

    sid, run = await _two_persona_run(client, session)

    async def simulated(*args, **kw):
        raise runner.LLMError("LLM 응답 실패 (3회 시도): 가상 오류")

    monkeypatch.setattr(runner, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(browser, "explore", simulated)
    await runner.execute_run(session, run.id)
    assert (await run_repo.get_run(session, run.id)).status == "failed"


async def test_shared_browser_is_launched_once_and_reused_then_closed():
    async with browser.shared_browser() as holder:
        assert holder._browser is None  # 처음 쓰기 전에는 아무것도 띄우지 않는다
        async with browser.open_page(bundle(), "desktop") as (page, base, blocked):
            first = holder._browser
            assert first is not None and await page.title() is not None
        async with browser.open_page(bundle(), "desktop") as (page, base, blocked):
            assert holder._browser is first  # 두 번째 사람도 같은 크로미움을 쓴다
    assert holder._browser is None  # 실행이 끝나면 닫힌다
    # 공유 블록 밖에서는 이전처럼 호출마다 따로 띄운다
    async with browser.open_page(bundle(), "desktop") as (page, base, blocked):
        assert page is not None


async def test_run_meta_records_engine_model_prompt_revision_and_usage(
    client, session, monkeypatch
):
    from app.core.config import PROMPT_REVISION
    from app.services import llm, runner

    sid, run = await _two_persona_run(client, session)
    original = browser.explore

    def decide(persona, task, screen, image, history):
        element = next(e for e in screen["elements"] if e["text"] == "결과 보기")
        return {
            "action": "click",
            "target": element["id"],
            "value": None,
            "drop_reason": None,
            "reason": "가상 선택",
        }

    async def simulated(*args, **kw):
        # 실제 호출 없이 사용량 수집기에 두 번의 호출을 흉내 낸다(재시도도 과금되므로 호출마다
        # 더한다)
        sink = llm._USAGE.get()
        sink.add(2000, 100)
        sink.add(2600, 90)
        return await original(*args, decide=decide, **kw)

    monkeypatch.setattr(runner, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(runner.rule_agent, "use_rule_engine", lambda: False)
    monkeypatch.setattr(browser, "explore", simulated)
    await runner.execute_run(session, run.id)
    report = (await client.get(f"/runs/{run.id}/report")).json()
    meta = report["meta"]
    assert (
        meta["engine"] == "llm"
        and meta["prompt_rev"] == PROMPT_REVISION
        and meta["failed_personas"] == 0
    )
    assert meta["usage"] == {
        "calls": 4,
        "input_tokens": 9200,
        "output_tokens": 380,
    }  # 두 사람 × 두 번
    live = (await client.get(f"/studies/{sid}/report")).json()
    assert live["meta"]["usage"]["calls"] == 4


async def test_observations_are_saved_with_the_action_and_show_up_in_the_report(
    client, session, monkeypatch
):
    from app.services import runner

    sid, run = await _two_persona_run(client, session)
    original = browser.explore

    def decide(persona, task, screen, image, history):
        element = next(e for e in screen["elements"] if e["text"] == "결과 보기")
        obs = (
            [
                {
                    "dimension": "신뢰",
                    "polarity": "issue",
                    "severity": "moderate",
                    "note": "왜 이 정보가 필요한지 화면에 설명이 없다",
                },
                {
                    "dimension": "시각",
                    "polarity": "good",
                    "severity": None,
                    "note": "버튼이 눈에 잘 띈다",
                },
            ]
            if persona["card_text"].startswith("A")
            else []
        )
        return {
            "action": "click",
            "target": element["id"],
            "value": None,
            "drop_reason": None,
            "reason": "가상 선택",
            "observations": obs,
        }

    async def simulated(*args, **kw):
        return await original(*args, decide=decide, **kw)

    monkeypatch.setattr(runner, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(browser, "explore", simulated)
    await runner.execute_run(session, run.id)
    results = {
        r["persona_id"]: r for r in (await client.get(f"/runs/{run.id}/report")).json()["results"]
    }
    first = results["FIX-A"]["act"]["events"][0]
    assert first["observations"] == [
        {
            "dimension": "신뢰",
            "polarity": "issue",
            "severity": "moderate",
            "note": "왜 이 정보가 필요한지 화면에 설명이 없다",
        },
        {"dimension": "시각", "polarity": "good", "severity": None, "note": "버튼이 눈에 잘 띈다"},
    ]
    assert (
        results["FIX-A"]["act"]["end"]["result"] == "complete"
    )  # 문제가 있었지만 목표에는 도달했다
    assert results["FIX-B"]["act"]["events"][0]["observations"] == []


def test_browser_decision_schema_asks_for_observations_and_rejects_malformed_ones(monkeypatch):
    seen = {}

    def fake(system, contents, schema, check=None, *, feedback_on_retry=False):
        seen.update(system=system, schema=schema, check=check)
        return {}

    monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(browser, "call_llm", fake)
    monkeypatch.setattr(browser, "image_part", lambda i: None)
    screen = {
        "id": "S",
        "elements": [{"id": "pl-0", "text": "다음", "kind": "a", "type": "", "in_view": True}],
    }
    browser.decide_browser({"card_text": "가상"}, "과제", screen, None, [])
    assert (
        "observations" in seen["schema"]["properties"]
        and "observations" in seen["schema"]["required"]
    )
    assert "observations" in seen["system"] and "blocking" in seen["system"]
    check = seen["check"]
    ok = {"action": "click", "target": "pl-0", "value": None, "drop_reason": None, "reason": "r"}
    good = {"dimension": "시각", "polarity": "good", "severity": None, "note": "위계가 분명하다"}
    issue = {
        "dimension": "이해",
        "polarity": "issue",
        "severity": "blocking",
        "note": "무슨 서비스인지 알 수 없다",
    }
    assert check({**ok, "observations": []}) is None
    assert check({**ok, "observations": [good, issue]}) is None
    assert check({**ok})  # 목록이 없으면 다시 요청
    assert check({**ok, "observations": [{**issue, "dimension": "없는차원"}]})
    assert check({**ok, "observations": [{**issue, "severity": None}]})  # 문제인데 심각도 없음
    assert check({**ok, "observations": [{**good, "severity": "minor"}]})  # 잘 된 점에 심각도
    assert check({**ok, "observations": [{**issue, "note": "  "}]})
    assert check({**ok, "observations": [issue, issue, issue, issue]})  # 최대 3개


def test_llm_only_sees_and_may_choose_elements_that_are_on_screen(monkeypatch):
    seen = {}

    def fake(system, contents, schema, check=None, *, feedback_on_retry=False):
        seen.update(
            contents=contents, check=check, system=system, schema=schema, retry=feedback_on_retry
        )
        return {}

    monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(browser, "call_llm", fake)
    monkeypatch.setattr(browser, "image_part", lambda i: None)
    screen = {
        "id": "S",
        "elements": [
            {
                "id": "pl-0",
                "text": "지금 보이는 버튼",
                "kind": "button",
                "type": "",
                "in_view": True,
            },
            {
                "id": "pl-1",
                "text": "화면 아래 숨은 버튼",
                "kind": "button",
                "type": "",
                "in_view": False,
            },
        ],
    }
    browser.decide_browser({"card_text": "가상"}, "과제", screen, None, [])
    import json

    shown = json.loads(seen["contents"][0])["current_screen"]
    assert [e["id"] for e in shown["elements"]] == ["pl-0"] and shown["below_fold_elements"] == 1
    fields = seen["schema"]["properties"]
    assert fields["target"]["enum"] == ["pl-0", None]
    assert "fill" not in fields["action"]["enum"]
    assert seen["retry"] is True
    ok = {"action": "click", "value": None, "drop_reason": None, "reason": "r", "observations": []}
    assert seen["check"]({**ok, "target": "pl-0"}) is None
    assert seen["check"]({**ok, "target": "pl-1"})  # 화면 밖 요소는 스크롤하기 전에는 고를 수 없다
    assert (
        seen["check"](
            {
                "action": "scroll",
                "target": None,
                "value": None,
                "drop_reason": None,
                "reason": "내려 본다",
                "observations": [],
            }
        )
        is None
    )
    # 보이는 요소가 하나도 없으면(예: 측정 실패) 막히지 않도록 전체를 보여 준다
    seen.clear()
    browser.decide_browser(
        {"card_text": "가상"},
        "과제",
        {
            "id": "S",
            "elements": [{"id": "pl-9", "text": "x", "kind": "a", "type": "", "in_view": False}],
        },
        None,
        [],
    )
    assert [e["id"] for e in json.loads(seen["contents"][0])["current_screen"]["elements"]] == [
        "pl-9"
    ]


async def test_scroll_choices_ignore_buttons_above_view_and_stop_at_bottom(monkeypatch):
    import json

    seen = {}

    def fake(system, contents, schema, check, **kwargs):
        seen["screen"] = json.loads(contents[0])["current_screen"]
        seen["actions"] = schema["properties"]["action"]["enum"]
        return {}

    monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(browser, "call_llm", fake)
    monkeypatch.setattr(browser, "image_part", lambda _: {"type": "input_image"})
    async with browser.open_page(bundle(), "mobile") as (page, _, _):
        await page.set_content(
            "<button>above</button><div style='height:130vh'></div><button>below</button>"
        )
        screen = await browser.observe_structure(page)
        browser.decide_browser({"card_text": "가상"}, "테스트", screen, "img", [])
        assert "scroll" in seen["actions"]
        assert seen["screen"]["below_fold_elements"] == 1
        assert "description" not in seen["screen"]
        await browser.act(page, screen, {"action": "scroll"})
        screen = await browser.observe_structure(page)
        browser.decide_browser({"card_text": "가상"}, "테스트", screen, "img", [])
        assert seen["screen"]["below_fold_elements"] == 0
        assert "scroll" not in seen["actions"]
        assert [e["text"] for e in seen["screen"]["elements"]] == ["below"]


async def test_workflow_without_images_drops_capture_data_but_keeps_settings(client, session):
    sid = (await client.post("/studies", json={"name": "이미지 제외 점검"})).json()["id"]
    source = bundle()
    assert (
        await client.post(
            f"/studies/{sid}/sources/html",
            json={"files": source["files"], "entry": source["entry"]},
        )
    ).status_code == 200
    full = await client.get(f"/studies/{sid}/workflow")
    light = await client.get(f"/studies/{sid}/workflow?images=0")
    assert full.status_code == 200 and light.status_code == 200
    assert (
        full.json()["source"].get("preview", "").startswith("data:image")
    )  # 기본은 지금까지와 똑같이 이미지를 준다
    assert "preview" not in light.json()["source"]  # 설정값만 필요한 호출에는 이미지를 뺀다
    assert (
        light.json()["source"]["kind"] == "html" and light.json()["scope"] == full.json()["scope"]
    )
    assert len(light.content) < len(full.content)


def test_extra_good_observations_are_trimmed_not_rejected(monkeypatch):
    """잘 된 점이 여럿이어도 그 사람의 실행을 버리지 않고 첫 번째만 남긴다."""
    good = {"dimension": "이해", "polarity": "good", "severity": None, "note": "첫 번째"}
    other = {"dimension": "시각", "polarity": "good", "severity": None, "note": "두 번째"}
    issue = {"dimension": "신뢰", "polarity": "issue", "severity": "minor", "note": "문제"}

    def fake(system, contents, schema, check=None, *, feedback_on_retry=False):
        out = {"action": "click", "target": "pl-0", "observations": [good, other, issue]}
        assert (
            check({**out, "value": None, "drop_reason": None, "reason": "r"}) is None
        )  # 검사는 통과시키고, 자르기는 반환 후에 한다
        return out

    monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(browser, "call_llm", fake)
    monkeypatch.setattr(browser, "image_part", lambda i: None)
    screen = {
        "id": "S",
        "elements": [{"id": "pl-0", "text": "다음", "kind": "a", "type": "", "in_view": True}],
    }
    result = browser.decide_browser({"card_text": "가상"}, "과제", screen, None, [])
    assert result["observations"] == [good, issue]


# 회차 단위 분석 결과의 저장·복원


def _click_result_decider(monkeypatch, runner):
    original = browser.explore

    def decide(persona, task, screen, image, history):
        element = next(e for e in screen["elements"] if e["text"] == "결과 보기")
        return {
            "action": "click",
            "target": element["id"],
            "value": None,
            "drop_reason": None,
            "reason": "가상 선택",
            "observations": [
                {
                    "dimension": "이해",
                    "polarity": "issue",
                    "severity": "moderate",
                    "note": "어떤 결과가 나오는지 모르겠다.",
                    "element": "결과 보기",
                }
            ],
        }

    async def simulated(*args, **kw):
        return await original(*args, decide=decide, **kw)

    monkeypatch.setattr(runner, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(runner.rule_agent, "use_rule_engine", lambda: False)
    monkeypatch.setattr(browser, "explore", simulated)


async def test_review_is_saved_once_and_returned_by_both_report_endpoints(
    client, session, monkeypatch
):
    import json

    from app.core.config import settings
    from app.services import runner

    sid, run = await _two_persona_run(client, session)
    _click_result_decider(monkeypatch, runner)
    monkeypatch.setattr(settings, "heuristic_eval", True)
    calls = []

    def evaluate(system, contents, schema, check, **kwargs):
        calls.append("evaluation")
        data = json.loads(contents[0])
        assert len(data["events"]) == 2
        result = {
            "issues": [
                {
                    "title": "결과 범위가 불명확함",
                    "principle": "5.2",
                    "kind": "label",
                    "element": "결과 보기",
                    "hypothesis": "결과 설명이 부족할 수 있습니다.",
                    "evidence": [e["id"] for e in data["events"]],
                }
            ]
        }
        assert check(result) is None
        return result

    def improve(system, contents, schema, check, **kwargs):
        calls.append("improvement")
        result = {
            "fixes": [
                {
                    "key": json.loads(contents[0])[0]["key"],
                    "change": "결과 항목 표시",
                    "steps": ["결과 보기 버튼 위에 확인할 항목을 표시해 주세요."],
                    "retest": "선택 전에 결과 항목이 보인다",
                    "source_id": "",
                    "quote": "",
                }
            ]
        }
        assert check(result) is None
        return result

    monkeypatch.setattr(runner.ux_review, "call_llm", evaluate)
    monkeypatch.setattr(runner.ux_improve, "call_llm", improve)

    def verify(system, contents, schema, check, **kwargs):
        if "F1" in schema["properties"]:
            calls.append("final")
            assert json.loads(contents[0])["F1"]["retest"] == "선택 전에 결과 항목이 보인다"
            assert check({"F1": "accept"}) is None
            return {"F1": "accept"}
        calls.append("audit")
        answer = {
            "I1": {
                "keep": [1, 2],
                "earlier": "",
                "pending": [],
                "pending_reason": "",
                "assessment_ok": False,
            }
        }
        assert check(answer) is None
        return answer

    monkeypatch.setattr(runner.review_audit, "call_llm", verify)
    await runner.execute_run(session, run.id)
    report = (await client.get(f"/runs/{run.id}/report")).json()
    review = report["meta"]["review"]
    assert report["heuristic"] is None and report["prescriptions"] == []
    assert review["metrics"]["participants"] == 2
    issue = review["issues"][0]
    assert issue["affected"] == issue["exposed"] == 2
    assert issue["fix"]["reference"] is None
    assert issue["fix"]["change"] == "결과 항목 표시"
    assert issue["fix"]["steps"] == ["결과 보기 버튼 위에 확인할 항목을 표시해 주세요."]
    assert {e["persona_id"] for e in issue["evidence"]} == {r["id"] for r in report["results"]}
    live = (await client.get(f"/studies/{sid}/report")).json()
    assert live["meta"]["review"] == review
    assert calls == ["evaluation", "audit", "improvement", "final"]
    assert review["audit"] == "ready" and review["audit_counts"]["checked"] == 1
    assert issue["evidence"][0]["element"] == "결과 보기"


async def test_review_failure_never_breaks_the_exploration_result(client, session, monkeypatch):
    from app.core.config import settings
    from app.services import runner
    from app.services.llm import LLMError

    sid, run = await _two_persona_run(client, session)
    _click_result_decider(monkeypatch, runner)
    monkeypatch.setattr(settings, "heuristic_eval", True)

    def always_fails(*args, **kwargs):
        raise LLMError("평가 호출 실패")

    monkeypatch.setattr(runner.ux_review, "evaluate", always_fails)
    await runner.execute_run(session, run.id)

    report = (await client.get(f"/runs/{run.id}/report")).json()
    assert len(report["results"]) == 2 and all(r["act"] for r in report["results"])
    assert report["meta"]["review"]["evaluation"] == "failed"
    assert report["meta"]["failed_personas"] == 0  # 평가 실패는 탐색 실패로 세지 않는다
    assert (await client.get(f"/runs/{run.id}/status")).json()["status"] == "done"


async def test_no_heuristic_when_disabled_or_rule_engine(client, session, monkeypatch):
    from app.core.config import settings
    from app.services import runner

    sid, run = await _two_persona_run(client, session)
    _click_result_decider(monkeypatch, runner)
    monkeypatch.setattr(
        runner.ux_review,
        "evaluate",
        lambda *a: pytest.fail("끈 상태에서는 평가를 호출하지 않는다"),
    )
    assert settings.heuristic_eval is False  # 테스트 기본값
    await runner.execute_run(session, run.id)
    report = (await client.get(f"/runs/{run.id}/report")).json()
    assert report["heuristic"] is None  # 평가하지 않은 실행은 지어내지 않고 None


async def test_sandbox_origins_open_only_the_listed_addresses(monkeypatch):
    """SANDBOX_ORIGINS에 적은 주소만 내부 주소 검사를 통과하고 다른 포트는 막힌다."""
    from app.core.config import settings

    with pytest.raises(browser.BrowserError):
        await browser.validate_url("http://127.0.0.1:9/api/x")  # 기본은 차단
    monkeypatch.setattr(settings, "sandbox_origins", "http://127.0.0.1:9, 잘못된값")
    assert await browser.validate_url("http://127.0.0.1:9/api/x") == "http://127.0.0.1:9/api/x"
    with pytest.raises(browser.BrowserError):
        await browser.validate_url("http://127.0.0.1:10/")
    with pytest.raises(browser.BrowserError):
        await browser.validate_url("http://169.254.169.254/")


async def test_sandbox_origin_allows_post_but_other_origins_stay_blocked(monkeypatch):
    """샌드박스 주소로 가는 POST만 서버에 도달하고, 지정하지 않은 주소로 가는 POST는 막힌다."""
    import http.server
    import threading

    from app.core.config import settings

    hits = {"a": 0, "b": 0}

    def make(name, body):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                hits[name] += 1
                self.send_response(200)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(b"ok")

            def log_message(self, *args):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return server

    other = make("b", b"x")
    sandbox = make("a", b"<title>sandbox</title><h1>sandbox</h1>")
    sandbox_url = f"http://127.0.0.1:{sandbox.server_port}/"
    monkeypatch.setattr(settings, "sandbox_origins", sandbox_url)
    try:
        async with browser.open_page({"kind": "url", "url": sandbox_url}) as (page, base, blocked):
            call = (
                "u => fetch(u, {method: 'POST', body: 'x'})"
                ".then(r => r.status).catch(() => 'blocked')"
            )
            assert await page.evaluate(call, sandbox_url + "api") == 200
            other_url = f"http://127.0.0.1:{other.server_port}/"
            assert await page.evaluate(call, other_url) == "blocked"
        assert hits == {"a": 1, "b": 0}
    finally:
        sandbox.shutdown()
        other.shutdown()


def _login_site(port_holder, *, restore_session=True, require_code=False):
    """아이디·비밀번호 칸과 로그인 버튼이 있는 작은 앱. 맞는 계정이면 토큰을 저장한다."""
    import http.server
    import json
    import threading

    page = (
        "<title>login</title><div id='box'><input id='u' placeholder='아이디'>"
        "<input id='p' type='password' placeholder='비밀번호'>"
        "<button onclick='go()'>로그인 →</button></div><script>"
        "function showHome(){box.remove();document.body.append('환영합니다')}"
        + ("if(localStorage.getItem('token')==='abc')showHome();" if restore_session else "")
        + "function finishLogin(){localStorage.setItem('token','abc');showHome()}"
        'function showCode(){box.innerHTML=\'<input aria-label="Code" '
        'autocomplete="one-time-code" id="code">\' +'
        " '<button onclick=\"verifyCode()\">Verify</button>'}"
        "async function verifyCode(){const r=await fetch('/api/code',{method:'POST',"
        "body:JSON.stringify({code:code.value})});if(r.ok)finishLogin()}"
        "async function go(){const r=await fetch('/api/login',{method:'POST',"
        "body:JSON.stringify({u:u.value,p:p.value})});"
        + ("if(r.ok)showCode();" if require_code else "if(r.ok)finishLogin();")
        + "else{document.body.append('실패')}}</script>"
    )

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(page.encode())

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or b"{}")
            ok = (
                require_code and body.get("code") == "482017"
                if self.path == "/api/code"
                else body.get("u") == "tester" and body.get("p") == "S3cret!"
            )
            self.send_response(200 if ok else 401)
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/"


async def test_login_returns_only_a_session_and_never_the_password(monkeypatch):
    import json

    from app.core.config import settings

    server, url = _login_site(None)
    monkeypatch.setattr(settings, "sandbox_origins", url)
    try:
        state = await browser.login(url, "tester", "S3cret!")
        # 로그인된 상태(저장값 토큰)만 남고 계정 정보는 어디에도 없다
        assert any(item["name"] == "token" for o in state["origins"] for item in o["localStorage"])
        assert "S3cret!" not in json.dumps(state) and "tester" not in json.dumps(state)
        with pytest.raises(browser.BrowserError) as wrong:
            await browser.login(url, "tester", "틀린비밀번호")
        assert "틀린비밀번호" not in str(wrong.value) and "확인" in str(wrong.value)
    finally:
        server.shutdown()


async def test_sandbox_login_accepts_a_supplied_test_code_without_storing_it(monkeypatch):
    import json

    server, url = _login_site(None, require_code=True)
    monkeypatch.setattr(settings, "sandbox_origins", url)
    try:
        with pytest.raises(browser.BrowserError, match="테스트 앱에서 받은 인증 코드"):
            await browser.login(url, "tester", "S3cret!")
        state = await browser.login(url, "tester", "S3cret!", test_code="482017")
        assert any(
            item["name"] == "token" for saved in state["origins"] for item in saved["localStorage"]
        )
        assert "482017" not in json.dumps(state)
    finally:
        server.shutdown()


TEST_PHOTO = (
    "data:image/png;base64,"
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aHW0AAAAASUVORK5CYII="
)


def _photo_site():
    import http.server
    import threading

    page = b"""<title>Test attachment</title><label>Photo
    <input id="photo" type="file" accept="image/png"></label>
<button type="button" onclick="document.getElementById('photo').click()">Choose photo</button>
<p id="result">Ready</p><script>
const photo=document.getElementById('photo');
if(location.search.includes('hidden')) photo.hidden=true;
photo.addEventListener('change', async () => {
  const file=photo.files[0];
  const reply=await fetch('/image', {method:'POST', body:file});
  if(reply.ok) document.getElementById('result').textContent='Photo received';
});
</script>"""

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(page)

        def do_POST(self):
            self.server.uploads.append(self.rfile.read(int(self.headers["Content-Length"])))
            self.send_response(204)
            self.end_headers()

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.uploads = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/"


@pytest.mark.parametrize("hidden_input", [False, True])
async def test_agent_attaches_prepared_photo_in_a_sandbox(monkeypatch, hidden_input):
    server, url = _photo_site()
    monkeypatch.setattr(settings, "sandbox_origins", url)
    source = {
        "kind": "web",
        "url": url + ("?hidden" if hidden_input else ""),
        "_test_photo": {"image": TEST_PHOTO},
    }
    actions = []

    async def save(turn, screen, image, action, row):
        actions.append(action)

    async def cancelled():
        return False

    def decide(persona, task, screen, image, history):
        assert screen["test_photo_ready"] is True
        assert TEST_PHOTO not in str(screen)
        if hidden_input:
            target = next(e for e in screen["elements"] if e["text"] == "Choose photo")
        else:
            target = next(e for e in screen["elements"] if e["type"] == "file")
        # An agent-supplied path is ignored. The prepared image is the only file sent.
        return {
            "action": "click" if hidden_input else "fill",
            "target": target["id"],
            "value": "untrusted path",
        }

    try:
        await browser.explore(
            source,
            {"goal_text": "Photo received"},
            {},
            "Attach the test photo",
            3,
            save,
            cancelled,
            decide=decide,
        )
    finally:
        server.shutdown()
    assert server.uploads == [base64.b64decode(TEST_PHOTO.split(",")[1])]
    assert any(action.get("test_photo_attached") for action in actions)
    assert all(TEST_PHOTO not in str(action) for action in actions)


async def test_runtime_finds_scripted_photo_area_and_opens_gallery(monkeypatch):
    from tests.test_snapshots import _web_fixture

    server, url = _web_fixture("""
        <title>Attachment</title>
        <div id="card"><span>Scan receipt</span></div>
        <div hidden id="hidden">Hidden</div>
        <div aria-disabled="true"><div id="blocked">Unavailable</div></div>
        <dialog><input type="file" hidden accept="image/png">
        <button onclick="document.querySelector('input').click()">Gallery</button></dialog>
        <script>
        for (const id of ['card','hidden','blocked']) {
          document.getElementById(id).onclick = () => document.querySelector('dialog').showModal();
        }
        document.querySelector('input').onchange = e => {
          document.body.textContent = 'Attached ' + e.target.files[0].type;
        };
        </script>
    """)
    monkeypatch.setattr(settings, "sandbox_origins", url)
    actions = []

    async def save(turn, screen, image, action, row):
        actions.append(action)

    async def cancelled():
        return False

    def decide(persona, task, screen, image, history):
        targets = {e["text"]: e["id"] for e in screen["elements"] if e["in_view"]}
        assert not {"Hidden", "Unavailable"} & targets.keys()
        return {"action": "click", "target": targets["Gallery" if history else "Scan receipt"]}

    try:
        await browser.explore(
            {"kind": "web", "url": url, "_test_photo": {"image": TEST_PHOTO}},
            {"goal_text": "Attached image/png"},
            {},
            "Attach receipt",
            3,
            save,
            cancelled,
            decide=decide,
        )
    finally:
        server.shutdown()
    assert actions[1]["test_photo_attached"] and actions[2]["action"] == "complete"


async def test_saved_photo_is_private_and_can_be_removed(client, monkeypatch):
    server, url = _photo_site()
    monkeypatch.setattr(settings, "sandbox_origins", url)
    sid = (await client.post("/studies", json={"name": "테스트 사진"})).json()["id"]
    try:
        connected = await client.post(f"/studies/{sid}/sources/web", json={"url": url})
        assert connected.status_code == 200
        assert connected.json()["source"]["test_photo_allowed"] is True
        path = f"/studies/{sid}/sources/test-photo"
        rejected = await client.post(path, json={"source_url": url + "other", "image": TEST_PHOTO})
        assert rejected.status_code == 409
        saved = await client.post(path, json={"source_url": url, "image": TEST_PHOTO})
        assert saved.status_code == 200, saved.text
        assert saved.json()["test_photo"]["name"] == "test-photo.png"
        workflow = await client.get(f"/studies/{sid}/workflow?images=0")
        assert workflow.json()["source"]["test_photo"]["mime"] == "image/png"
        assert "_test_photo" not in workflow.json()["source"]
        assert TEST_PHOTO not in workflow.text
        removed = await client.post(path, json={"source_url": url, "image": None})
        assert removed.json()["test_photo"] is None
    finally:
        server.shutdown()


async def test_geolocation_is_provided_only_when_enabled_for_the_test_origin(monkeypatch):
    server, url = _photo_site()
    monkeypatch.setattr(settings, "sandbox_origins", url)
    source = {"kind": "web", "url": url}
    location = {"latitude": 35.155, "longitude": 126.901}
    location_state = "() => navigator.permissions.query({ name: 'geolocation' }).then(p => p.state)"
    try:
        async with browser.open_page(source) as (page, _, _):
            assert await page.evaluate(location_state) != "granted"
        async with browser.open_page(source, test_location=location) as (page, _, _):
            assert await page.evaluate(location_state) == "granted"
            actual = await page.evaluate("""
                () => new Promise((resolve, reject) => navigator.geolocation.getCurrentPosition(
                  ({ coords }) => resolve({ latitude: coords.latitude,
    longitude: coords.longitude }),
                  reject, { timeout: 3000 }))
            """)
            assert actual == location
        monkeypatch.setattr(settings, "sandbox_origins", "")

        async def allow_fixture_address(address, trusted_origin=None):
            return address

        monkeypatch.setattr(browser, "validate_url", allow_fixture_address)
        async with browser.open_page(source, test_location=location) as (page, _, _):
            assert await page.evaluate(location_state) != "granted"
    finally:
        server.shutdown()


async def test_test_location_is_validated_and_saved_for_an_allowed_source(client, monkeypatch):
    server, url = _photo_site()
    monkeypatch.setattr(settings, "sandbox_origins", url)
    sid = (await client.post("/studies", json={"name": "테스트 위치"})).json()["id"]
    try:
        connected = await client.post(f"/studies/{sid}/sources/web", json={"url": url})
        assert connected.json()["source"]["test_location_allowed"] is True
        location = {"latitude": 35.155, "longitude": 126.901}
        workflow_path = f"/studies/{sid}/workflow"
        saved = await client.post(workflow_path, json={"scope": {"test_location": location}})
        assert saved.status_code == 200, saved.text
        assert saved.json()["scope"]["test_location"] == location
        invalid = await client.post(
            workflow_path, json={"scope": {"test_location": {**location, "latitude": 91}}}
        )
        assert invalid.status_code == 422
        monkeypatch.setattr(settings, "sandbox_origins", "")
        rejected = await client.post(workflow_path, json={"scope": {"test_location": location}})
        assert rejected.status_code == 422
    finally:
        server.shutdown()


def _browser_controls_site():
    import http.server
    import threading

    page = b"""<title>Browser controls</title><meta name="viewport" content="width=device-width">
<main>
 <button onpointerenter="statusText.textContent='Hover shown'">Help hint</button>
 <div draggable="true" ondragstart="event.dataTransfer.setData('text/plain','card')">Move card</div>
 <div ondragover="event.preventDefault()"
    ondrop="event.preventDefault();statusText.textContent='Card moved'">Drop zone</div>
 <button id="hold">Hold menu</button>
 <button
    onclick="statusText.textContent=
      confirm('Show demo panel?')?'Confirmed':'Dismissed'">Confirm panel</button>
 <button
    onclick="statusText.textContent=
      confirm('Delete this item?')?'Confirmed':'Dismissed'">Manage item</button>
 <a href="/fixture.txt" download>Get example</a>
 <button onclick="window.open('/details','_blank')">Open secondary screen</button>
 <p id="statusText">Ready</p>
</main>
<script>
let started=0;
const button=document.getElementById('hold');
button.addEventListener('touchstart',()=>{started=Date.now()});
button.addEventListener('touchend',()=>{
    if(Date.now()-started>550)statusText.textContent='Hold shown'});
</script>"""

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            if self.path == "/fixture.txt":
                self.send_header("Content-Type", "text/plain")
                self.send_header("Content-Disposition", "attachment; filename=fixture.txt")
                body = b"test fixture"
            else:
                self.send_header("Content-Type", "text/html; charset=utf-8")
                body = (
                    b"<title>Secondary</title><h1>Secondary screen</h1>"
                    if self.path == "/details"
                    else page
                )
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/"


async def test_extended_browser_controls_in_an_authorized_sandbox(monkeypatch):
    server, url = _browser_controls_site()
    monkeypatch.setattr(settings, "sandbox_origins", url)
    try:
        async with browser.open_page({"kind": "web", "url": url}, "mobile") as (page, base, _):

            async def do(action, text, *, destination=None, confirmation=""):
                screen = await browser.observe_structure(page)
                element = next(e for e in screen["elements"] if e["text"] == text)
                decision = {"action": action, "target": element["id"]}
                if destination:
                    decision["value"] = next(
                        e["id"] for e in screen["elements"] if e["text"] == destination
                    )
                await browser.act(
                    page,
                    screen,
                    decision,
                    source_origin=base,
                    confirmation_text=confirmation,
                    mobile=True,
                )
                return decision

            await do("hover", "Help hint")
            assert await page.locator("#statusText").inner_text() == "Hover shown"
            dragged = await do("drag", "Move card", destination="Drop zone")
            assert await page.locator("#statusText").inner_text() == "Card moved"
            assert dragged["destination"] == "Drop zone"
            await do("long_press", "Hold menu")
            assert await page.locator("#statusText").inner_text() == "Hold shown"
            dismissed = await do("click", "Confirm panel")
            assert not dismissed.get("test_confirmation_accepted")
            assert await page.locator("#statusText").inner_text() == "Dismissed"
            confirmed = await do("click", "Confirm panel", confirmation="Show demo panel?")
            assert confirmed["test_confirmation_accepted"]
            assert await page.locator("#statusText").inner_text() == "Confirmed"
            download = await do("click", "Get example")
            assert download["download_started"]
            popup = await do("click", "Open secondary screen")
            assert popup["same_site_popup_followed"]
            assert await page.locator("h1").inner_text() == "Secondary screen"
    finally:
        server.shutdown()


@pytest.mark.parametrize(
    ("allowed", "trigger", "choice", "status", "completed"),
    [
        (True, "Confirm panel", "confirm", "accepted", True),
        (True, "Confirm panel", "cancel", "declined", False),
        (True, "Manage item", None, "blocked", False),
        (False, "Confirm panel", None, "blocked", False),
    ],
)
async def test_persona_confirmation_during_browser_exploration(
    monkeypatch, allowed, trigger, choice, status, completed
):
    server, url = _browser_controls_site()
    monkeypatch.setattr(settings, "sandbox_origins", url if allowed else "")
    monkeypatch.setattr(settings, "local_tools_enabled", True)
    monkeypatch.setattr(browser, "BROWSER_LOCAL_PORTS", (server.server_port,))
    evidence, dialogs = [], []

    async def save(*args):
        evidence.append(args)

    async def cancelled():
        return False

    def decide(persona, task, screen, image, history):
        if screen.get("browser_confirmation"):
            dialogs.append(screen)
            assert persona["card_text"] == "검증용 인물"
            assert task == "데모 안내 열기"
            assert screen["description"] == "Show demo panel?"
            assert screen["opened_by"] == trigger
            return {"action": "click", "target": choice, "reason": "검증용 확인창 판단"}
        element = next(e for e in screen["elements"] if e["text"] == trigger)
        return {"action": "click", "target": element["id"], "reason": "안내를 열어봤어요."}

    try:
        rows = await browser.explore(
            {"kind": "web", "url": url},
            {"goal_text": "Confirmed"},
            {"card_text": "검증용 인물"},
            "데모 안내 열기",
            1,
            save,
            cancelled,
            decide,
            persona_confirms=True,
        )
    finally:
        server.shutdown()

    assert len(dialogs) == int(choice is not None)
    assert rows[-1]["action"] == ("complete" if completed else "stop")
    assert evidence[0][3]["browser_confirmation"]["status"] == status
    assert ("검증용 확인창 판단" if choice else "실행기가 닫음") in rows[0]["reason"]


async def test_opaque_layer_hides_background_controls_but_keeps_map_surface():
    async with browser.open_page(bundle(), "mobile") as (page, _, _):
        await page.set_content("""
            <button>지도 열기</button>
            <div style="position:fixed;inset:0;background:white">
              <button><span>닫기</span></button>
              <div tabindex="0" aria-label="위치 지도">
                <canvas style="cursor:grab"></canvas>
              </div>
            </div>""")
        screen = await browser.observe_structure(page)
        assert {e["text"] for e in screen["elements"] if e["in_view"]} == {"닫기", "지도 중앙 지점"}


def test_signup_inputs_are_unique_and_limited_to_sandbox_signup_tasks(monkeypatch):
    source = {"kind": "web", "url": "http://localhost:3000/start"}
    scope = {"scenario": "상인으로 회원가입 후 로그인해 주세요."}
    monkeypatch.setattr(settings, "sandbox_origins", "http://localhost:3000")
    assert not browser.signup_inputs(source, {"scenario": "목록 살펴보기"})
    assert not browser.signup_inputs({**source, "url": "https://example.com"}, scope)
    site = {"exploration": "site", "scenario": ""}
    assert not browser.signup_inputs({**source, "url": "https://example.com"}, site)
    preview = {**source, "inspection": {"authenticated": True}}
    assert (
        browser.signup_inputs(preview, site)["username"]
        != (browser.signup_inputs(preview, site)["username"])
    )
    assert not browser.signup_inputs(source, site, {"elements": [{"text": "상품 목록"}]})
    assert browser.signup_inputs(source, site, {"elements": [{"text": "회원가입"}]})
    first, second = (browser.signup_inputs(source, scope) for _ in range(2))
    assert first["username"] != second["username"]
    assert first["password"] != second["password"]
    assert browser.signup_field({"type": "text", "text": "이름을 입력하세요"}) == "display_name"
    for label in ("아이디를 입력하세요", "영문/숫자 조합 아이디 (4자 이상)"):
        key = browser.signup_field({"type": "text", "text": label})
        assert first[key] == first["username"]
    assert browser.signup_field({"type": "text", "text": "상품명"}) is None


def test_signup_click_or_validation_error_does_not_unlock_login():
    screen = {
        "description": "회원가입 완료  비밀번호를 다시 확인하세요",
        "elements": [
            {"id": "pw", "kind": "input", "type": "password"},
            {"id": "login", "kind": "button", "text": "Sign in"},
            {"id": "signup", "kind": "button", "text": "Create account"},
        ],
    }
    pending = browser.signup_view(screen, "submitted")
    assert pending["account_state"] == "submitted"
    assert [e["id"] for e in pending["elements"]] == ["signup"]
    screen["description"] = "Account created"
    assert browser.signup_view(screen, "new")["account_state"] == "new"
    assert browser.signup_view(screen, "submitted")["elements"] == screen["elements"]


async def test_site_newcomer_signs_up_before_using_same_credentials_to_log_in(monkeypatch):
    from tests.test_snapshots import _web_fixture

    server, url = _web_fixture("""
      <title>Shop</title>
      <main id="box"></main>
      <script>
        let account;
        function showLogin() {
          box.innerHTML = '<input placeholder="아이디"><input type="password">' +
            '<button onclick="login()">로그인<br>arrow_forward</button>' +
            '<button onclick="join()">회원가입</button><button>비회원 둘러보기</button>';
        }
        function join() {
          box.innerHTML = '<input placeholder="아이디"><input type="password">' +
            '<button onclick="register()">회원가입 완료</button>';
        }
        function values() {return [...document.querySelectorAll('input')].map(e=>e.value)}
        function register() {
          account = values();
          box.innerHTML = '가입이 완료되었습니다!' +
            '<button onclick="showLogin()">로그인 화면으로 이동</button>';
        }
        function login() {
          box.textContent = account && account.every((v,i)=>v && v===values()[i])
            ? '내 점포' : '로그인 실패';
        }
        showLogin()
      </script>
    """)
    monkeypatch.setattr(settings, "sandbox_origins", url)
    saved = []
    choices = []

    async def save(turn, screen, image, action, row):
        saved.append(screen)

    async def cancelled():
        return False

    def decide(persona, task, screen, image, history):
        choices.append(screen)
        for e in screen["elements"]:
            if e["kind"] == "input" and not e["filled"]:
                return {"action": "fill", "target": e["id"]}
            if e["kind"] == "button":
                return {"action": "click", "target": e["id"]}
        return {"action": "abandon", "drop_reason": "NAVIGATION_LOST"}

    try:
        await browser.explore(
            {"kind": "web", "url": url, "inspection": {"authenticated": True}},
            {"exploration": "site", "scenario": ""},
            {},
            "전반 탐색",
            12,
            save,
            cancelled,
            decide=decide,
            allow_revisit=True,
        )
    finally:
        server.shutdown()
    assert [e["text"] for e in choices[0]["elements"]] == ["회원가입", "비회원 둘러보기"]
    assert len(saved[0]["elements"]) == 5
    assert choices[3]["account_state"] == "new"
    assert choices[4]["account_state"] == "registered"
    assert "내 점포" in saved[-1]["description"]


async def test_run_does_not_inherit_preview_session(monkeypatch):
    from app.services import runner

    async def verify(session, run_id):
        assert run_id == 123
        assert not browser.session_active()

    monkeypatch.setattr(runner, "execute_run", verify)
    with browser.with_session_state({"cookies": [], "origins": []}):
        await runner.execute_in_background(123)
        assert browser.session_active()


async def test_login_is_refused_outside_the_sandbox_and_session_is_reused(monkeypatch):
    from app.core.config import settings
    from app.services import sessions

    server, url = _login_site(None)
    try:
        # 샌드박스로 지정하지 않으면 로그인 POST가 막혀 로그인할 수 없다
        monkeypatch.setattr(browser, "BROWSER_LOCAL_PORTS", (server.server_port,))
        monkeypatch.setattr(settings, "local_tools_enabled", True)
        with pytest.raises(browser.BrowserError) as blocked:
            await browser.login(url, "tester", "S3cret!")
        assert "안전 규칙" in str(blocked.value)
        # 세션을 저장해 두면 그 테스트에서 연 브라우저가 로그인된 상태로 시작한다
        monkeypatch.setattr(settings, "sandbox_origins", url)
        sessions.put(4242, await browser.login(url, "tester", "S3cret!"))
        with browser.session_for(4242):
            async with browser.open_page({"kind": "web", "url": url}) as (page, base, blocked_req):
                assert await page.evaluate("localStorage.getItem('token')") == "abc"
        with browser.session_for(999):  # 세션이 없는 테스트는 로그인 안 된 상태
            async with browser.open_page({"kind": "web", "url": url}) as (page, base, blocked_req):
                assert await page.evaluate("localStorage.getItem('token')") is None
    finally:
        sessions.drop(4242)
        server.shutdown()


async def test_connect_with_login_keeps_no_credentials_and_marks_authenticated(
    client, session, monkeypatch
):
    """계정은 로그인에 한 번만 쓰이고, 응답과 저장된 연결 정보 어디에도 남지 않는다."""
    import json

    from app.core.config import settings
    from app.services import sessions

    server, url = _login_site(None)
    monkeypatch.setattr(settings, "sandbox_origins", url)
    sid = (await client.post("/studies", json={"name": "로그인 연결"})).json()["id"]
    try:
        body = {
            "url": url,
            "viewport": "desktop",
            "login": {"username": "tester", "password": "S3cret!"},
        }
        response = await client.post(f"/studies/{sid}/sources/web", json=body)
        assert response.status_code == 200, response.text
        connected = response.json()["source"]
        assert connected["inspection"]["authenticated"] is True
        assert connected["entry_preview"] != connected["preview"]
        assert "환영합니다" in response.json()["screens"][0]["description"]
        previous_state = sessions.get(sid)
        assert previous_state is not None
        stored = json.dumps((await client.get(f"/studies/{sid}/workflow")).json())
        for text in (response.text, stored):
            assert "S3cret!" not in text and "tester" not in text
        broken, broken_url = _login_site(None, restore_session=False)
        try:
            monkeypatch.setattr(settings, "sandbox_origins", broken_url)
            failure = await client.post(
                f"/studies/{sid}/sources/web", json={**body, "url": broken_url}
            )
            assert failure.status_code == 422
            assert "로그인 후 화면을 열지 못했어요" in failure.text
            assert sessions.get(sid) == previous_state
        finally:
            broken.shutdown()
        monkeypatch.setattr(settings, "sandbox_origins", url)
        sessions.drop(sid)
        expired = await client.post(f"/studies/{sid}/sources/preview", json={})
        assert expired.status_code == 422
        entry = await client.post(f"/studies/{sid}/sources/preview", json={"entry_only": True})
        assert entry.status_code == 200, entry.text
        assert entry.json()["source"]["preview"] == connected["preview"]
        assert entry.json()["source"]["inspection"]["authenticated"] is True
        workflow = (await client.get(f"/studies/{sid}/workflow")).json()
        assert "환영합니다" in workflow["source"]["observed_screen"]["description"]
        assert workflow["source"]["session_expired"] is True
        path = f"/studies/{sid}/sources/session"
        login = {
            "source_url": url,
            "job_id": workflow["source"]["exploration"]["id"],
            "login": body["login"],
        }
        assert (await client.post(path, json={**login, "job_id": "old"})).status_code == 409
        other = await client.post(path, json={**login, "source_url": url + "other"})
        assert other.status_code == 409
        assert sessions.get(sid) is None
        restored = await client.post(path, json=login)
        assert restored.status_code == 204, restored.text
        assert sessions.get(sid)
        workflow["source"]["session_expired"] = False
        assert (await client.get(f"/studies/{sid}/workflow")).json() == workflow
        # 계정 없이 다시 연결하면 이전 로그인은 쓰지 않는다
        again = await client.post(
            f"/studies/{sid}/sources/web", json={"url": url, "viewport": "desktop"}
        )
        assert (
            again.status_code == 200
            and again.json()["source"]["inspection"]["authenticated"] is False
        )
        assert sessions.get(sid) is None
        # 틀린 비밀번호는 422이고 메시지에 값이 없다
        bad = await client.post(
            f"/studies/{sid}/sources/web",
            json={**body, "login": {"username": "tester", "password": "nope1234"}},
        )
        assert bad.status_code == 422 and "nope1234" not in bad.text
    finally:
        sessions.drop(sid)
        server.shutdown()


async def test_persist_explored_and_limited_separately(client, session, monkeypatch):
    from app.services import runner
    from tests.test_browser_journey import click, pages

    sid = (await client.post("/studies", json={"name": "전반 탐색 종료 검증"})).json()["id"]
    src = pages(
        '<a href="1.html">Next</a>', '<a href="2.html">Next</a>', "<h1>Plans</h1><input type=file>"
    )
    connected = await client.post(
        f"/studies/{sid}/sources/html", json={"files": src["files"], "entry": src["entry"]}
    )
    assert connected.status_code == 200
    await study_repo.set_product(session, sid, "요금제", ["목록"], "")
    await study_repo.replace_personas(
        session,
        sid,
        [
            {
                "card_text": name,
                "profile": {"age": 30},
                "traits": {},
                "source": {"persona_id": name},
            }
            for name in ["normal", "limited"]
        ],
    )
    saved = await client.post(f"/studies/{sid}/workflow", json={"scope": {"exploration": "site"}})
    assert saved.status_code == 200
    monkeypatch.setattr(runner, "require_persona_transmission", lambda: None)
    original = browser.explore

    def decide(persona, task, screen, image, history):
        if len(history) < 2:
            return click(screen, "Next")
        assert screen["can_finish_visit"]
        if persona["card_text"] == "normal":
            return {"action": "explored", "reason": "필요한 요금 확인"}
        assert screen["observed_limit"] == "테스트 파일 미제공"
        return {"action": "limited", "reason": "첨부할 파일 없음"}

    async def explore(*args, **kwargs):
        return await original(*args, decide=decide, **kwargs)

    monkeypatch.setattr(runner.browser, "explore", explore)
    monkeypatch.setattr(settings, "heuristic_eval", False)
    run = await run_repo.create_run(session, sid, "act")
    await runner.execute_run(session, run.id)
    data = (await client.get(f"/runs/{run.id}/report")).json()
    ends = [p["act"]["end"] for p in data["results"]]
    assert {e["result"] for e in ends} == {"explored", "limited"}
    assert all(e["reason"] and not e["drop_reason"] for e in ends)
    m = data["meta"]["review"]["metrics"]
    assert m["explored"] == m["limited"] == 1
    assert not (m["abandoned"] or m["reached"] or m["stopped"])
    current = (await client.get(f"/studies/{sid}/report")).json()
    assert current["results"] == data["results"]
