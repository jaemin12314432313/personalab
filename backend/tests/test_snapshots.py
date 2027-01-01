import asyncio
import base64
from contextlib import asynccontextmanager

import pytest

from app.services import browser, snapshots


def source(count=6):
    index = (
        '<meta charset="utf-8"><title>Home</title><h1>Home</h1><nav>'
        + "".join(f'<a href="p{i}.html">Page {i}</a>' for i in range(count))
        + "</nav><button onclick=\"document.title='Clicked'\">Do not click</button>"
    )
    files = {
        "index.html": index,
        **{f"p{i}.html": f"<title>Page {i}</title><h1>Page {i}</h1>" for i in range(count)},
    }
    return {
        "kind": "html",
        "entry": "index.html",
        "viewport": "desktop",
        "files": [
            {"path": k, "data": base64.b64encode(v.encode()).decode()} for k, v in files.items()
        ],
    }


async def test_collects_real_images_and_links_without_clicking_or_models(monkeypatch):
    monkeypatch.setattr(
        browser, "call_llm", lambda *a, **k: pytest.fail("No model in connection stage")
    )
    result = await snapshots.collect(source(3))
    assert result["mode"] == "snapshot" and result["clicks"] == 0
    assert len(result["pages"]) == 4 and all(
        p["state"] == "loaded" and p["image"].startswith("data:image/jpeg;base64,")
        for p in result["pages"]
    )
    assert next(p for p in result["pages"] if p["url"] == "/index.html")["label"] == "Home"
    assert any(e["from"] == "/index.html" and e["to"] == "/p2.html" for e in result["edges"])
    assert not result["limit_reached"]
    assert all("127.0.0.1" not in p["url"] for p in result["pages"])


async def test_seller_capture_waits_for_menu_and_replaces_stale_preview(monkeypatch):
    monkeypatch.setattr(snapshots.marketlog_features, "seller", lambda source: True)
    data = source(0)
    data["inspection"] = {"capture_ready": True}
    data["preview"] = "stale"
    html = """<meta charset="utf-8"><body>마켓로그를 불러오는 중
    <script>setTimeout(() => { document.body.innerHTML =
      '<button>사장님 등록 상품</button>' }, 900)</script>"""
    data["files"][0]["data"] = base64.b64encode(html.encode()).decode()
    (page,) = (await snapshots.collect(data))["pages"]
    assert page["feature_controls"] == ["사장님 등록 상품"]
    assert page["image"].startswith("data:image/jpeg;base64,")


async def test_parallel_pages_stay_bounded_and_do_not_duplicate_completed_captures(monkeypatch):
    original = browser.open_page
    active = 0
    peak = 0

    @asynccontextmanager
    async def delayed(*args, **kwargs):
        nonlocal active, peak
        async with original(*args, **kwargs) as value:

            async def route(request):
                nonlocal active, peak
                active += 1
                peak = max(peak, active)
                try:
                    await asyncio.sleep(0.2)
                    await request.fallback()
                finally:
                    active -= 1

            await value[0].context.route("**/p*.html", route)
            yield value

    monkeypatch.setattr(browser, "open_page", delayed)
    first = await snapshots.collect(source(), max_pages=5)
    assert 2 <= peak <= snapshots.c.SNAPSHOT_CONCURRENCY
    assert sum(p["state"] == "loaded" for p in first["pages"]) == 5 and first["limit_reached"]
    original_image = first["pages"][0]["image"]
    second = await snapshots.collect(source(), checkpoint=first, max_pages=10)
    assert len(second["pages"]) == 7 and not second["limit_reached"]
    assert second["pages"][0]["image"] == original_image


