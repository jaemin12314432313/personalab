"""연결 단계의 빠른 문서·화면 수집. 조작·모델 호출·사용성 평가는 수행하지 않는다."""

import asyncio
import base64
import re
from copy import deepcopy
from datetime import UTC, datetime
from time import monotonic
from urllib.parse import unquote, urljoin, urlsplit

from app.core import config as c
from app.services import browser, site_map

STATE_SKIP = re.compile(r"로그아웃|log\s*out|sign\s*out", re.I)

# 메뉴에 직접 연결된 주소를 먼저 수집하고 하단의 반복 링크는 뒤로 둔다.
READ_SNAPSHOT = (
    """(limit) => {
 const data=("""
    + site_map.READ_PAGE
    + """)(limit);
 const anchors=[...document.querySelectorAll('a[href]')].slice(0,limit);
 data.links=data.links.map((link,i)=>({...link,menu:Boolean(anchors[i]?.closest('nav,[role=navigation],header,aside'))})).sort((a,b)=>Number(b.menu)-Number(a.menu));
 return data;
}"""
)
READY = """() => {
 const body=document.body;if(!body||Number(getComputedStyle(body).opacity)<.98)return false;
 return [...document.images].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&r.bottom>0&&r.top<innerHeight;}).every(e=>e.complete);
}"""  # noqa: E501


