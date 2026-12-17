import os, time
from pathlib import Path
ROOT = Path("C:/personalab-main/personalab-main")
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / ".localtools" / "personalab" / "browsers"))
from playwright.sync_api import sync_playwright

OUT = ROOT / "frontend" / "public" / "concepts" / "persona-ppt" / "png" / "04c_card_final_p003.png"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1320, "height": 900}, device_scale_factor=2)
    pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.stamp{display:none!important}';document.head.appendChild(s)})")
    pg.goto("http://127.0.0.1:5173/concepts/persona-ppt/cards.html", wait_until="networkidle")
    pg.wait_for_timeout(800)
    data = pg.query_selector(".card").screenshot()
    for _ in range(8):
        try:
            OUT.write_bytes(data)
            break
        except OSError:
            time.sleep(1)
    b.close()
print(OUT)
