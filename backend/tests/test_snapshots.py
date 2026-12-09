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

            async def route(request):
                await asyncio.sleep(10)
                await request.fallback()

            await value[0].context.route("**/p*.html", route)
            yield value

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


def _spa_server():
    """주소가 하나이고 하단 메뉴(홈·지도·내 정보·로그아웃)로 화면만 바뀌는 작은 앱."""
    import http.server
    import threading

    page = """<title>SPA</title><nav><button onclick="show('홈 화면')">홈</button>
<button onclick="show('지도 화면')">지도</button>
<button onclick="show('내 정보 화면')">내 정보</button>
<button onclick="show('로그아웃됨');window.__logout=1">로그아웃</button></nav>
<main id="m"><h1>홈 화면</h1><p>홈 화면홈 화면</p></main><script>
function show(t){document.getElementById('m').innerHTML='<h1>'+t+'</h1><p>'+t+t+'</p>'}
</script>"""

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(page.encode())

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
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
