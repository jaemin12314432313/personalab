"""Install only into the team's local checkout. Never request an API key here."""

import hashlib
import os
from pathlib import Path
import subprocess
import shutil
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
RT = ROOT / ".localtools/m17"
REV = "74e163b55bea7874900d73be24a74d3ff399c14b"
MARKET = RT / ("marketlog-" + REV)
NODE = RT / "node-v22.22.0-win-x64"
WEB = MARKET / "마켓로그_2026-08-10"
PY = RT / "studio/Scripts/python.exe"
MPY = RT / "seller/Scripts/python.exe"
BROWSERS = ROOT / ".localtools/personalab/browsers"
UV = RT / "uv.exe"


def run(*args, cwd=ROOT):
    subprocess.run(args, cwd=cwd, check=True)


def extract(name, url, digest, expected):
    path = RT / name
    if not path.exists():
        temp = path.with_suffix(".part")
        run("curl.exe", "-fsSL", "--retry", "3", "-o", temp, url)
        temp.replace(path)
    with path.open("rb") as archive_file:
        actual = hashlib.file_digest(archive_file, "sha256").hexdigest()
    if actual != digest:
        raise SystemExit(f"Checksum mismatch. Check {path} and download again.")
    if not expected.exists():
        with zipfile.ZipFile(path) as archive:
            archive.extractall(RT)


def environment():
    os.environ["PATH"] = str(NODE) + os.pathsep + os.environ["PATH"]
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(BROWSERS)
    for key in ("OPENAI_API_KEY", "LLM_API_KEY", "GEMINI_API_KEY", "DATABASE_URL"):
        os.environ.pop(key, None)


def install():
    environment()
    extract(
        "node.zip",
        "https://nodejs.org/dist/v22.22.0/node-v22.22.0-win-x64.zip",
        "c97fa376d2becdc8863fcd3ca2dd9a83a9f3468ee7ccf7a6d076ec66a645c77a",
        NODE / "node.exe",
    )
    extract(
        "market.zip",
        f"https://codeload.github.com/jaemin12314432313/marketlog/zip/{REV}",
        "a88203ffb94363dd573d68ddaf400826901e10b36abddadc8acf50bc035a7a18",
        MARKET / "rehearsal.py",
    )
    for py, req in [
        (PY, Path(__file__).with_name("studio-requirements.txt")),
        (MPY, Path(__file__).with_name("seller-requirements.txt")),
    ]:
        if not py.exists():
            run(UV, "venv", "--python", sys.executable, py.parents[1])
        run(UV, "pip", "install", "--python", py, "-r", req)
    run(PY, "-m", "playwright", "install", "chromium")
    npm = [
        NODE / "node.exe",
        NODE / "node_modules/npm/bin/npm-cli.js",
        "--no-audit",
        "--no-fund",
    ]
    for folder in [WEB, ROOT / "frontend"]:
        lock = (folder / "package-lock.json").read_bytes()
        stamp = folder / "node_modules/.marketlog17"
        digest = hashlib.sha256(lock).hexdigest()
        if not stamp.exists() or stamp.read_text() != digest:
            run(*npm, "ci", cwd=folder)
            stamp.write_text(digest)
    lock = Path(__file__).with_name("package-lock.json")
    db_stamp = RT / "node_modules/.db-version"
    version = hashlib.sha256(lock.read_bytes()).hexdigest()
    if not db_stamp.exists() or db_stamp.read_text() != version:
        (RT / "package.json").write_text(
            '{"private":true,"dependencies":{"embedded-postgres":"15.19.0-beta.19"}}'
        )
        shutil.copyfile(lock, RT / "package-lock.json")
        run(*npm, "ci", cwd=RT)
        db_stamp.write_text(version)


if __name__ == "__main__":
    install()
