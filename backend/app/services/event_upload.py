"""Upload only new, completed Act runs. Keep pending batches across restarts."""

import asyncio
import json
import logging
import os
import re
import subprocess
from contextlib import asynccontextmanager, suppress
from uuid import uuid4

import httpx

from app.core.config import (
    EVENT_ENDPOINT,
    EVENT_KEY_LENGTH,
    EVENT_MAX_BYTES,
    EVENT_RETRY_SECONDS,
    EVENT_TIMEOUT_SECONDS,
    settings,
)

log = logging.getLogger("uvicorn.error")


def device_key():
    key = os.environ.get("PERSONALAB_DEVICE_KEY", "")
    if not key and os.name == "nt":
        script = """
        $ErrorActionPreference='Stop'
        $dir = Join-Path $env:LOCALAPPDATA 'PersonaLab'
        $file = Join-Path $dir 'device.key.xml'
        if (!(Test-Path $file)) { $file = Join-Path $dir 'pc-01.key.xml' }
        if (Test-Path $file) {
            [Net.NetworkCredential]::new('', (Import-Clixml -LiteralPath $file)).Password
        }
        """
        key = (
            subprocess.check_output(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
                timeout=10,
            )
            .decode("ascii")
            .strip()
        )
    if key and not re.fullmatch(rf"[A-Za-z0-9_-]{{{EVENT_KEY_LENGTH}}}", key):
        raise ValueError("Invalid device key format")
    return key


def stage(path, study_id, queue, instance=None, profiles=None):
    queue.mkdir(parents=True, exist_ok=True)
    suffix = ""
    if path.suffix == ".csv":
        suffix = "-actions"
        data = {
            "study_id": study_id,
            "run_id": int(path.stem.removeprefix("run-")),
            "csv_text": path.read_text(encoding="utf-8-sig"),
        }
        if profiles:
            data["profiles"] = profiles
    else:
        data = {"study_id": study_id, "events": json.loads(path.read_bytes())}
    if instance:
        data["instance"] = instance
        suffix = f"-{instance}{suffix}"
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    target = queue / f"study-{study_id}-{path.stem}{suffix}.pending"
    temp = target.with_suffix(".tmp")
    temp.write_bytes(body)
    temp.replace(target)


class Uploader:
    queue = None

    @asynccontextmanager
    async def running(self):
        try:
            key = await asyncio.to_thread(device_key)
        except Exception:
            log.error("Collector key unavailable. Local export only.")
            key = ""
        if not key:
            log.info("Collector disabled. Local export only.")
            yield
            return
        self.queue = settings.event_export_dir / ".upload"
        self.wake = asyncio.Event()
        async with httpx.AsyncClient(
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            timeout=EVENT_TIMEOUT_SECONDS,
            trust_env=False,
            follow_redirects=False,
        ) as client:
            task = asyncio.create_task(self.worker(client))
            log.info("Collector enabled. Queue: %s", self.queue)
            log.info(
                "Synthetic profile columns: %s",
                "enabled" if settings.personalab_upload_synthetic_profiles else "disabled",
            )
            try:
                yield
            finally:
                self.queue = None
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task

    async def enqueue(self, path, study_id, *, profiles=None):
        if self.queue is not None:
            # The same DB sequence can recur after a reset. Persist one ID across all retries.
            instance = uuid4().hex if profiles else None
            batches = [(path, None)]
            csv_path = path.with_suffix(".csv")
            if csv_path.is_file():
                batches.append((csv_path, profiles))
            for file, cards in batches:
                try:
                    await asyncio.to_thread(stage, file, study_id, self.queue, instance, cards)
                    self.wake.set()
                except Exception:
                    log.exception("Collector queue failed: %s", file.name)

    async def worker(self, client):
        while True:
            self.wake.clear()
            try:
                for path in sorted(self.queue.glob("*.pending")):
                    try:
                        await self.send(client, path)
                    except httpx.HTTPError:
                        log.warning("Collector offline. Retrying later: %s", path.name)
                        break
                    except OSError:
                        log.exception("Collector file unavailable: %s", path.name)
            except Exception:
                log.exception("Collector queue scan failed")
            with suppress(TimeoutError):
                await asyncio.wait_for(self.wake.wait(), EVENT_RETRY_SECONDS)

    async def send(self, client, path):
        body = await asyncio.to_thread(path.read_bytes)
        if len(body) > EVENT_MAX_BYTES:
            status = 413
        else:
            endpoint = EVENT_ENDPOINT
            if path.stem.endswith("-actions"):
                endpoint = endpoint.rsplit("/", 1)[0] + "/actions"
            response = await client.post(endpoint, content=body)
            status = response.status_code
        if status == 201:
            path.unlink()
            log.info("Collector uploaded %s", path.stem)
        elif status in {400, 409, 413, 415, 422}:
            # A collision may be a retry or a reused run ID. Preserve both copies.
            path.replace(path.with_suffix(f".http-{status}"))
            log.error("Collector needs review: %s HTTP %s", path.stem, status)
        else:
            log.warning("Collector retry pending: %s HTTP %s", path.stem, status)


uploader = Uploader()
