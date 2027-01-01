"""로그인 세션 또는 테스트 주소에서 메뉴와 폼을 읽기 전용으로 살펴본다."""

import asyncio
import base64
from copy import deepcopy
from datetime import UTC, datetime
from time import monotonic
from urllib.parse import unquote, urljoin, urlsplit

from app.core import config as c
from app.services import browser, marketlog_features, site_map
from app.services import snapshot_controls as controls

# 메뉴에 직접 연결된 주소를 먼저 수집하고 하단의 반복 링크는 뒤로 둔다.
READ_SNAPSHOT = (
    """(limit) => {
 const data=("""
    + site_map.READ_PAGE
    + r""")(limit);
 const anchors=[...document.querySelectorAll('a[href]')].slice(0,limit);
 data.links=data.links.map((link,i)=>({...link,menu:Boolean(anchors[i]?.closest('nav,[role=navigation],header,aside'))})).sort((a,b)=>Number(b.menu)-Number(a.menu));
 const elements=document.querySelectorAll('button,[role=tab],[role=menuitem],summary');
 data.feature_controls=[...new Set([...elements]
   .filter(e=>e.getClientRects().length && getComputedStyle(e).visibility!=='hidden')
   .map(e=>(e.getAttribute('aria-label')||e.innerText||'').trim().split('\n')
     .map(t=>t.trim()).find(t=>t&&!/^[a-z]+(?:_[a-z]+)+$/.test(t)))
   .filter(t=>t && t.length<=64 && !/@|:\/\/|\d[\d -]{7,}\d/.test(t)))].slice(0,limit);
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
    test_location=None,
    focus=(),
):
    def relevance(labels):
        text = "".join(" ".join(labels).lower().split())
        return not any(word in text for word in focus)

    previous = deepcopy(checkpoint or {}) if (checkpoint or {}).get("mode") == "snapshot" else {}
    pages = {p["url"]: p for p in previous.get("pages", [])}
    edges = previous.get("edges", [])
    excluded = set()
    blocked = []
    overflow = previous.get("discovery_limited", False)
    page_limit = max_pages or c.SNAPSHOT_PAGE_STEP
    time_limit = timeout or c.SNAPSHOT_TIME_STEP
    seller = marketlog_features.seller(source)
    merchant_session = seller and source.get("inspection", {}).get("authenticated") is True
    started = monotonic()
    timed_out = False
    paused = False
    error = None
    clicks = previous.get("clicks", 0)
    actions = previous.get("actions", [])
    state_attempts = 0
    additional_blocked = previous.get("blocked_request_count", 0)
    save_lock = asyncio.Lock()

    def result():
        pending = sum(a["status"] == "pending" for a in actions)
        return {
            "mode": "snapshot",
            "pages": list(pages.values()),
            "edges": edges,
            "excluded_count": previous.get("excluded_count", 0) + len(excluded),
            "actions": actions,
            "attempts": previous.get("attempts", 0) + state_attempts,
            "pending_actions": pending,
            "limit_reached": overflow
            or bool(pending)
            or any(p["state"] == "pending" for p in pages.values()),
            "discovery_limited": overflow,
            "max_pages": page_limit,
            "max_discovered": c.EXPLORATION_MAX_DISCOVERED,
            "scanned_at": datetime.now(UTC).isoformat(),
            "blocked_request_count": len(blocked) + additional_blocked,
            "time_limited": timed_out,
            "paused": paused,
            "error": error,
            "collection_seconds": round(monotonic() - started, 2),
            "concurrency": c.SNAPSHOT_CONCURRENCY,
            "clicks": clicks,
            **({k: previous[k] for k in ("feature_review",) if k in previous}),
        }

    async def publish():
        if on_progress:
            async with save_lock:
                await on_progress(deepcopy(result()))

    try:
        async with asyncio.timeout(time_limit), browser.shared_browser():
            async with browser.open_page(
                source,
                viewport,
                navigation_timeout_ms=c.SNAPSHOT_NAVIGATION_MS,
                read_only=True,
                test_location=test_location,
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
                        and sum(
                            pattern_of(k) == pattern and not p.get("via") for k, p in pages.items()
                        )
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
                            "from": parent
                            if parent in pages
                            else site_map.public_url(parent, source),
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

                trusted_app = browser.is_authorized_test_source(source)
                can_open_panels = source["kind"] == "web" and (
                    trusted_app or browser.session_active()
                )
                seen_views = {row["fingerprint"] for row in pages.values() if "fingerprint" in row}
                todo = [a for a in actions if a["status"] == "pending"]

                def enqueue(screen, root, path, parent, previous_targets=None):
                    nonlocal overflow
                    for label, (element, policy) in controls.targets(screen, trusted_app).items():
                        if (
                            label in path
                            or element.get("pressed") == "true"
                            or element.get("selected")
                        ):
                            continue
                        if (
                            previous_targets
                            and label in previous_targets
                            and (
                                previous_targets[label][0]["dialog"] == element["dialog"]
                                and previous_targets[label][0]["controls"] == element["controls"]
                                and previous_targets[label][0]["pressed"] == element["pressed"]
                            )
                        ):
                            # 배경에 그대로 남은 메뉴는 이미 짧은 경로에서 시도한다.
                            continue
                        if (
                            not path
                            and root != initial_key
                            and element["nav_kind"] == "global"
                            and not (
                                merchant_session
                                and label == "내 정보"
                                and not any(a["label"] == label for a in actions)
                            )
                        ):
                            continue
                        if len(actions) >= c.EXPLORATION_MAX_PENDING:
                            overflow = True
                            return
                        item = {
                            "root": root,
                            "parent": parent,
                            "path": [*path, label],
                            "label": label,
                            "status": "pending",
                            "priority": controls.priority(element, policy),
                        }
                        actions.append(item)
                        if policy == "skip":
                            item["status"] = "skipped"
                        elif seller and not focus and marketlog_features.option(path, label):
                            item["status"] = "skipped"
                            item["skip_reason"] = "observed_option"
                        elif len(path) >= c.SNAPSHOT_STATE_DEPTH:
                            item["status"] = "depth"
                            overflow = True
                        else:
                            todo.append(item)

                def discover_links(data, parent):
                    nonlocal overflow
                    if data["links_truncated"]:
                        overflow = True
                    for link in data["links"]:
                        if browser.SENSITIVE.search(link["label"]):
                            excluded.add(link["url"])
                            continue
                        add(link["url"], link["label"], parent)

                async def capture_lower_sections(page, row):
                    nonlocal overflow
                    for part in range(1, c.SNAPSHOT_SCROLL_PARTS + 1):
                        if not await controls.scroll_part(page, part):
                            return
                        if len(pages) >= c.EXPLORATION_MAX_DISCOVERED:
                            overflow = True
                            return
                        label = f"{row['label']} · 아래 {part}"
                        key = f"{row['url']}#scroll-{part}"
                        image = await shoot(page)
                        pages[key] = {
                            "url": key,
                            "label": label,
                            "state": "loaded",
                            "issues": [],
                            "path": row.get("path", [row["label"]]),
                            "capture_ready": True,
                            "via": "scroll",
                            "final_url": row["final_url"],
                            "image": "data:image/jpeg;base64," + base64.b64encode(image).decode(),
                            "captured_at": datetime.now(UTC).isoformat(),
                        }
                        edges.append({"from": row["url"], "to": key, "label": label})
                    if await controls.scroll_part(page, c.SNAPSHOT_SCROLL_PARTS + 1):
                        overflow = True

                async def discover_controls(page, key, row):
                    screen = await controls.observe(page)
                    row["fingerprint"] = await controls.fingerprint(page, screen)
                    seen_views.add(row["fingerprint"])
                    enqueue(screen, key, [], key)
                    await capture_lower_sections(page, row)

                def retry_or_finish(action, status):
                    attempts = action.get("retries", int(bool(action.get("recheck"))))
                    limit = c.SELLER_MENU_RETRIES if seller else 1
                    if attempts >= limit:
                        action["status"] = status
                        return
                    action["recheck"] = True
                    if seller:
                        action["retries"] = attempts + 1
                    todo.append(action)

                async def inspect_path(action):
                    nonlocal clicks, state_attempts, additional_blocked
                    state_attempts += 1
                    path = action["path"]
                    root = action["root"]
                    url = pages[root].get("final_url") or root
                    denied = []
                    try:
                        async with browser.open_page(
                            {**source, "url": url},
                            viewport,
                            read_only=True,
                            navigation_timeout_ms=c.SNAPSHOT_NAVIGATION_MS,
                            test_location=test_location,
                        ) as (page, _, denied):
                            interruptions = []
                            page.on("dialog", lambda _: interruptions.append("dialog"))
                            page.on("popup", lambda _: interruptions.append("popup"))
                            page.on("filechooser", lambda _: interruptions.append("file"))
                            if seller:
                                await marketlog_features.wait_for_menu(
                                    page, home=merchant_session and path[0] == "내 정보"
                                )
                            screen = await controls.observe(page)
                            for index, label in enumerate(path):
                                candidates = controls.targets(screen, trusted_app)
                                if label not in candidates:
                                    await browser.settle(page)
                                    candidates = controls.targets(
                                        await controls.observe(page), trusted_app
                                    )
                                    # 목록이 늦게 채워져도 같은 순번의 버튼만 찾는다.
                                    for delay in c.SNAPSHOT_MISSING_WAITS_MS:
                                        if label in candidates:
                                            break
                                        await page.wait_for_timeout(delay)
                                        candidates = controls.targets(
                                            await controls.observe(page), trusted_app
                                        )
                                if label not in candidates:
                                    retry_or_finish(action, "missing")
                                    return
                                target, policy = candidates[label]
                                if policy == "skip" or (
                                    policy == "preview" and index != len(path) - 1
                                ):
                                    action["status"] = "skipped"
                                    return
                                if policy == "preview":
                                    await controls.isolate_submission(page)
                                locator = page.locator(
                                    f'[data-personalab-element="{target["id"]}"]'
                                )
                                await locator.click(timeout=c.SNAPSHOT_NAVIGATION_MS)
                                clicks += 1
                                await page.wait_for_timeout(c.SNAPSHOT_STATE_SETTLE_MS)
                                if interruptions:
                                    action["status"] = interruptions[0]
                                    return
                                if seller and policy == "open" and label == "내 정보":
                                    await marketlog_features.wait_for_menu(page, account=True)
                                screen = await controls.observe(page)
                            signature = await controls.fingerprint(page, screen)
                            outcome = "captured"
                            if policy == "preview":
                                outcome = controls.preview_outcome(candidates, screen)
                                if outcome == "protected":
                                    action["status"] = outcome
                                    return
                            if (
                                seller
                                and action["label"] == "내 정보"
                                and signature == pages[action["parent"]].get("fingerprint")
                            ):
                                retry_or_finish(action, "unchanged")
                                return
                            if signature in seen_views:
                                action["status"] = (
                                    "unchanged"
                                    if signature == pages[action["parent"]].get("fingerprint")
                                    else "duplicate"
                                )
                                return
                            if policy != "preview":
                                await controls.scroll_part(page, 0)
                            image = await shoot(page)
                            if signature in seen_views:
                                action["status"] = "duplicate"
                                return
                            if len(pages) >= c.EXPLORATION_MAX_DISCOVERED:
                                return
                            seen_views.add(signature)
                            key = (
                                root
                                + "#"
                                + "/".join(
                                    step.replace("%", "%25").replace("/", "%2F").replace("#", "%23")
                                    for step in path
                                )
                            )
                            row = {
                                "url": key,
                                "label": path[-1],
                                "state": "loaded",
                                "issues": [],
                                "path": path,
                                "outcome": outcome,
                                "capture_ready": True,
                                "via": "click",
                                "fingerprint": signature,
                                "final_url": site_map.public_url(page.url, source),
                                "image": "data:image/jpeg;base64,"
                                + base64.b64encode(image).decode(),
                                "captured_at": datetime.now(UTC).isoformat(),
                            }
                            pages[key] = row
                            edges.append({"from": action["parent"], "to": key, "label": path[-1]})
                            action["status"] = outcome
                            if policy != "preview":
                                if seller and await marketlog_features.empty_notifications(
                                    page, path
                                ):
                                    return
                                enqueue(screen, root, path, key, candidates)
                                discover_links(
                                    await page.evaluate(
                                        READ_SNAPSHOT, c.EXPLORATION_MAX_DISCOVERED
                                    ),
                                    key,
                                )
                                await capture_lower_sections(page, row)
                    except Exception:
                        if action["status"] == "pending":
                            if seller and marketlog_features.important(action["label"]):
                                retry_or_finish(action, "failed")
                            else:
                                action["status"] = "failed"
                    finally:
                        additional_blocked += len(denied)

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
                        await page.wait_for_timeout(100)
                        try:
                            # 판매자 홈은 인증 복원 중 로딩 문구만 먼저 렌더링된다.
                            if seller:
                                from playwright.async_api import TimeoutError as MenuTimeout

                                for attempt in range(c.SELLER_MENU_RETRIES + 1):
                                    try:
                                        await marketlog_features.wait_for_menu(
                                            page, home=merchant_session and key == initial_key
                                        )
                                        break
                                    except MenuTimeout:
                                        if (
                                            not merchant_session
                                            or key != initial_key
                                            or attempt == c.SELLER_MENU_RETRIES
                                        ):
                                            raise
                                        await page.reload(
                                            wait_until="domcontentloaded",
                                            timeout=c.SNAPSHOT_NAVIGATION_MS,
                                        )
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
                            feature_controls=data.get("feature_controls", []),
                            final_url=site_map.public_url(page.url, source),
                        )
                        discover_links(data, key)
                        try:
                            image = (
                                source.get("preview")
                                if already_open
                                and not seller  # 연결 당시의 로딩 화면을 재사용하지 않는다.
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
                        if can_open_panels:
                            try:
                                await discover_controls(page, key, row)
                            except Exception:
                                row["issues"].append(
                                    {
                                        "code": "CONTROLS_INCOMPLETE",
                                        "count": 1,
                                        "label": "버튼 또는 하단 화면을 확인하지 못했어요.",
                                    }
                                )
                    except asyncio.CancelledError:
                        # 남은 주소는 pending으로 유지하고, 읽은 문서/캡처는 그대로 보존한다.
                        raise
                    except Exception:
                        row.update(state="error", error="페이지 응답 지연 또는 접근 제한")
                    finally:
                        if not asyncio.current_task().cancelling():
                            await publish()

                await publish()
                attempted = sum(
                    p["state"] != "pending" and not p.get("via") for p in pages.values()
                )
                if pages[initial_key]["state"] == "pending" and attempted < page_limit:
                    await capture(initial_page, initial_key, pages[initial_key], True)
                    attempted += 1
                tabs = [initial_page]
                for _ in range(c.SNAPSHOT_CONCURRENCY - 1):
                    tab = await initial_page.context.new_page()
                    tab.on("dialog", lambda dialog: dialog.dismiss())
                    tab.on("popup", lambda popup: popup.close())
                    tabs.append(tab)

                async def collect_addresses():
                    nonlocal attempted, paused
                    while not paused and attempted < page_limit:
                        if should_pause and await should_pause():
                            paused = True
                            break
                        pending = [
                            (key, row) for key, row in pages.items() if row["state"] == "pending"
                        ]
                        if focus:
                            pending.sort(key=lambda item: relevance([item[1]["label"]]))
                        pending = pending[: min(len(tabs), page_limit - attempted)]
                        if not pending:
                            break
                        attempted += len(pending)
                        await asyncio.gather(
                            *(capture(tabs[i], key, row) for i, (key, row) in enumerate(pending))
                        )

                await collect_addresses()
                if can_open_panels:
                    while todo and not paused and state_attempts < c.SNAPSHOT_STATE_LIMIT:
                        capacity = min(
                            c.SNAPSHOT_CONCURRENCY,
                            len(todo),
                            c.SNAPSHOT_STATE_LIMIT - state_attempts,
                            page_limit
                            - sum(
                                p["state"] == "loaded" and p.get("via") != "scroll"
                                for p in pages.values()
                            ),
                            c.EXPLORATION_MAX_DISCOVERED - len(pages),
                        )
                        if focus:
                            capacity = min(capacity, c.FEATURE_RECHECK_ACTIONS - state_attempts)
                        if seller:
                            capacity = min(capacity, c.SELLER_PATH_CONCURRENCY)
                        if capacity <= 0:
                            break
                        if should_pause and await should_pause():
                            paused = True
                            break
                        todo.sort(
                            key=lambda a: (
                                relevance(a["path"]) if focus else False,
                                seller and not marketlog_features.important(a["label"]),
                                seller and a["label"] != "내 정보",
                                a.get("recheck", False),
                                a["priority"],
                                len(a["path"]),
                            )
                        )
                        # 여러 목록을 동시에 다시 열면 로딩 지연이 반복될 수 있다.
                        for index, item in enumerate(todo[:capacity]):
                            if item.get("recheck"):
                                capacity = max(1, index)
                                break
                        async with asyncio.TaskGroup() as batch:
                            for item in todo[:capacity]:
                                batch.create_task(inspect_path(item))
                        del todo[:capacity]
                        await publish()
                        if any(row["state"] == "pending" for row in pages.values()):
                            await collect_addresses()
    except TimeoutError:
        timed_out = True
    except asyncio.CancelledError:
        raise
    except Exception:
        error = "일부 화면을 불러오지 못했어요. 저장된 이미지와 주소를 확인하세요."
    await publish()
    return result()
