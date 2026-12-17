import os, glob
from pathlib import Path
ROOT = Path("C:/personalab-main/personalab-main")
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / ".localtools" / "personalab" / "browsers"))
from playwright.sync_api import sync_playwright

SP = Path("C:/Users/Gamer/AppData/Local/Temp/claude/23919210cfa8e347/5ca94270-29a1-4287-b323-7057c09cfe94/scratchpad")
files = sorted(glob.glob(str(SP / "agent" / "*.html"))) + [str(p) for p in sorted(SP.glob("*.html")) if p.name[:2] in ("01", "02", "03", "04", "05", "ax") or p.name in ("nvidia_slide.html", "media_slide.html")]

JS = """() => {
  const out = [];
  const body = document.querySelector('.body');
  const b = body ? body.getBoundingClientRect() : null;
  const pg = document.querySelector('.pg');
  const pgTop = pg ? pg.getBoundingClientRect().top : 660;
  const all = body ? [...body.querySelectorAll('*')] : [];
  for (const el of all) {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    const tag = el.tagName.toLowerCase();
    if (tag === 'svg' || el.closest('svg')) continue;
    if (r.right > 1280 - 20) out.push(['오른쪽 이탈', el.className || tag, Math.round(r.right)]);
    if (r.bottom > pgTop - 6 && el.children.length === 0 && (el.textContent || '').trim()) out.push(['쪽수 영역 침범', (el.textContent || '').trim().slice(0, 24), Math.round(r.bottom)]);
    const cs = getComputedStyle(el);
    if ((cs.overflow === 'hidden' || cs.webkitLineClamp !== 'none') && el.scrollHeight > el.clientHeight + 2 && el.children.length === 0)
      out.push(['글자 잘림', (el.textContent || '').trim().slice(0, 30), el.scrollHeight - el.clientHeight]);
    // 자식이 부모 박스를 벗어남
    const p = el.parentElement;
    if (p && p !== body && p.getBoundingClientRect().height > 0) {
      const pr = p.getBoundingClientRect(), ps = getComputedStyle(p);
      if (ps.position !== 'static' || true) {
        if (r.bottom > pr.bottom + 3 && (ps.overflow !== 'visible' || ps.position === 'absolute')) out.push(['부모 밖 아래', (el.textContent || '').trim().slice(0, 24), Math.round(r.bottom - pr.bottom)]);
      }
    }
    // 한 글자만 남은 줄 (짧은 줄바꿈 꼬리)
    if (el.children.length === 0 && el.childNodes.length === 1 && el.childNodes[0].nodeType === 3) {
      const t = el.textContent.trim();
      if (t.length >= 4) {
        const range = document.createRange(); range.selectNodeContents(el);
        const rects = [...range.getClientRects()];
        const lines = new Set(rects.map(x => Math.round(x.top / 4)));
        if (lines.size >= 2) {
          const last = rects.filter(x => Math.round(x.top / 4) === Math.max(...lines)).reduce((s, x) => s + x.width, 0);
          if (last < 22) out.push(['끝줄 한두 글자', t.slice(-8), Math.round(last)]);
        }
      }
    }
  }
  return out;
}"""

bad = 0
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 720})
    for f in files:
        pg.goto(Path(f).as_uri())
        pg.wait_for_timeout(150)
        res = pg.evaluate(JS)
        seen, uniq = set(), []
        for r in res:
            k = (r[0], str(r[1]), str(r[2]))
            if k not in seen:
                seen.add(k); uniq.append(r)
        if uniq:
            bad += 1
            print(Path(f).name)
            for r in uniq[:6]:
                print("   ", r)
    b.close()
print("files", len(files), "flagged", bad)