async def test_deadline_keeps_uncollected_urls_pending_instead_of_marking_them_done(monkeypatch):
    original = browser.open_page

    @asynccontextmanager
    async def delayed(*args, **kwargs):
        async with original(*args, **kwargs) as value:
            pending = set()

            async def route(request):
                task = asyncio.current_task()
                pending.add(task)
                try:
                    await asyncio.sleep(10)
                    await request.fallback()
                finally:
                    pending.discard(task)

            await value[0].context.route("**/p*.html", route)
            try:
                yield value
            finally:
                # 수집 기한이 끝난 뒤 모의 응답이 다음 테스트까지 남지 않게 정리한다.
                for task in pending:
                    task.cancel()
                await asyncio.gather(*pending, return_exceptions=True)

    monkeypatch.setattr(browser, "open_page", delayed)
    saved = []

    async def progress(result):
        saved.append(result)

    result = await snapshots.collect(source(), timeout=2.5, on_progress=progress)
    assert result["time_limited"] and result["limit_reached"]
    assert result["pages"][0]["image"] and any(p["state"] == "pending" for p in result["pages"])
    assert saved[-1]["pages"] == result["pages"]


async def test_pause_keeps_finished_images_and_remaining_addresses():
    saved = []

    async def progress(result):
        saved.append(result)

    async def pause():
        return bool(saved and saved[-1]["pages"][0].get("image"))

    first = await snapshots.collect(source(), on_progress=progress, should_pause=pause)
    assert first["paused"] and first["pages"][0]["image"] and first["limit_reached"]
    second = await snapshots.collect(source(), checkpoint=first)
    assert not second["paused"] and not second["limit_reached"]
    assert second["pages"][0]["image"] == first["pages"][0]["image"]


async def test_capture_failure_does_not_invent_a_screenshot(monkeypatch):
    original = browser.open_page

    @asynccontextmanager
    async def no_image(*args, **kwargs):
        async with original(*args, **kwargs) as value:

            async def failed(**kwargs):
                raise RuntimeError("fixture capture failure")

            value[0].screenshot = failed
            yield value

    monkeypatch.setattr(browser, "open_page", no_image)
    result = await snapshots.collect(source(0))
    assert result["pages"][0]["state"] == "loaded" and result["pages"][0]["capture_error"]
    assert not result["pages"][0].get("image")


async def test_short_entry_fade_finishes_before_capture():
    src = {
        "kind": "html",
        "entry": "index.html",
        "files": [
            {
                "path": "index.html",
                "data": base64.b64encode(
                    b"<title>Fade fixture</title><body style='opacity:.4'><h1>Ready "
                    b"view</h1><script>setTimeout(()=>document.body.style.opacity=1,650)</script>"
                ).decode(),
            }
        ],
    }
    result = await snapshots.collect(src)
    assert result["pages"][0]["capture_ready"] is True
    assert result["pages"][0]["image"]


