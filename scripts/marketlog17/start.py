"""Start an isolated Windows team workspace. No AI request on startup."""

import argparse
import asyncio
import getpass
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

from install import MARKET, MPY, NODE, PY, ROOT, RT, WEB, environment
from preset import URL, prepare_workspace, seed

HERE = Path(__file__).resolve().parent
BE = ROOT / "backend"
UI = "http://127.0.0.1:5173"
API = "http://127.0.0.1:8000"
SELLER_PORT = 8117 if "--check" in sys.argv else 8100
WEB_PORT = 3017 if "--check" in sys.argv else 3000
SELLER_API = f"http://127.0.0.1:{SELLER_PORT}"
NODE_EXE = NODE / "node.exe"
PROCESSES = []
sys.path.insert(0, str(BE))


def local_secret(name):
    f = RT / name
    if not f.exists():
        f.write_text(secrets.token_hex(24), encoding="ascii")
    return f.read_text(encoding="ascii").strip()


def start(name, args, cwd, **env):
    with (RT / (name + ".log")).open("wb") as log:
        p = subprocess.Popen(
            args,
            cwd=cwd,
            env=dict(os.environ, **env),
            creationflags=subprocess.CREATE_NO_WINDOW,
            stdin=subprocess.PIPE,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    PROCESSES.append(p)
    return p


def wait(p, name, endpoint):
    for _ in range(300):
        if p.poll() is not None:
            break
        try:
            if endpoint.startswith("http"):
                with urlopen(endpoint, timeout=2) as r:
                    if r.status == 200:
                        return
            elif "READY" in (RT / (name + ".log")).read_text(
                encoding="utf-8", errors="ignore"
            ):
                return
        except OSError:
            pass
        time.sleep(0.3)
    raise SystemExit(f"시작 실패. 로그 확인: {RT / (name + '.log')}")


def vite(name, path, port, **env):
    p = start(
        name,
        [
            NODE_EXE,
            "node_modules/vite/bin/vite.js",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--strictPort",
        ],
        path,
        **env,
    )
    wait(p, name, f"http://127.0.0.1:{port}/")


def seller(password):
    directory = MARKET / "marketlog-backend07.25"
    p = start(
        "market-api",
        [
            MPY,
            "-m",
            "uvicorn",
            "main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(SELLER_PORT),
        ],
        directory,
        MARKETLOG_REHEARSAL="1",
        DATABASE_URL="",
        DB_PATH=str(RT / "seller.db"),
        JWT_SECRET=secrets.token_urlsafe(48),
        OPENAI_API_KEY="",
        GEMINI_API_KEY="",
        KAMIS_CERT_KEY="",
        GCS_BUCKET_NAME="",
    )
    wait(p, "market-api", SELLER_API + "/api/health")
    subprocess.run(
        [
            MPY,
            "-c",
            f"import seed_rehearsal,sys;seed_rehearsal.API_ROOT='{SELLER_API}';seed_rehearsal.main(sys.stdin.read())",
        ],
        cwd=directory,
        input=password,
        text=True,
        check=True,
    )
    vite("market-web", WEB, WEB_PORT, VITE_API_BASE_URL=SELLER_API)


async def open_studio(group, check, password):
    from playwright.async_api import async_playwright
    from app.core.db import engine

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=check, args=["--start-maximized"])
        try:
            page = await browser.new_page(no_viewport=True)
            client = page.request
            headers = {"Origin": UI, "X-Requested-With": "PersonaLab"}

            async def post(path, data):
                return await client.post(API + path, headers=headers, data=data)

            creds = {
                "email": "team@example.com",
                "password": local_secret("studio.password"),
            }
            auth = await post("/auth/login", creds)
            if not auth.ok:
                auth = await post("/auth/register", creds)
            if not auth.ok:
                raise RuntimeError(f"로그인 실패 {auth.status}")
            if group is None:
                caps = await (await client.get(API + "/capabilities")).json()
                assert caps["browser_run_profile"] == "sol-lite1"
                assert caps["browser_run_model"] == "gpt-6.2-sol"
                assert caps["browser_ready"] and (check or caps["llm_ready"])
                if check:
                    from check_web import check_workspace

                    assert (
                        not caps["llm_ready"]
                        and not caps["persona_transmission_allowed"]
                    )
                    await check_workspace(page, UI, API, caps)
                else:
                    await page.goto(UI + "/#workspace")
                    print(
                        "새 앱·웹 → 마켓로그 실험 연결 → 기능 확인 순서로 진행하세요."
                    )
                    print("사용을 마치면 브라우저를 닫으세요.")
                    while browser.is_connected() and not page.is_closed():
                        await asyncio.sleep(0.5)
                return
            created = await post(
                "/studies", {"name": f"마켓로그 · 17개 · 그룹 {group}"}
            )
            if not created.ok:
                raise RuntimeError(f"테스트 준비 실패 {created.status}")
            sid = (await created.json())["id"]
            tags = await seed(sid, group, password, f"http://localhost:{WEB_PORT}")
            caps = await (await client.get(API + "/capabilities")).json()
            report = await (await client.get(f"{API}/studies/{sid}")).json()
            flow = await (await client.get(f"{API}/studies/{sid}/workflow")).json()
            assert (
                caps["browser_run_profile"] == "sol-lite1"
                and caps["browser_run_model"] == "gpt-6.2-sol"
            )
            assert caps["browser_ready"] and (check or caps["llm_ready"])
            assert len(report["personas"]) == 3 and not report["runs"]
            names = flow["source"]["site_map"]["feature_review"]["selected"]
            assert names == flow["scope"]["priorities"] and len(names) == 17
            assert all(name in report["task"]["description"] for name in names)
            assert (
                flow["scope"]["max_turns"] == 80
                and flow["source"]["test_photo"]["size"] == 103264
            )
            print(
                f"준비 완료 #{sid}  {' / '.join(tags)}  17개  {caps['browser_run_model']}",
                flush=True,
            )
            if check:
                page.on("pageerror", lambda e: print("Page error", str(e)[:150]))
                # UI-only preflight. The real backend has no key and rejects transmission.
                assert (
                    not caps["llm_ready"] and not caps["persona_transmission_allowed"]
                )
                await page.route(
                    "**/api/capabilities",
                    lambda route: route.fulfill(
                        json={
                            **caps,
                            "llm_ready": True,
                            "persona_transmission_allowed": True,
                        }
                    ),
                )
                await page.route("**/runs", lambda route: route.abort())
                await page.set_viewport_size({"width": 1480, "height": 940})
            await page.goto(UI + "/#workspace")
            target = page.locator(f'[data-open-server="{sid}"]:visible').first
            try:
                entry = page.locator(
                    f'[data-home-project="server:{sid}"]:visible'
                ).first
                await entry.click(timeout=12000)
                await target.click(timeout=12000)
                await page.wait_for_url("**/#run", timeout=8000)
            except Exception:
                print("워크스페이스에서 방금 만든 마켓로그 테스트를 열어 주세요.")
            if check:
                await page.wait_for_timeout(1100)
                await page.screenshot(path=RT / "check.png")
                assert page.url.endswith("#run")
                async with page.expect_request(
                    f"**/studies/{sid}/runs", timeout=10000
                ) as pending:
                    await page.locator("#startRun").click(timeout=4000)
                assert (await pending.value).post_data_json == {"mode": "act"}
                after = await (await client.get(f"{API}/studies/{sid}")).json()
                saved = await (await client.get(f"{API}/studies/{sid}/workflow")).json()
                assert not after["runs"] and after["product"] is None
                assert after["task"]["description"] == report["task"]["description"]
                assert after["personas"] == report["personas"]
                for k in (
                    "priorities",
                    "max_turns",
                    "test_location",
                    "focus",
                    "exploration",
                    "audience",
                    "verify_after_exit",
                    "mode",
                    "viewport",
                ):
                    assert saved["scope"][k] == flow["scope"][k], k
                print("UI prepare OK. Run intercepted before submission.")
            else:
                print(
                    "시작 버튼을 누르면 유료 실행이 시작됩니다. 사용을 마치면 창을 닫으세요."
                )
                while browser.is_connected() and not page.is_closed():
                    await asyncio.sleep(0.5)
        finally:
            await browser.close()
            await engine.dispose()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--group", type=int, choices=range(1, 6))
    parser.add_argument("--check", action="store_true", help="No key or model calls")
    args = parser.parse_args()
    environment()
    for port in (WEB_PORT, SELLER_PORT, 5173, 8000, 55443):
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                raise SystemExit(
                    f"포트 {port} 사용 중. 기존 서버를 종료하고 다시 시작해 주세요."
                ) from None
    print(
        "마켓로그 · 17개 전체 선택 · 가상 판매자 3명 · GPT-6.2 Sol · 추정 $3에서 추가 호출 중지"
    )
    print(
        "실행 시 가상 프로필·화면·행동을 OpenAI에 전송합니다. 실제 비용은 추정치를 넘을 수 있습니다."
    )
    key = (
        ""
        if args.check
        else getpass.getpass("OpenAI API key (저장하지 않음): ").strip()
    )
    if not args.check and not key:
        raise SystemExit("API 키가 필요합니다.")
    pg = local_secret("pg.password")
    db = start("postgres", [NODE_EXE, HERE / "db.mjs"], RT, PG_DEMO_PASSWORD=pg)
    wait(db, "postgres", "READY")
    password = local_secret("market.password")
    seller(password)
    origin = f"http://localhost:{WEB_PORT}"
    team_url = URL.replace("http://localhost:3000", origin)
    vite(
        "studio-web",
        ROOT / "frontend",
        5173,
        VITE_MARKETLOG17="1",
        VITE_MARKETLOG_URL=team_url,
    )
    os.chdir(BE)
    os.environ.update(
        DATABASE_URL=f"postgresql+asyncpg://personalab:{pg}@127.0.0.1:55443/personalab",
        LOCAL_TOOLS_ENABLED="true",
        LLM_PROVIDER="openai",
        LLM_MODEL="gpt-5.4-mini",
        LLM_API_KEY="",
        ALLOW_PERSONA_TRANSMISSION="false" if args.check else "true",
        AGENT_ENGINE="llm",
        BROWSER_RUN_PROFILE="sol-lite1",
        SOL_LITE_ESTIMATE_STOP_USD="3",
        HEURISTIC_EVAL="true",
        RUN_CONCURRENCY="4",
        SANDBOX_ORIGINS=f"http://localhost:{WEB_PORT},http://127.0.0.1:{WEB_PORT},{SELLER_API}",
        AUTH_COOKIE_SECURE="false",
        AUTH_ALLOWED_ORIGINS='["http://127.0.0.1:5173","http://127.0.0.1:8000"]',
    )
    subprocess.run([PY, "-m", "alembic", "upgrade", "head"], check=True)
    defaults = RT / "workspace.json"
    aliases = asyncio.run(prepare_workspace(origin, defaults))
    api = start(
        "studio-api",
        [PY, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        BE,
        LLM_API_KEY=key,
        MARKETLOG_TEAM_DEFAULTS=str(defaults),
        MARKETLOG_TEAM_ALIASES=aliases,
        MARKETLOG_TEAM_URL=team_url,
        MARKETLOG_TEAM_PASSWORD=password,
    )
    wait(api, "studio-api", API + "/capabilities")
    asyncio.run(open_studio(args.group, args.check, password))


if __name__ == "__main__":
    try:
        main()
    finally:
        for process in reversed(PROCESSES):
            if process.poll() is None:
                if process is PROCESSES[0]:
                    process.stdin.close()
                else:
                    process.terminate()
                try:
                    process.wait(timeout=12)
                except subprocess.TimeoutExpired:
                    process.kill()
