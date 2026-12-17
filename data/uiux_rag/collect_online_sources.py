"""토스 · 라인 · 당근 공개 디자인/UI·UX 가이드라인 전량 수집기.

1. 토스 (Toss):
   - 앱인토스 개발자센터 `llms.txt`에 공개된 디자인·UI/UX·TDS·서비스 오픈 정책·인증·결제 마크다운(.md) 원문 전량 수집
   - Toss Tech 공개 UX 라이팅·디자인 원칙 아티클(sitemap 기반 디자인/UX 관련 글) 본문 수집
2. 당근 (Daangn SEED):
   - `seed-design.io`의 `foundations`, `components`, `patterns`, `docs` 섹션별 `llms.txt`에 등록된 모든 `.txt` 마크다운 가이드 전량 수집
3. 라인 (LINE Design System - LDSM & LDSG):
   - Gatsby 정적 데이터 인덱스(`sq/d/*.json` 및 섹션별 `page-data.json`)에 등록된 모든 디자인 원칙·파운데이션·컴포넌트·UX 가이드 페이지를 한국어(`ko`) 우선, 한국어 미제공 시 영문(`en`) 폴백으로 전량 수집하여 HTML 본문과 Do/Don't 규칙을 마크다운/텍스트로 정제 저장
"""

from __future__ import annotations

from html.parser import HTMLParser
import json
from pathlib import Path
import re
import time
import httpx

OUT_ROOT = Path(__file__).resolve().parent / "raw"