async def test_same_url_pattern_pages_are_capped_so_other_flows_get_room(monkeypatch):
    """/course/<언어>/ko 처럼 틀이 같은 화면은 정해진 수만 수집하고 /register는 남긴다."""
    import http.server
    import threading

    pages = {
        "/": "".join(f'<a href="/course/l{i}/ko">c{i}</a>' for i in range(8))
        + '<a href="/register">r</a>'
    }
    pages.update({f"/course/l{i}/ko": f"<title>C{i}</title><h1>C{i}</h1>" for i in range(8)})
    pages["/register"] = "<title>Register</title><h1>Register</h1>"

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = pages.get(self.path.split("?")[0], "").encode()
            self.send_response(200 if body else 404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"

    async def allow_local(url, trusted_origin=None):
        return url

    monkeypatch.setattr(browser, "validate_url", allow_local)
    try:
        result = await snapshots.collect({"kind": "url", "url": base + "/"})
    finally:
        server.shutdown()
    urls = [p["url"] for p in result["pages"]]
    course = [u for u in urls if "/course/" in u]
    assert len(course) <= snapshots.c.SNAPSHOT_SAME_PATTERN_LIMIT
    assert any(u.endswith("/register") for u in urls)
    # 걸러진 화면으로 가는 선은 남기지 않는다(없는 화면을 가리키지 않게)
    assert all(e["to"] in urls for e in result["edges"])


def _spa_server(*, nested_panels=False, product_detail=False):
    """주소가 하나이고 하단 메뉴(홈·지도·내 정보·로그아웃)로 화면만 바뀌는 작은 앱."""
    page = """<title>SPA</title><nav><button onclick="show('홈 화면')">홈</button>
<button onclick="show('지도 화면')">지도</button>
<button onclick="show('내 정보 화면')">내 정보</button>
<button onclick="show('로그아웃됨');window.__logout=1">로그아웃</button></nav>
<main id="m"><h1>홈 화면</h1><p>홈 화면홈 화면</p></main><script>
function show(t){document.getElementById('m').innerHTML='<h1>'+t+'</h1><p>'+t+t+'</p>'}
</script>"""
    if product_detail:
        page += """
<button type="button" aria-haspopup="dialog" onclick="showProduct()">사과 상품 상세</button>
<script>
function showProduct() {
  document.body.insertAdjacentHTML('beforeend',
    '<section role="dialog" aria-modal="true"><div data-navigation>' +
    '<button type="button" aria-pressed="true" onclick="selectDetail(this)">상품설명</button>' +
    '<button type="button" aria-pressed="false" onclick="selectDetail(this)">가게정보</button>' +
    '<button type="button" aria-pressed="false" onclick="selectDetail(this)">레시피 추천</button>' +
    '</div><p id="detail">상품설명 본문</p></section>');
}
function selectDetail(button) {
  button.parentElement.querySelectorAll('button')
    .forEach(b => b.setAttribute('aria-pressed', b === button));
  document.getElementById('detail').innerText = button.innerText + ' 본문';
}
</script>"""
    if nested_panels:
        page += """
<script>
const showScreen = show;
show = (title) => {
  showScreen(title);
  if (title !== '내 정보 화면') return;
  document.getElementById('m').insertAdjacentHTML('beforeend',
    '<button type="button" data-part="계정" ' +
    'onclick="editInfo(this.dataset.part)">계정 정보 수정</button>' +
    '<button type="button" data-part="점포" ' +
    'onclick="editInfo(this.dataset.part)">점포 정보 수정</button>');
};
function editInfo(part) {
  document.getElementById('m').innerHTML = '<h1>' + part + ' 수정 폼</h1>' +
    '<form method="POST" action="/save"><input aria-label="이름"><button>저장</button></form>';
  fetch('/mutation', { method: 'POST' }).catch(() => {});
}
</script>"""

    return _web_fixture(page)


def _web_fixture(page):
    import http.server
    import threading

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(page.encode())

        def do_POST(self):
            self.server.write_requests.append(self.path)
            self.send_response(204)
            self.end_headers()

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.write_requests = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/"


async def test_sandbox_single_page_app_collects_one_screen_per_menu_button(monkeypatch):
    """샌드박스 앱은 주소가 하나여도 메뉴마다 한 장씩 모으고 로그아웃은 누르지 않는다."""
    server, url = _spa_server()
    monkeypatch.setattr(browser.settings, "sandbox_origins", url)
    try:
        result = await snapshots.collect({"kind": "web", "url": url})
    finally:
        server.shutdown()
    clicked = [p for p in result["pages"] if p.get("via") == "click"]
    labels = [p["label"] for p in result["pages"]]
    # 홈은 눌러도 첫 화면과 같아 더하지 않는다. 로그아웃은 누르지 않는다
    assert {p["label"] for p in clicked} == {"지도", "내 정보"} and len(result["pages"]) == 3
    assert result["clicks"] == 3 and "로그아웃" not in labels
    assert all(p["image"] for p in result["pages"])
    assert any(e["label"] == "지도" for e in result["edges"])


@pytest.mark.parametrize("fails,expected", [(2, "captured"), (3, "failed")])
async def test_seller_retries_menu_twice_without_assuming_entry(monkeypatch, fails, expected):
    server, url = _spa_server(nested_panels=True)
    monkeypatch.setattr(browser.settings, "sandbox_origins", url)
    original = snapshots.marketlog_features.wait_for_menu
    attempts = 0

    async def wait_for_menu(page, *, account=False, home=False):
        nonlocal attempts
        if account:
            attempts += 1
            if attempts <= fails:
                raise TimeoutError("menu not ready")
        await original(page, account=account, home=home)

    monkeypatch.setattr(snapshots.marketlog_features, "wait_for_menu", wait_for_menu)
    data = {
        "kind": "web",
        "title": "마켓로그",
        "url": url + "/?role=merchant",
        "inspection": {"authenticated": True},
    }
    try:
        result = await snapshots.collect(data, max_pages=2, timeout=40)
    finally:
        server.shutdown()
    action = next(a for a in result["actions"] if a["label"] == "내 정보")
    assert attempts == 3
    assert action["retries"] == 2 and action["status"] == expected
    assert any(p.get("label") == "내 정보" for p in result["pages"]) == (expected == "captured")
    assert server.write_requests == []


async def test_only_empty_seller_notifications_stop_background_discovery():
    check = snapshots.marketlog_features.empty_notifications
    async with browser.open_page(source(0)) as (page, _, _):
        await page.set_content(
            "<button>수정하기</button><section><div><h3>notifications 실시간 전통시장 알림</h3>"
            "</div><div id='message'>아직 새로운 알림이 없습니다.</div></section>"
        )
        assert await check(page, ["아이콘 버튼"])
        assert not await check(page, ["내 정보"])
        await page.locator("section").evaluate("el => el.hidden = true")
        assert not await check(page, ["아이콘 버튼"])
        await page.locator("section").evaluate("el => el.hidden = false")
        await page.locator("#message").evaluate("el => el.textContent = '새 알림'")
        assert not await check(page, ["아이콘 버튼"])


async def test_feature_recheck_opens_the_requested_menu_first(monkeypatch):
    server, url = _spa_server()
    monkeypatch.setattr(browser.settings, "sandbox_origins", url)
    try:
        result = await snapshots.collect(
            {"kind": "web", "url": url}, max_pages=2, focus=("내정보",)
        )
    finally:
        server.shutdown()
    assert [p["label"] for p in result["pages"] if p.get("via") == "click"] == ["내 정보"]
    assert server.write_requests == []


async def test_menu_buttons_are_not_clicked_on_ordinary_public_pages(monkeypatch):
    """샌드박스도 로그인도 아니면 클릭하지 않는다(공개 사이트는 읽기만 한다)."""
    server, url = _spa_server()

    async def allow_local(address, trusted_origin=None):
        return address

    monkeypatch.setattr(browser, "validate_url", allow_local)
    try:
        result = await snapshots.collect({"kind": "web", "url": url})
    finally:
        server.shutdown()
    assert result["clicks"] == 0 and len(result["pages"]) == 1


async def test_nested_edit_panels_are_captured_without_writes(monkeypatch):
    server, url = _spa_server(nested_panels=True)
    monkeypatch.setattr(browser.settings, "sandbox_origins", url)
    monkeypatch.setattr(snapshots.c, "SNAPSHOT_STATE_SETTLE_MS", 100)
    try:
        result = await snapshots.collect({"kind": "web", "url": url})
    finally:
        server.shutdown()
    edits = {p["label"]: p for p in result["pages"] if "정보 수정" in p["label"]}
    assert set(edits) == {"계정 정보 수정", "점포 정보 수정"}
    for label, page in edits.items():
        assert page["image"]
        assert {"from": url + "#내 정보", "to": page["url"], "label": label} in result["edges"]
    assert result["blocked_request_count"] >= 2
    assert server.write_requests == []


async def test_collects_the_tabs_inside_a_product_dialog(monkeypatch):
    server, url = _spa_server(product_detail=True)
    monkeypatch.setattr(browser.settings, "sandbox_origins", url)
    monkeypatch.setattr(snapshots.c, "SNAPSHOT_STATE_SETTLE_MS", 100)
    try:
        result = await snapshots.collect({"kind": "web", "url": url})
    finally:
        server.shutdown()
    detail_pages = [
        p for p in result["pages"] if p["label"] in ("사과 상품 상세", "가게정보", "레시피 추천")
    ]
    assert len(detail_pages) == 3 and all(p["image"] for p in detail_pages)
    assert {e["label"] for e in result["edges"] if e["from"] == url + "#사과 상품 상세"} == {
        "가게정보",
        "레시피 추천",
    }


async def test_collects_semantic_and_unannotated_controls_in_an_unrelated_app(monkeypatch):
    server, url = _web_fixture("""
      <title>Scheduling</title>
      <main>
        <button type="button" aria-controls="calendar" aria-expanded="false"
          onclick="calendar.hidden=false;this.setAttribute('aria-expanded','true')">Workspace</button>
        <section id="calendar" hidden>
          <h1>Room availability</h1>
          <button type="button" onclick="hours.hidden=false">Skyline</button>
          <button type="button" onclick="fetch('/save',{method:'POST'})">Save changes</button>
          <div id="hours" hidden>Tuesday 14:00–17:00</div>
        </section>
      </main>
    """)
    monkeypatch.setattr(browser.settings, "sandbox_origins", url)
    monkeypatch.setattr(snapshots.c, "SNAPSHOT_STATE_SETTLE_MS", 100)
    try:
        result = await snapshots.collect({"kind": "web", "url": url})
    finally:
        server.shutdown()
    screens = {p["label"]: p for p in result["pages"]}
    assert screens["Workspace"]["image"] and screens["Skyline"]["image"]
    assert {
        "from": url + "#Workspace",
        "to": url + "#Workspace/Skyline",
        "label": "Skyline",
    } in result["edges"]
    assert "Save changes" not in screens
    assert server.write_requests == []


async def test_distinct_rows_nested_controls_scroll_and_safe_confirmation(monkeypatch):
    server, url = _web_fixture("""
      <title>Meeting rooms</title>
      <button onclick="edit('North')">Edit</button>
      <button onclick="edit('South')">Edit</button>
      <button onclick="removeRoom()">Delete</button>
      <form action="/publish" method="post"><button type="submit">Submit</button></form>
      <button onclick="document.querySelector('dialog').showModal()">Schedule</button>
      <dialog style="width:320px;height:220px;overflow:auto">
        <button onclick="slots.hidden=false">Options</button>
        <section hidden id="slots">
          <button onclick="day.textContent='Monday'">Monday</button>
          <button onclick="day.textContent='Tuesday'">Tuesday</button>
          <p id="day">Monday</p>
          <div style="height:240px"></div>
          <button onclick="details.hidden=false">Details</button>
          <p id="details" hidden>Additional hours</p>
        </section>
      </dialog>
      <script>
        function edit(value) {document.body.innerHTML='<input value="'+value+'">';}
        function removeRoom() {
          document.body.innerHTML='<section role="dialog">Really remove?' +
            '<button onclick="confirmRemoval()">Confirm</button>' +
            '<button>Cancel</button></section>';
        }
        function confirmRemoval() {fetch('/remove',{method:'POST'});}
      </script>
    """)
    monkeypatch.setattr(browser.settings, "sandbox_origins", url)
    monkeypatch.setattr(snapshots.c, "SNAPSHOT_STATE_SETTLE_MS", 100)
    monkeypatch.setattr(snapshots.c, "SNAPSHOT_BLANK_RETRIES", 0)
    try:
        first = await snapshots.collect({"kind": "web", "url": url}, max_pages=2)
        assert first["pending_actions"] > 0 and first["limit_reached"]
        result = await snapshots.collect({"kind": "web", "url": url}, checkpoint=first)
    finally:
        server.shutdown()
    actions = {a["label"]: a["status"] for a in result["actions"]}
    assert actions["Edit"] == actions["Edit (2)"] == "captured"
    assert actions["Delete"] == "confirmation" and "Confirm" not in actions
    assert actions["Submit"] == "protected" and server.write_requests == []
    assert actions["Monday"] == "unchanged" and actions["Tuesday"] == "captured"
    assert actions["Details"] == "captured"
    assert any(p.get("via") == "scroll" and "Tuesday" in p["label"] for p in result["pages"])
    assert result["pending_actions"] == 0


async def test_missing_row_rechecked_once_without_falling_back_or_confirming(monkeypatch):
    server, url = _web_fixture("""
      <title>Items</title>
      <button onclick="removeItem(1)">Delete</button>
      <button onclick="removeItem(2)">Delete</button>
      <button onclick="removeItem(3)">Delete</button>
      <script>
        function removeItem(id) {
          document.body.innerHTML='<section role="dialog">Remove item '+id+'?' +
            '<button onclick="confirmRemoval()">Confirm</button><button>Cancel</button></section>';
        }
        function confirmRemoval() {fetch('/remove',{method:'POST'});}
      </script>
    """)
    monkeypatch.setattr(browser.settings, "sandbox_origins", url)
    monkeypatch.setattr(snapshots.c, "SNAPSHOT_BLANK_RETRIES", 0)
    monkeypatch.setattr(snapshots.c, "SNAPSHOT_MISSING_WAITS_MS", (10,))
    monkeypatch.setattr(snapshots.c, "SNAPSHOT_STATE_LIMIT", 3)
    original = browser.open_page
    resumed = False

    @asynccontextmanager
    async def partial_list(source, *args, **kwargs):
        assert kwargs["read_only"]
        async with original(source, *args, **kwargs) as opened:
            if source is not initial:
                # 첫 재현에는 한 행, 이어서 확인할 때는 두 행만 나타난다.
                await opened[0].evaluate(
                    "n=>[...document.querySelectorAll('button')].slice(n).forEach(b=>b.remove())",
                    2 if resumed else 1,
                )
            yield opened

    initial = {"kind": "web", "url": url}
    monkeypatch.setattr(browser, "open_page", partial_list)
    try:
        first = await snapshots.collect(initial)
        assert first["pending_actions"] == 2
        resumed = True
        result = await snapshots.collect(initial, checkpoint=first)
    finally:
        server.shutdown()
    assert [(a["label"], a["status"]) for a in result["actions"]] == [
        ("Delete", "confirmation"),
        ("Delete (2)", "confirmation"),
        ("Delete (3)", "missing"),
    ]
    assert result["pending_actions"] == 0 and result["attempts"] == 5
    assert result["clicks"] == 2 and server.write_requests == []


async def test_discovers_links_that_appear_only_after_opening_a_menu(monkeypatch):
    server, url = _web_fixture("""
      <title>Help</title>
      <button onclick="this.outerHTML='<a href=/guide>Guide</a>'">Resources</button>
      <script>if(location.pathname==='/guide')document.body.innerHTML='Guide';</script>
    """)
    monkeypatch.setattr(browser.settings, "sandbox_origins", url)
    monkeypatch.setattr(snapshots.c, "SNAPSHOT_BLANK_RETRIES", 0)
    try:
        result = await snapshots.collect({"kind": "web", "url": url})
    finally:
        server.shutdown()
    assert any(p["url"] == url + "guide" and p["image"] for p in result["pages"])
    assert {"from": url + "#Resources", "to": url + "guide", "label": "Guide"} in result["edges"]