async def collect(
    source,
    viewport="desktop",
    *,
    checkpoint=None,
    on_progress=None,
    should_pause=None,
    max_pages=None,
    timeout=None,
):
    previous = deepcopy(checkpoint or {}) if (checkpoint or {}).get("mode") == "snapshot" else {}
    pages = {p["url"]: p for p in previous.get("pages", [])}
    edges = previous.get("edges", [])
    excluded = set()
    blocked = []
    overflow = previous.get("discovery_limited", False)
    page_limit = max_pages or c.SNAPSHOT_PAGE_STEP
    time_limit = timeout or c.SNAPSHOT_TIME_STEP
    started = monotonic()
    timed_out = False
    paused = False
    error = None
    clicks = 0
    save_lock = asyncio.Lock()

    def result():
        return {
            "mode": "snapshot",
            "pages": list(pages.values()),
            "edges": edges,
            "excluded_count": previous.get("excluded_count", 0) + len(excluded),
            "limit_reached": overflow or any(p["state"] == "pending" for p in pages.values()),
            "discovery_limited": overflow,
            "max_pages": page_limit,
            "max_discovered": c.EXPLORATION_MAX_DISCOVERED,
            "scanned_at": datetime.now(UTC).isoformat(),
            "blocked_request_count": len(blocked),
            "time_limited": timed_out,
            "paused": paused,
            "error": error,
            "collection_seconds": round(monotonic() - started, 2),
            "concurrency": c.SNAPSHOT_CONCURRENCY,
            "clicks": clicks,
        }

    async def publish():
        if on_progress:
            async with save_lock:
                await on_progress(deepcopy(result()))

    try:
        async with asyncio.timeout(time_limit):
            async with browser.open_page(
                source, viewport, navigation_timeout_ms=c.SNAPSHOT_NAVIGATION_MS
            ) as (initial_page, base, restricted):
                blocked = restricted
                initial = initial_page.url

                def pattern_of(key):
                    """같은 틀 화면을 묶는 키(첫 경로, 깊이). 업로드 HTML은 묶지 않는다."""
                    parts = [x for x in urlsplit(key).path.split("/") if x]
                    return (parts[0], len(parts)) if len(parts) >= 2 else None

                def same_pattern_full(key):
                    if source["kind"] == "html":
                        return False
                    pattern = pattern_of(key)
                    return (
                        pattern is not None
                        and sum(pattern_of(k) == pattern for k in pages)
                        >= c.SNAPSHOT_SAME_PATTERN_LIMIT
                    )

                def add(url, label="", parent=None):
                    nonlocal overflow
                    try:
                        u = urlsplit(url)
                        if (
                            u.scheme not in ("http", "https")
                            or u.username
                            or u.password
                            or browser.origin(url) != base
                            or site_map.UNSAFE_PATH.search(unquote(u.path + "?" + u.query))
                            or site_map.ASSET_PATH.search(u.path)
                        ):
                            excluded.add(url)
                            return
                        key = site_map.public_url(site_map.page_key(url), source)
                    except ValueError:
                        return
                    if key not in pages and same_pattern_full(key):
                        return
                    if parent is not None and len(edges) < c.EXPLORATION_MAX_DISCOVERED * 4:
                        edge = {
                            "from": site_map.public_url(parent, source),
                            "to": key,
                            "label": label[:160],
                        }
                        if edge not in edges:
                            edges.append(edge)
                    if key in pages:
                        return
                    if len(pages) >= c.EXPLORATION_MAX_DISCOVERED:
                        overflow = True
                        return
                    pages[key] = {
                        "url": key,
                        "label": label or key,
                        "state": "pending",
                        "issues": [],
                    }

                add(initial, source.get("title", ""))
                if source["kind"] == "html":
                    for file in source.get("files", []):
                        if file["path"].lower().endswith((".html", ".htm")):
                            add(urljoin(initial, "/" + file["path"]), file["path"])
                initial_key = site_map.public_url(initial, source)

                async def shoot(page):
                    """이미지가 너무 작으면(빈 화면) 잠시 뒤 다시 찍어 큰 쪽을 쓴다."""

                    async def once():
                        return await page.screenshot(
                            type="jpeg",
                            quality=45,
                            animations="disabled",
                            timeout=c.SNAPSHOT_CAPTURE_MS,
                        )

                    data = await once()
                    for _ in range(c.SNAPSHOT_BLANK_RETRIES):
                        if len(data) >= c.SNAPSHOT_BLANK_IMAGE_BYTES:
                            break
                        await page.wait_for_timeout(c.SNAPSHOT_BLANK_RETRY_WAIT_MS)
                        again = await once()
                        # 다시 찍어도 거의 그대로면 원래 단순한 화면이라 더 기다리지 않는다
                        changed = len(again) > len(data) * c.SNAPSHOT_BLANK_CHANGE_RATIO
                        data = max(data, again, key=len)
                        if not changed:
                            break
                    return data

                LABEL_ICON = re.compile(
                    r"^[a-z][a-z_]+$"
                )  # 아이콘 글자(예: map, center_focus_strong)

                def state_label(text):
                    words = (text or "").split()
                    if len(words) > 1 and LABEL_ICON.match(words[0]):
                        words = words[1:]
                    return " ".join(words)[:40] or "화면"

                async def capture_states(page, key):
                    """주소가 안 바뀌는 화면(전체 메뉴·탭)을 눌러 모은다. 로그인했거나 샌드박스인
                    앱에서만 호출하고, 위험한 이름(삭제·탈퇴·로그아웃 등)은 누르지 않는다."""
                    nonlocal clicks
                    screen, _ = await browser.observe(page)
                    seen = {browser.state_fingerprint(screen)}
                    labels = []
                    for e in screen["elements"]:
                        text = state_label(e["text"])
                        if (
                            e.get("navigation")
                            and e.get("nav_kind") == "global"
                            and not browser.SENSITIVE.search(e["text"])
                            and not STATE_SKIP.search(e["text"])
                            and text not in labels
                        ):
                            labels.append(text)
                    for label in labels[: c.SNAPSHOT_STATE_LIMIT]:
                        if len(pages) >= c.EXPLORATION_MAX_DISCOVERED:
                            break
                        try:
                            # 앞서 연 화면이 메뉴를 가릴 수 있어 메뉴마다 첫 화면을 새로 연다
                            await page.goto(
                                initial,
                                wait_until="domcontentloaded",
                                timeout=c.SNAPSHOT_NAVIGATION_MS,
                            )
                            await browser.settle(page)
                            screen, _ = await browser.observe(page)
                            target = next(
                                (
                                    e
                                    for e in screen["elements"]
                                    if e.get("navigation") and state_label(e["text"]) == label
                                ),
                                None,
                            )
                            if target is None:
                                continue
                            locator = page.locator(f'[data-personalab-element="{target["id"]}"]')
                            await locator.click(timeout=c.SNAPSHOT_NAVIGATION_MS)
                            clicks += 1
                            await page.wait_for_timeout(c.SNAPSHOT_STATE_SETTLE_MS)
                            await browser.settle(page)
                            shown, _ = await browser.observe(page)
                            fingerprint = browser.state_fingerprint(shown)
                            if fingerprint in seen:
                                continue  # 눌러도 같은 화면이면 더하지 않는다
                            seen.add(fingerprint)
                            image = await shoot(page)
                        except Exception:  # 한 메뉴가 안 눌려도 나머지는 계속 모은다
                            continue
                        state_key = f"{key}#{label}"
                        pages[state_key] = {
                            "url": state_key,
                            "label": label,
                            "state": "loaded",
                            "issues": [],
                            "capture_ready": True,
                            "via": "click",
                            "final_url": key,
                            "image": "data:image/jpeg;base64," + base64.b64encode(image).decode(),
                            "captured_at": datetime.now(UTC).isoformat(),
                        }
                        if len(edges) < c.EXPLORATION_MAX_DISCOVERED * 4:
                            edges.append({"from": key, "to": state_key, "label": label})
                        await publish()

                async def capture(page, key, row, already_open=False):
                    target = urljoin(initial, key) if source["kind"] == "html" else key
                    try:
                        if not already_open:
                            response = await page.goto(
                                target,
                                wait_until="domcontentloaded",
                                timeout=c.SNAPSHOT_NAVIGATION_MS,
                            )
                            if response and response.status >= 400:
                                row.update(state="error", error=f"HTTP {response.status}")
                                return
                        # 기다림은 짧게 제한한다. 전체 네트워크 완료나 클릭 결과는 기다리지 않는다.
                        await page.wait_for_timeout(100)
                        try:
                            await page.wait_for_function(READY, timeout=c.SNAPSHOT_READY_MS)
                            ready = True
                        except Exception:
                            ready = False
                        data = await page.evaluate(READ_SNAPSHOT, c.EXPLORATION_MAX_DISCOVERED)
                        row.update(
                            state="loaded",
                            capture_ready=ready,
                            label=data["title"] or row["label"],
                            issues=data["issues"],
                            controls=data["controls"],
                            final_url=site_map.public_url(page.url, source),
                        )
                        if data["links_truncated"]:
                            nonlocal overflow
                            overflow = True
                        for link in data["links"]:
                            if browser.SENSITIVE.search(link["label"]):
                                excluded.add(link["url"])
                                continue
                            add(link["url"], link["label"], page.url)
                        try:
                            image = (
                                source.get("preview")
                                if already_open
                                and source.get("inspection", {}).get("capture_ready") is True
                                and source.get("viewport", viewport) == viewport
                                else None
                            )
                            row["image"] = (
                                image
                                or "data:image/jpeg;base64,"
                                + base64.b64encode(await shoot(page)).decode()
                            )
                            row["captured_at"] = datetime.now(UTC).isoformat()
                            row.pop("capture_error", None)
                        except Exception:
                            row["capture_error"] = "화면 이미지를 저장하지 못했어요."
                    except asyncio.CancelledError:
                        # 남은 주소는 pending으로 유지하고, 읽은 문서/캡처는 그대로 보존한다.
                        raise
                    except Exception:
                        row.update(state="error", error="페이지 응답 지연 또는 접근 제한")
                    finally:
                        if not asyncio.current_task().cancelling():
                            await publish()

                await publish()
                attempted = sum(p["state"] != "pending" for p in pages.values())
                if pages[initial_key]["state"] == "pending" and attempted < page_limit:
                    await capture(initial_page, initial_key, pages[initial_key], True)
                    attempted += 1
                if (
                    source["kind"] == "web"
                    and pages[initial_key]["state"] == "loaded"
                    and (
                        browser.session_active()
                        or browser.origin(initial) in browser.sandbox_origins()
                    )
                ):
                    state_tab = await initial_page.context.new_page()
                    try:
                        await state_tab.goto(
                            initial, wait_until="domcontentloaded", timeout=c.SNAPSHOT_NAVIGATION_MS
                        )
                        await browser.settle(state_tab)
                        await capture_states(state_tab, initial_key)
                    except Exception:  # 눌러 보는 수집이 실패해도 링크로 모은 화면은 그대로 둔다
                        pass
                    finally:
                        await state_tab.close()
                tabs = [initial_page]
                for _ in range(c.SNAPSHOT_CONCURRENCY - 1):
                    tab = await initial_page.context.new_page()
                    tab.on("dialog", lambda dialog: dialog.dismiss())
                    tab.on("popup", lambda popup: popup.close())
                    tabs.append(tab)
                while attempted < page_limit:
                    if should_pause and await should_pause():
                        paused = True
                        break
                    pending = [
                        (key, row) for key, row in pages.items() if row["state"] == "pending"
                    ][: min(len(tabs), page_limit - attempted)]
                    if not pending:
                        break
                    attempted += len(pending)
                    await asyncio.gather(
                        *(capture(tabs[i], key, row) for i, (key, row) in enumerate(pending))
                    )
    except TimeoutError:
        timed_out = True
    except asyncio.CancelledError:
        raise
    except Exception:
        error = "일부 화면을 불러오지 못했어요. 저장된 이미지와 주소를 확인하세요."
    await publish()
    return result()