class CleanHTMLToText(HTMLParser):
    """Strapi/HTML 본문에서 제목·표·목록·Do/Don't 구조를 보존하며 텍스트로 변환한다."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in ("script", "style", "svg", "noscript"):
            self._skip += 1
            return
        if self._skip:
            return
        cls = dict(attrs).get("class") or ""
        if "do_dont" in cls or "dodont" in cls:
            self.parts.append("\n[Do / Don't] ")
        elif "dont" in cls.split() or "don-t" in cls:
            self.parts.append("\n[Don't] ")
        elif "do" in cls.split():
            self.parts.append("\n[Do] ")
        if t in ("h1", "h2", "h3", "h4"):
            level = int(t[1])
            self.parts.append("\n\n" + "#" * level + " ")
        elif t in ("p", "div", "section", "article", "tr", "blockquote"):
            self.parts.append("\n")
        elif t == "br":
            self.parts.append("\n")
        elif t == "li":
            self.parts.append("\n- ")
        elif t in ("td", "th"):
            self.parts.append(" | ")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("script", "style", "svg", "noscript") and self._skip > 0:
            self._skip -= 1
            return
        if self._skip:
            return
        if t in ("h1", "h2", "h3", "h4", "p", "table", "ul", "ol"):
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip:
            return
        s = re.sub(r"[ \t]+", " ", data)
        if s.strip():
            self.parts.append(s)

    def get_text(self) -> str:
        raw = "".join(self.parts)
        raw = re.sub(r"\n[ \t]+", "\n", raw)
        raw = re.sub(r"\n{3,}", "\n\n", raw)
        return raw.strip()


def html_to_md(html: str) -> str:
    if not html:
        return ""
    parser = CleanHTMLToText()
    parser.feed(html)
    return parser.get_text()


def collect_daangn(client: httpx.Client) -> list[dict]:
    out_dir = OUT_ROOT / "daangn"
    out_dir.mkdir(parents=True, exist_ok=True)
    sections = ["get-started", "foundations", "components", "patterns", "docs"]
    doc_urls: list[tuple[str, str, str]] = []
    seen: set[str] = set()

    for sec in sections:
        r = client.get(f"https://seed-design.io/{sec}/llms.txt")
        if r.status_code != 200:
            continue
        (out_dir / f"_index_{sec}.txt").write_text(r.text, encoding="utf-8")
        for m in re.finditer(r"-\s*\[([^\]]+)\]\((https://seed-design\.io/llms/[^\)]+\.txt)\)", r.text):
            title, url = m.group(1).strip(), m.group(2).strip()
            if "changelog" in url.lower():
                continue
            if url not in seen:
                seen.add(url)
                doc_urls.append((sec, title, url))

    records: list[dict] = []
    for sec, title, url in doc_urls:
        r = client.get(url)
        if r.status_code != 200 or not r.text.strip():
            continue
        rel = url.replace("https://seed-design.io/llms/", "").replace("/", "__")
        (out_dir / rel).write_text(r.text, encoding="utf-8")
        web_url = url.replace("https://seed-design.io/llms/", "https://seed-design.io/").removesuffix(".txt")
        records.append({
            "source": "daangn_seed",
            "authority": "당근 SEED Design System",
            "section": sec,
            "title": title,
            "url": web_url,
            "raw_url": url,
            "text": r.text.strip(),
        })
    (out_dir / "_collected.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Daangn SEED] 수집 완료: {len(records)}개 문서 ({sum(len(x['text']) for x in records):,}자)")
    return records


def collect_toss(client: httpx.Client) -> list[dict]:
    out_dir = OUT_ROOT / "toss"
    out_dir.mkdir(parents=True, exist_ok=True)
    llms_txt = client.get("https://developers-apps-in-toss.toss.im/llms.txt").text
    (out_dir / "_llms_index.txt").write_text(llms_txt, encoding="utf-8")

    # 디자인 / UI·UX / TDS / 오픈 검수 정책 / 인증·로그인·결제·로딩·내비게이션 등 UX 관련 모든 .md 수집
    # (사실상 Unity 빌드 설정·콘솔 정산 세금계산서 같은 순수 서버/정산 외 디자인·서비스 가이드 전체 포함,
    #  누락 방지를 위해 /design*, 서비스 오픈 정책, TDS/WebView UI 관련 문서를 폭넓게 수집)
    all_md: list[tuple[str, str]] = []
    seen: set[str] = set()
    for m in re.finditer(r"\[([^\]]+)\]\((https://developers-apps-in-toss\.toss\.im/[^\)\s]+\.md)\)", llms_txt):
        title, url = m.group(1).strip(), m.group(2).strip()
        if any(lang in url for lang in ("/en/", "/zh/", "landing-page-en", "landing-page-zh")):
            continue
        if url not in seen:
            seen.add(url)
            all_md.append((title, url))

    # 디자인·UI/UX·TDS·검수·다크패턴·로그인·결제·광고배치·전환지표·로딩 관련 문서 필터 + /design 전체 필수 포함
    keep_kw = re.compile(
        r"(/design|consumer-ux|components|tds|guide/undefined\.md|exposure|function\.md|user-protection|"
        r"in-app-payment|in-app-ad|authentication|intro\.md|loading|navigation|webview|checklist|검수|디자인|라이팅|다크)",
        re.I,
    )
    records: list[dict] = []
    for title, url in all_md:
        if not keep_kw.search(url) and not keep_kw.search(title):
            continue
        r = client.get(url)
        if r.status_code != 200 or not r.text.strip():
            continue
        # Remove GitBook boilerplate banner at top
        cleaned = re.sub(r"^>\s*For the complete documentation index.*?\n\n", "", r.text, flags=re.S).strip()
        fname = url.replace("https://developers-apps-in-toss.toss.im/", "").replace("/", "__")
        (out_dir / fname).write_text(cleaned, encoding="utf-8")
        records.append({
            "source": "toss",
            "authority": "토스 (Apps in Toss UI/UX 가이드 & TDS)",
            "section": "design_ux" if "/design" in url else "service_policy_ux",
            "title": title,
            "url": url.removesuffix(".md"),
            "raw_url": url,
            "text": cleaned,
        })

    # Toss Tech 공개 디자인·UX 라이팅 대표 아티클 추가 수집 (sitemap 확인 포함)
    toss_articles = [
        ("토스의 8가지 라이팅 원칙들", "https://toss.tech/article/8-writing-principles-of-toss"),
    ]
    try:
        sm = client.get("https://toss.tech/sitemap.xml")
        if sm.status_code == 200:
            for loc in re.findall(r"<loc>(https://toss\.tech/article/[^<]+)</loc>", sm.text):
                if re.search(r"(ux|writing|design-system|tds|simplicity|dark-pattern|accessibility|onboarding|funnel)", loc, re.I):
                    if all(loc != u for _, u in toss_articles):
                        toss_articles.append((loc.rsplit("/", 1)[-1], loc))
    except Exception:
        pass

    for title, url in toss_articles[:25]:
        try:
            r = client.get(url)
            if r.status_code != 200:
                continue
            # Extract <article> or main content
            m_title = re.search(r"<title>([^<]+)</title>", r.text)
            real_title = m_title.group(1).replace("| 토스 테크", "").strip() if m_title else title
            m_art = re.search(r"<article[^>]*>(.*?)</article>", r.text, flags=re.S | re.I)
            body_html = m_art.group(1) if m_art else r.text
            text = html_to_md(body_html)
            if len(text) < 300:
                continue
            slug = url.rsplit("/", 1)[-1]
            (out_dir / f"tosstech__{slug}.md").write_text(f"# {real_title}\n\n{text}", encoding="utf-8")
            records.append({
                "source": "toss",
                "authority": "토스 테크 (Toss UX Writing & Design)",
                "section": "toss_tech_ux",
                "title": real_title,
                "url": url,
                "raw_url": url,
                "text": f"# {real_title}\n\n{text}",
            })
        except Exception:
            continue

    (out_dir / "_collected.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Toss] 수집 완료: {len(records)}개 문서 ({sum(len(x['text']) for x in records):,}자)")
    return records


def extract_line_page_text(data: dict) -> str:
    lines: list[str] = []
    title = (data.get("title_text") or "").strip()
    if title:
        lines.append(f"# {title}")
    desc = html_to_md(data.get("description_text") or "")
    if desc:
        lines.append(desc)

    def walk_dynamic(obj) -> None:
        if isinstance(obj, dict):
            # Strapi Do / Don't or content blocks
            for key in ("title", "sub_title", "heading", "label"):
                val = obj.get(key)
                if isinstance(val, str) and val.strip() and len(val.strip()) < 200:
                    lines.append(f"\n### {val.strip()}")
            for key in ("do_text", "do_description", "do"):
                val = obj.get(key)
                if isinstance(val, str) and val.strip():
                    lines.append(f"\n[Do - 권장] {html_to_md(val)}")
            for key in ("dont_text", "dont_description", "dont", "don_t"):
                val = obj.get(key)
                if isinstance(val, str) and val.strip():
                    lines.append(f"\n[Don't - 금지] {html_to_md(val)}")
            for key in ("content", "description", "text", "body", "caption"):
                val = obj.get(key)
                if isinstance(val, str) and val.strip():
                    cleaned = html_to_md(val)
                    if cleaned:
                        lines.append(cleaned)
            for k, v in obj.items():
                if k not in ("title", "sub_title", "heading", "label", "do_text", "do_description", "do",
                             "dont_text", "dont_description", "dont", "don_t", "content", "description",
                             "text", "body", "caption", "localFile", "image", "childImageSharp"):
                    walk_dynamic(v)
        elif isinstance(obj, list):
            for item in obj:
                walk_dynamic(item)

    walk_dynamic(data.get("dynamic") or [])
    full = "\n\n".join(x for x in lines if x.strip())
    full = re.sub(r"\n{3,}", "\n\n", full)
    return full.strip()


def collect_line(client: httpx.Client) -> list[dict]:
    out_dir = OUT_ROOT / "line"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1) 모든 Overview 페이지와 StaticQuery 인덱스에서 전체 슬러그 후보 수집
    candidate_paths: set[str] = set()
    overviews = [
        "index", "LDSM", "LDSG", "LDSM/foundation", "LDSM/components", "LDSM/ux",
        "LDSM/case-studies", "LDSG/foundation", "LDSG/components",
    ]
    for ov in overviews:
        r = client.get(f"https://designsystem.line.me/page-data/{ov}/page-data.json")
        if r.status_code == 200:
            for m in re.findall(r'"(/(?:LDSM|LDSG|about)[^"]*)"', r.text):
                if not m.startswith("/static/"):
                    candidate_paths.add(m.strip("/"))

    hashes = ["1317824943", "246103232", "3548854595", "586743263", "690016394", "1232325070"]
    base_concepts: dict[str, dict[str, list[str]]] = {}
    for h in hashes:
        r = client.get(f"https://designsystem.line.me/page-data/sq/d/{h}.json")
        if r.status_code != 200:
            continue
        edges = r.json().get("data", {}).get("allStrapiPageCategories", {}).get("edges", [])
        for e in edges:
            for p in e["node"].get("pages", []):
                slug = (p.get("slug") or "").strip("/")
                loc = p.get("locale") or "en"
                if not slug:
                    continue
                # Normalize base concept key without -ex or -en/-ko/-ja
                base = re.sub(r"(-ex)?(-(en|ko|ja))?$", "", slug)
                base_concepts.setdefault(base, {}).setdefault(loc, [])
                for variant in (f"{slug}-{loc}", f"{base}-ex-{loc}", f"{base}-{loc}", slug):
                    if variant not in base_concepts[base][loc]:
                        base_concepts[base][loc].append(variant)

    # Also group overview-discovered paths into base_concepts
    for cp in sorted(candidate_paths):
        if any(cp.endswith(x) for x in ("-ja", "-ex-ja")):
            continue
        m_loc = re.search(r"-(ko|en)$", cp)
        loc = m_loc.group(1) if m_loc else "en"
        base = re.sub(r"(-ex)?(-(en|ko|ja))?$", "", cp)
        base_concepts.setdefault(base, {}).setdefault(loc, [])
        if cp not in base_concepts[base][loc]:
            base_concepts[base][loc].insert(0, cp)

    records: list[dict] = []
    fetched_slugs: set[str] = set()

    for base in sorted(base_concepts.keys()):
        if any(skip in base for skip in ("faq", "terms", "contact", "resources", "icon-contribution", "services")):
            continue
        locs = base_concepts[base]
        chosen_data = None
        chosen_path = None
        chosen_loc = None

        # 한국어(ko) 우선 시도 -> 없으면 영문(en) 폴백 (단 한 개의 규칙도 누락되지 않게!)
        for loc in ("ko", "en"):
            for cand in locs.get(loc, []) + [f"{base}-ex-{loc}", f"{base}-{loc}"]:
                cand = cand.strip("/")
                if cand in fetched_slugs:
                    continue
                r = client.get(f"https://designsystem.line.me/page-data/{cand}/page-data.json")
                if r.status_code == 200:
                    try:
                        payload = r.json()
                    except Exception:
                        continue
                    pdata = payload.get("result", {}).get("pageContext", {}).get("data")
                    if pdata and (pdata.get("dynamic") or pdata.get("description_text")):
                        chosen_data = pdata
                        chosen_path = cand
                        chosen_loc = loc
                        break
            if chosen_data is not None:
                break

        if chosen_data is None or chosen_path is None:
            continue
        fetched_slugs.add(chosen_path)
        text = extract_line_page_text(chosen_data)
        if len(text) < 80:
            continue
        fname = chosen_path.replace("/", "__") + ".md"
        (out_dir / fname).write_text(text, encoding="utf-8")
        records.append({
            "source": "line_lds",
            "authority": "라인 디자인 시스템 (LINE Design System)",
            "section": chosen_path.split("/")[0] + "/" + (chosen_path.split("/")[1] if "/" in chosen_path else ""),
            "title": chosen_data.get("title_text") or base.rsplit("/", 1)[-1],
            "locale": chosen_loc,
            "url": f"https://designsystem.line.me/{chosen_path}",
            "raw_url": f"https://designsystem.line.me/page-data/{chosen_path}/page-data.json",
            "text": text,
        })
        time.sleep(0.03)

    (out_dir / "_collected.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    ko_cnt = sum(1 for x in records if x["locale"] == "ko")
    en_cnt = sum(1 for x in records if x["locale"] == "en")
    print(f"[LINE LDS] 수집 완료: {len(records)}개 문서 (한국어 {ko_cnt}개 + 영문전용 {en_cnt}개, 총 {sum(len(x['text']) for x in records):,}자)")
    return records


def main() -> None:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    headers = {"User-Agent": "Mozilla/5.0 (compatible; PersonaLab-UX-Research/1.0)"}
    with httpx.Client(timeout=25, follow_redirects=True, headers=headers) as client:
        daangn = collect_daangn(client)
        toss = collect_toss(client)
        line = collect_line(client)
    summary = {
        "daangn_docs": len(daangn),
        "toss_docs": len(toss),
        "line_docs": len(line),
        "total_online_docs": len(daangn) + len(toss) + len(line),
        "total_chars": sum(len(x["text"]) for x in daangn + toss + line),
    }
    (OUT_ROOT / "_online_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("=== 온라인 3사 전량 수집 요약 ===", json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
