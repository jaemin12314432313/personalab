import os
from pathlib import Path
ROOT = Path("C:/personalab-main/personalab-main")
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / ".localtools" / "personalab" / "browsers"))
from playwright.sync_api import sync_playwright

SP = Path(__file__).resolve().parent
OUT = ROOT / "frontend" / "public" / "concepts" / "persona-ppt" / "png" / "01a_nvidia_slide.png"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=2)
    pg.goto((SP / "nvidia_slide.html").as_uri())
    pg.wait_for_timeout(400)
    data = pg.screenshot()
    import time
    for _ in range(8):
        try:
            OUT.write_bytes(data); break
        except OSError:
            time.sleep(1)
    b.close()
print(OUT)
