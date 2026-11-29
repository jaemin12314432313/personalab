"""쉬운 리포트 예시 HTML (이탈 현황 / 발견한 문제 / 사람별 보기). 인원이 많고 사용자 그룹·화면이 여러 개인 테스트를 전제로 한다.

  backend/.venv/Scripts/python.exe data/ux_eval/scripts/make_report_html.py <explore 폴더> <eval 폴더> <샘플 html 폴더> <출력.html>

숫자와 문장은 모두 기록에서 가져온다. 지어낸 값은 없다. AI 페르소나 응답이며 실제 사용자 결과가 아니다.
그룹은 패널(대학생 · 30대 사무직 · 40대 · 60세 이상)이다. 길어질 수 있는 곳은 접어 둔다.
"""
import base64
import html
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"))
from src import config as C  # noqa: E402

e = html.escape
GROUP_KO = {"univ": "대학생", "30s_office": "30대 사무직", "40s_all": "40대", "60plus": "60세 이상"}
DIM_TO_CRITERION = {"이해": "익숙한 표현 사용", "길찾기": "자유로운 되돌리기", "피드백": "현재 상태 안내",
                    "시각": "일관성과 표준 준수", "입력": "간결한 화면 구성", "인상": "간결한 화면 구성"}
NAMES = ["현재 상태 안내", "익숙한 표현 사용", "자유로운 되돌리기", "일관성과 표준 준수",
         "오류 예방과 복구 지원", "기억보다 인식", "빠른 경로와 도움말 제공", "간결한 화면 구성"]
EVAL_KEYS = list(C.CRITERIA_NN)
SEV_RANK = {"blocking": 3, "moderate": 2, "minor": 1, None: 0}
SEV_KO = {"blocking": "크게 불편", "moderate": "꽤 불편", "minor": "조금 불편"}
LABEL_CLASS = {"좋음": "good", "보통": "mid", "나쁨": "bad", "판단불가": "na"}
CODE_KO = C.DROP_REASON_KO
OUT_META = [("도달", "끝까지 도착", "o-ok"), ("그만둠", "스스로 그만둠", "o-drop"), ("횟수", "횟수 제한", "o-sys"), ("오류", "중간에 오류", "o-err")]
BADGE = {"도달": "b-ok", "그만둠": "b-drop", "횟수": "b-sys", "오류": "b-err"}
VERB = {"click": "클릭", "fill": "입력", "scroll": "스크롤", "abandon": "그만둠", "stop": "횟수 제한으로 끝남", "complete": "목표 도달"}


def short(text: str, n: int = 140) -> str:
    text = " ".join(text.split())
    if len(text) <= n:
        return text
    cut = text[:n]
    for sep in (". ", ", ", " "):
        i = cut.rfind(sep)
        if i > n * 0.6:
            return cut[:i].rstrip(",. ") + "…"
    return cut + "…"


def gname(p) -> str:
    return GROUP_KO.get(p["persona"]["panel"], p["persona"]["panel"])


def pid(p) -> str:
    return f"{p['persona']['panel']}-{p['persona']['persona_id']}"


def who(p) -> str:
    q = p["persona"]
    return f"{q['age']}세 {q['sex']} · {q['job_group']}"


def outcome(p) -> str:
    if p["status"] != "ok":
        return "오류"
    last = next((s["row"] for s in reversed(p["steps"]) if s.get("row")), None) or {}
    return {"complete": "도달", "abandon": "그만둠"}.get(last.get("action"), "횟수")


def eun(word: str) -> str:
    code = ord(word.strip()[-1])
    return "은" if 0xAC00 <= code <= 0xD7A3 and (code - 0xAC00) % 28 else "는"


def pct(a: int, b: int) -> str:
    return f"{round(a / b * 100)}%" if b else "-"


def shoot_samples(folder: Path) -> dict:
    from playwright.sync_api import sync_playwright
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        pg = b.new_page(viewport={"width": 460, "height": 520})
        for f in sorted(folder.glob("*.html")):
            m = re.search(r"<title>(.*?)</title>", f.read_text(encoding="utf-8"), re.S)
            pg.goto(f.resolve().as_uri())
            pg.wait_for_timeout(150)
            data = pg.screenshot(full_page=True, type="jpeg", quality=72)
            out[(m.group(1).strip() if m else f.stem)] = "data:image/jpeg;base64," + base64.b64encode(data).decode()
        b.close()
    return out


def facts_of(elements: list) -> str:
    inp = sum(el["kind"] in ("input", "select", "textarea") and el.get("type") != "checkbox" for el in elements)
    cb = sum(el.get("type") == "checkbox" for el in elements)
    btn = sum(el["kind"] in ("a", "button") for el in elements)
    star = sum("*" in el["text"] for el in elements)
    req = sum("(필수)" in el["text"] for el in elements)
    parts = []
    if inp:
        parts.append(f"입력칸 {inp}개")
    if cb:
        parts.append(f"체크박스 {cb}개")
    if btn:
        parts.append(f"버튼·링크 {btn}개")
    if star:
        parts.append(f"* 표시 {star}개")
    if req:
        parts.append(f"(필수) 표시 {req}개")
    return " · ".join(parts)


def pick_spread(items: list, k: int) -> list:
    items = sorted(items, key=lambda x: x["age"])
    if len(items) <= k:
        return items
    idx = sorted({0, len(items) - 1, len(items) // 2})[:k]
    return [items[i] for i in idx]


def heat_class(k: int, m: int) -> str:
    if m == 0:
        return "h-none"
    r = k / m
    return "h0" if r == 0 else "h1" if r < 0.5 else "h2" if r < 1 else "h3"


def timeline(p) -> str:
    """한 사람의 지나간 길. 같은 화면에서 같은 행동이 이어지면 하나로 묶는다."""
    items = []
    for s in p["steps"]:
        row = s.get("row") or {}
        a = row.get("action")
        if not a:
            continue
        key = (s["screen_label"], a)
        if items and items[-1]["key"] == key and a in ("fill", "click", "scroll"):
            items[-1]["targets"].append(row.get("target") or "")
            items[-1]["n"] += 1
        else:
            items.append({"key": key, "screen": s["screen_label"], "a": a, "targets": [row.get("target") or ""], "n": 1,
                          "reason": row.get("reason") or "", "drop": row.get("drop_reason")})
    out = ""
    for it in items:
        tg = [t for t in it["targets"] if t]
        tshow = ", ".join(f"‘{e(t)}’" for t in tg[:3]) + (f" 외 {len(tg) - 3}개" if len(tg) > 3 else "")
        head = f"<b>{e(it['screen'])}</b> · {VERB.get(it['a'], it['a'])}" + (f" {tshow}" if tshow else "") + (f" <em>{it['n']}번</em>" if it["n"] > 1 else "")
        if it["a"] == "abandon":
            reason = f"{CODE_KO.get(it['drop'], '')}. " + it["reason"]
        elif it["a"] == "stop":
            reason = ""
        else:
            reason = it["reason"]
        out += f'<li><div class="tl-h">{head}</div>' + (f'<div class="tl-r">“{e(short(reason, 120))}”</div>' if reason else "") + "</li>"
    if p["status"] != "ok":
        out += '<li class="tl-err"><div class="tl-h">이후 요소를 조작하지 못해 멈췄어요</div></li>'
    return out


def build(people, run, evals, shots) -> str:
    n = len(people)
    groups = []
    for p in people:
        if gname(p) not in groups:
            groups.append(gname(p))
    gsize = Counter(gname(p) for p in people)
    out = Counter(outcome(p) for p in people)

    order, arrive, stopat = [], Counter(), defaultdict(Counter)
    for p in people:
        seen = []
        for s in p["steps"]:
            if s["screen_label"] not in seen:
                seen.append(s["screen_label"])
            if s["screen_label"] not in order:
                order.append(s["screen_label"])
        for lab in seen:
            arrive[lab] += 1
        last = next((s for s in reversed(p["steps"]) if s.get("row")), p["steps"][-1])
        stopat[last["screen_label"]][outcome(p)] += 1

    obs = defaultdict(lambda: defaultdict(list))
    elements_of = {}
    issue_people = defaultdict(lambda: defaultdict(set))
    for p in people:
        key = pid(p)
        for s in p["steps"]:
            elements_of.setdefault(s["screen_label"], s["elements"])
            for o in (s["action"].get("observations") or []):
                obs[s["screen_label"]][key].append({**o, "age": p["persona"]["age"], "job": p["persona"]["job_group"], "pid": key})
                if o["polarity"] == "issue":
                    issue_people[s["screen_label"]][gname(p)].add(key)

    # ---- 한 줄 결론
    top_screen, top_n = max(((lab, sum(v.values())) for lab, v in stopat.items()), key=lambda kv: kv[1])
    concl = (f"AI {n}명 {'모두' if top_n == n else '중 ' + str(top_n) + '명'}이 ‘{e(top_screen)}’ 화면에서 멈췄어요. "
             f"가입 완료까지 간 사람은 {out['도달']}명이에요.")
    best = None
    for lab in order:
        rates = [(len(issue_people[lab][g]) / gsize[g], gsize[g], g) for g in groups]
        hi = max(rates, key=lambda r: (r[0], r[1]))
        lo = min(rates, key=lambda r: (r[0], -r[1]))
        if hi[0] - lo[0] >= 0.5 and (best is None or hi[0] - lo[0] > best[0]):
            best = (hi[0] - lo[0], lab, hi, lo)
    diff_concl = ""
    if best:
        _, lab, hi, lo = best
        diff_concl = (f"<div class='concl2'>‘{e(lab)}’ 화면은 <b>{e(hi[2])}</b> {hi[1]}명 중 {round(hi[0] * hi[1])}명이 불편을 적었고, "
                      f"<b>{e(lo[2])}</b>{eun(lo[2])} {lo[1]}명 중 {round(lo[0] * lo[1])}명이었어요.</div>")

    # ---- 이탈 현황 1: 이탈률
    segs = "".join(f'<span class="os {c}" style="flex:{out[k]}">{out[k]}명</span>' for k, _, c in OUT_META if out[k])
    legend = "".join(f'<span class="lg"><i class="sw {c}"></i>{t} <b>{out[k]}명</b> ({pct(out[k], n)})</span>' for k, t, c in OUT_META)
    ended = out["도달"] + out["그만둠"]
    drops = [next(s["row"] for s in reversed(p["steps"]) if s.get("row")) for p in people if outcome(p) == "그만둠"]
    reason_txt = ""
    if drops:
        cnt = Counter(d["drop_reason"] for d in drops)
        reason_txt = " · 그만둔 이유: " + ", ".join(f"{e(CODE_KO[c])} {k}명" for c, k in cnt.most_common())
    rates_html = (f"<div class='rates'><div><b>완주율</b><span>{out['도달']}명 / {n}명</span></div>"
                  f"<div><b>이탈률</b><span>{out['그만둠']}명 / {ended}명</span><em>끝까지 간 사람 + 그만둔 사람 중{reason_txt}</em></div></div>"
                  "<p class='tiny'>횟수 제한과 오류는 이탈로 세지 않아요. 사람 수가 적을 땐 비율보다 사람 수를 먼저 보세요.</p>")

    # ---- 이탈 현황 2: 이탈 화면 (왼쪽) / 그룹별 이탈률 (오른쪽)
    stops = sorted(((lab, sum(v.values())) for lab, v in stopat.items() if sum(v.values())), key=lambda kv: -kv[1])

    def stop_row(lab, k):
        return (f'<div class="brow"><div class="bn">{e(lab)}</div><div class="bbar"><span style="width:{k / n * 100:.0f}%"></span></div>'
                f'<div class="bv"><b>{k}명</b> {pct(k, n)}</div></div>')
    stop_rows = "".join(stop_row(lab, k) for lab, k in stops[:3])
    if len(stops) > 3:
        stop_rows += f'<details class="rest"><summary>나머지 {len(stops) - 3}개 화면</summary>{"".join(stop_row(lab, k) for lab, k in stops[3:])}</details>'
    quiet = [lab for lab in order if lab not in {s for s, _ in stops}]
    if quiet:
        stop_rows += f"<p class='tiny'>멈춘 사람이 없는 화면 {len(quiet)}개</p>"
    grows = ""
    for g in groups:
        c = Counter(outcome(p) for p in people if gname(p) == g)
        sg = "".join(f'<span class="os {cl}" style="flex:{c[k]}">{c[k]}</span>' for k, _, cl in OUT_META if c[k])
        grows += f'<div class="grow"><div class="gn"><b>{e(g)}</b><small>{gsize[g]}명</small></div><div class="gbar">{sg}</div></div>'
    glegend = "".join(f'<span class="lg"><i class="sw {c}"></i>{t}</span>' for _, t, c in OUT_META)

    # ---- 이탈 현황 3: 주요 경로 (+ 확인한 화면)
    sig = Counter()
    for p in people:
        path = []
        for s in p["steps"]:
            if not path or path[-1] != s["screen_label"]:
                path.append(s["screen_label"])
        sig[tuple(path)] += 1

    def route_chips(path):
        shown = list(path) if len(path) <= 5 else list(path[:2]) + ["…"] + list(path[-2:])
        chips_ = "<span class=ra>→</span>".join(f"<span class=rc>{e(x)}</span>" for x in shown)
        return chips_ + (f'<span class="rlen">{len(path)}개 화면</span>' if len(path) > 5 else "")

    def route_row(path, k):
        return f'<div class="route"><div class="rchips">{route_chips(path)}</div><div class="rn"><b>{k}명</b> {pct(k, n)}</div></div>'
    common = sig.most_common(5)
    routes = "".join(route_row(pa, k) for pa, k in common[:2])
    if len(common) > 2:
        routes += f'<details class="rest"><summary>다른 경로 {len(common) - 2}개</summary>{"".join(route_row(pa, k) for pa, k in common[2:])}</details>'
    all_titles = list(shots.keys())
    unseen = [t for t in all_titles if t not in order]
    cover = f"확인한 화면 {len(order)} / {max(len(all_titles), len(order))}개"
    routes += ("<details class='rest'><summary>못 본 화면 " + str(len(unseen)) + "개 · 안내</summary><div class='rchips' style='margin:8px 0'>"
               + "".join(f"<span class='rc off'>{e(t)}</span>" for t in unseen)
               + "</div><p class='tiny'>화면 이름은 페이지 제목이라, 제목이 같은 서로 다른 페이지는 하나로 합쳐질 수 있어요.</p></details>"
               if unseen else "<p class='tiny'>화면 이름은 페이지 제목이라, 제목이 같은 서로 다른 페이지는 하나로 합쳐질 수 있어요.</p>")

    # ---- 발견한 문제 1: 그룹별 차이 (차이 큰 화면 4개 + 접기)
    head = "".join(f'<th>{e(g)}<small>{gsize[g]}명</small></th>' for g in groups)

    def gap(lab):
        r = [len(issue_people[lab][g]) / gsize[g] for g in groups]
        return max(r) - min(r)

    def heat_table(labs):
        body = ""
        for lab in labs:
            cells = "".join(f'<td><span class="hc {heat_class(len(issue_people[lab][g]), gsize[g])}">{len(issue_people[lab][g])} / {gsize[g]}</span></td>' for g in groups)
            body += f'<tr><th class="rn2">{e(lab)}</th>{cells}</tr>'
        return f'<table class="gh"><thead><tr><th></th>{head}</tr></thead><tbody>{body}</tbody></table>'
    by_gap = sorted(order, key=lambda lab: (-gap(lab), -sum(len(v) for v in issue_people[lab].values())))
    gheat = heat_table(by_gap[:4])
    if len(by_gap) > 4:
        gheat += f'<details class="rest"><summary>나머지 {len(by_gap) - 4}개 화면</summary>{heat_table(by_gap[4:])}</details>'

    # ---- 발견한 문제 2: 카드 (인용은 1개씩만 보이고 나머지는 접음)
    cards = []
    for lab in order:
        per = obs[lab]
        issues, goods = [], []
        for key, items in per.items():
            iss = [o for o in items if o["polarity"] == "issue"]
            gd = [o for o in items if o["polarity"] == "good"]
            if iss:
                bo = max(iss, key=lambda o: SEV_RANK[o.get("severity")])
                issues.append({"age": bo["age"], "job": bo["job"], "note": bo["note"], "pid": bo["pid"]})
            if gd:
                goods.append({"age": gd[0]["age"], "job": gd[0]["job"], "note": gd[0]["note"], "pid": gd[0]["pid"]})
        crit = Counter(DIM_TO_CRITERION.get(o["dimension"], "기타") for items in per.values() for o in items if o["polarity"] == "issue")
        sev = max((o.get("severity") for items in per.values() for o in items if o["polarity"] == "issue"), key=lambda s: SEV_RANK[s], default=None)
        cards.append({"label": lab, "issues": issues, "goods": goods, "crit": [c for c, _ in crit.most_common(2)], "sev": sev})
    cards.sort(key=lambda c: (-len(c["issues"]), -SEV_RANK[c["sev"]]))

    def quote(item, kind):
        return (f'<li class="q {kind}"><a class="who" href="#p-{item["pid"]}" onclick="openPerson(\'{item["pid"]}\');return false">'
                f'{e(str(item["age"]))}세 · {e(item["job"])}</a><span class="txt">“{e(short(item["note"]))}”</span></li>')

    cards_html = ""
    for c in cards[:3]:
        lab = c["label"]
        img = shots.get(lab, "")
        spread = pick_spread(c["issues"], 4)
        first, others = spread[:1], spread[1:]
        issue_ages = {i["age"] for i in c["issues"]}
        good_only = [g for g in c["goods"] if g["age"] not in issue_ages]
        gd = pick_spread(good_only or c["goods"], 1)
        gsplit = " ".join(f'<span class="gchip {heat_class(len(issue_people[lab][g]), gsize[g])}">{e(g)} {len(issue_people[lab][g])}/{gsize[g]}</span>' for g in groups)
        chips = "".join(f'<span class="crit">{e(x)}</span>' for x in c["crit"] if x != "기타")
        more = (f'<details class="rest"><summary>다른 사람들이 한 말 {len(others)}개</summary><ul class="quotes">{"".join(quote(i, "iss") for i in others)}</ul></details>'
                if others else "")
        cards_html += f"""
    <details class="fold card cardwrap"><summary><span class="ft">{e(lab)}</span><span class="sev sev-{c['sev'] or 'minor'}">{SEV_KO.get(c['sev'], '조금 불편')}</span><span class="fs">{len(c['issues'])}명 / {n}명이 불편</span></summary>
    <article class="pcard">
      <div class="shot">{f'<img src="{img}" alt="{e(lab)} 화면">' if img else ''}<div class="shot-cap">AI가 본 ‘{e(lab)}’ 화면</div></div>
      <div class="pbody">
        <div class="phead"><h3>{e(lab)}</h3><span class="sev sev-{c['sev'] or 'minor'}">{SEV_KO.get(c['sev'], '조금 불편')}</span><span class="pstat"><b>{len(c['issues'])}명</b> / {n}명 불편</span></div>
        <div class="gsplit">{gsplit}</div>
        <div class="fact">화면 사실 · {e(facts_of(elements_of[lab]))}</div>
        <ul class="quotes">{"".join(quote(i, "iss") for i in first)}{"".join(quote(g, "gd") for g in gd)}</ul>
        {more}
        {f'<div class="tags">관련 기준 {chips}</div>' if chips else ''}
      </div>
    </article></details>"""
    rest_cards = [c for c in cards[3:] if c["issues"]]
    if rest_cards:
        lines = "".join(f'<li><b>{e(c["label"])}</b><span>{len(c["issues"])}명 / {n}명이 불편 · {SEV_KO.get(c["sev"], "조금 불편")}</span></li>' for c in rest_cards)
        cards_html += (f'<details class="rest card"><summary>불편을 적은 다른 화면 {len(rest_cards)}개</summary><ul class="restlist">{lines}</ul></details>')

    # ---- 접힌 줄에 보일 한 줄 요약 (열지 않아도 핵심을 알 수 있게)
    import re as _re
    s_stop = (f"{e(stops[0][0])} {stops[0][1]}명 ({pct(stops[0][1], n)})" + (f" 외 {len(stops) - 1}개 화면" if len(stops) > 1 else "")) if stops else "멈춘 사람이 없어요"
    g_rate = [(out_g["도달"] / gsize[g], g, out_g["도달"]) for g in groups for out_g in [Counter(outcome(p) for p in people if gname(p) == g)]]
    top_g = max(g_rate)
    s_group = (f"끝까지 간 비율이 가장 높은 그룹: {e(top_g[1])} {top_g[2]}/{gsize[top_g[1]]}명" if top_g[0] > 0 else "모든 그룹에서 끝까지 간 사람이 없어요")
    s_route = f"가장 많이 간 길 {common[0][1]}명 · {cover}"
    s_heat = _re.sub(r"<[^>]+>", "", diff_concl) if diff_concl else "그룹 사이에 큰 차이가 없어요"
    s_person = f"{n}명 · 누르면 그 사람의 기록이 열려요"

    # ---- 수정 제안 / 기준별 판정
    sugg = [{"age": p["persona"]["age"], "job": p["persona"]["job_group"], "txt": p["eval"]["opinions"]["suggestion"]} for p in evals]
    same = [s for s in sugg if "먼저" in s["txt"] and "나중" in s["txt"]]
    fix_html = ""
    if same:
        picks = pick_spread(same, 2)
        fix_html = (f'<div class="fix"><div class="fix-t">이렇게 고쳐 보세요 <span class="tag-ai">AI 제안</span></div>'
                    f'<div class="fix-m"><b>꼭 필요한 정보만 먼저 받고, 나머지는 나중에 받기</b></div>'
                    f'<div class="fix-s">평가한 {len(sugg)}명 중 {len(same)}명이 비슷하게 제안했어요</div>'
                    + "".join(f'<div class="fix-q"><span class="who">{s["age"]}세 · {e(s["job"])}</span>“{e(short(s["txt"], 90))}”</div>' for s in picks) + "</div>")
    strip = ""
    for i, key in enumerate(EVAL_KEYS):
        cnt = Counter(p["eval"]["criteria"][key]["label"] for p in evals)
        sg = "".join(f'<span class="ls lab-{LABEL_CLASS[l]}" style="flex:{cnt[l]}" title="{l} {cnt[l]}명">{l} {cnt[l]}</span>' for l in ("좋음", "보통", "나쁨", "판단불가") if cnt[l])
        strip += f'<div class="srow"><div class="sname">{e(NAMES[i])}</div><div class="sbar">{sg}</div></div>'

    # ---- 사람별 보기 (필터 + 스크롤 상자 + 펼치면 상세)
    fg = '<button class="fchip on" data-k="g" data-v="all">전체</button>' + "".join(
        f'<button class="fchip" data-k="g" data-v="{e(g)}">{e(g)} {gsize[g]}</button>' for g in groups)
    fo = '<button class="fchip on" data-k="o" data-v="all">전체</button>' + "".join(
        f'<button class="fchip" data-k="o" data-v="{k}">{t} {out[k]}</button>' for k, t, _ in OUT_META if out[k])
    prow = ""
    for p in people:
        o = outcome(p)
        last = next((s for s in reversed(p["steps"]) if s.get("row")), p["steps"][-1])
        seen_issue = {(ob["dimension"], s["screen_label"]): ob for s in p["steps"] for ob in (s["action"].get("observations") or []) if ob["polarity"] == "issue"}
        top_issues = sorted(seen_issue.items(), key=lambda kv: -SEV_RANK[kv[1].get("severity")])[:3]
        iss_html = "".join(f'<li><b>{e(scr)}</b> · {SEV_KO.get(ob.get("severity"), "조금 불편")} <span>“{e(short(ob["note"], 110))}”</span></li>' for (_, scr), ob in top_issues)
        label = {"도달": "끝까지 도착", "그만둠": "그만둠", "횟수": "횟수 제한", "오류": "중간에 오류"}[o]
        prow += (f'<details class="person" id="p-{pid(p)}" data-group="{e(gname(p))}" data-out="{o}">'
                 f'<summary><span class="pn">{e(who(p))}</span><span class="pg">{e(gname(p))}</span><span class="pe">{e(last["screen_label"])}에서</span>'
                 f'<span class="badge {BADGE[o]}">{label}</span><span class="pc">불편 {len(seen_issue)}개</span></summary>'
                 f'<div class="pdetail"><div class="ph">지나간 길</div><ol class="tl">{timeline(p)}</ol>'
                 + (f'<div class="ph">불편했던 것</div><ul class="pis">{iss_html}</ul>' if iss_html else "")
                 + '<div class="pask">서비스에서는 여기서 이 사람의 기록으로 인터뷰를 이어갈 수 있어요.</div></div></details>')

    more_codes = "".join(f'<li><code>{k}</code> {e(v)}</li>' for k, v in CODE_KO.items())
    more_crit = "".join(f'<li><b>{e(NAMES[i])}</b> {e(C.CRITERIA_NN[k][1].split(" 확인할 것")[0])}</li>' for i, k in enumerate(EVAL_KEYS))
    gtxt = " · ".join(f"{g} {gsize[g]}명" for g in groups)

    rep = {"@@CONCL@@": concl, "@@DIFF@@": diff_concl, "@@N@@": str(n), "@@MODEL@@": e(run["model"]), "@@GROUPS@@": e(gtxt),
           "@@BAR@@": f'<div class="obar">{segs}</div><div class="legend">{legend}</div>{rates_html}',
           "@@STOPS@@": stop_rows, "@@GOUT@@": grows, "@@GLEG@@": glegend, "@@ROUTES@@": routes, "@@COVER@@": cover,
           "@@GHEAT@@": gheat, "@@CARDS@@": cards_html, "@@FIX@@": fix_html, "@@STRIP@@": strip, "@@NE@@": str(len(evals)), "@@S_STOP@@": s_stop, "@@S_GROUP@@": s_group, "@@S_ROUTE@@": s_route, "@@S_HEAT@@": e(s_heat), "@@S_PERSON@@": e(s_person),
           "@@FG@@": fg, "@@FO@@": fo, "@@PERSONS@@": prow, "@@NP@@": str(n), "@@CODES@@": more_codes, "@@CRITS@@": more_crit}
    page = PAGE
    for k, v in rep.items():
        page = page.replace(k, v)
    return page


PAGE = """<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Plani 회원가입 · 리포트 예시 · PersonaLab</title>
<style>
:root{--g:#2F5D46;--g2:#E6EFEA;--ink:#1c2a23;--mute:#66726c;--line:#e4e9e6;--bg:#f4f6f5;--red:#C0392B;--amber:#E0A21B;--gray:#9aa5a0}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:'Pretendard','Noto Sans KR','Malgun Gothic',system-ui,sans-serif;line-height:1.6;font-size:16px}
.wrap{max-width:900px;margin:0 auto;padding:40px 20px 56px}
.eyebrow{color:var(--g);font-weight:700;font-size:14px}h1{margin:6px 0 10px;font-size:30px;letter-spacing:-.02em}
.concl{font-size:20px;font-weight:700;line-height:1.5;background:#fff;border-radius:18px;padding:18px 24px 14px;box-shadow:0 1px 2px rgba(20,40,30,.05),0 8px 24px rgba(20,40,30,.05);margin:14px 0 8px}
.concl2{font-size:15.5px;font-weight:500;color:#33423b;margin-top:8px;padding-top:10px;border-top:1px solid var(--line)}.concl2 b{color:var(--g)}
.meta{color:var(--mute);font-size:13.5px;margin-bottom:26px}
.part{margin-top:34px}.parthead{display:flex;align-items:center;gap:12px;margin-bottom:12px}.parthead h2{margin:0;font-size:24px;letter-spacing:-.02em}
.chip{font-size:12.5px;font-weight:700;border-radius:999px;padding:3px 11px}.c-ai{background:var(--g2);color:var(--g)}.c-exp{background:#FFF1CC;color:#6b5314}
.card{background:#fff;border-radius:18px;padding:20px 22px;box-shadow:0 1px 2px rgba(20,40,30,.05),0 8px 24px rgba(20,40,30,.05);margin-bottom:14px}
.card h3.t{margin:0 0 12px;font-size:16.5px}.sub{font-weight:500;color:var(--mute);font-size:12.5px;margin-left:6px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px}.two .card{margin-bottom:0}
.os{display:grid;place-items:center;color:#fff;font-weight:700;font-size:13px}.o-ok{background:var(--g)}.o-drop{background:var(--red)}.o-sys{background:var(--amber)}.o-err{background:var(--gray)}
.obar{display:flex;height:30px;border-radius:10px;overflow:hidden;gap:2px}.legend{display:flex;flex-wrap:wrap;gap:4px 14px;margin-top:9px;font-size:13px}
.lg{display:inline-flex;align-items:center;gap:6px}.sw{width:11px;height:11px;border-radius:3px;display:inline-block}
.rates{display:grid;grid-template-columns:1fr 2fr;gap:10px;margin-top:12px}.rates>div{background:var(--g2);border-radius:14px;padding:10px 14px;display:flex;flex-direction:column}
.rates b{font-size:13px;color:var(--g)}.rates span{font-size:21px;font-weight:800;line-height:1.2}.rates em{font-style:normal;font-size:12px;color:var(--mute)}.tiny{font-size:12.5px;color:var(--mute);margin:8px 0 0}
.brow{display:grid;grid-template-columns:92px 1fr 86px;gap:8px;align-items:center;margin:8px 0}.bn{font-weight:700;font-size:14px}.bbar{height:12px;background:var(--bg);border-radius:99px;overflow:hidden}.bbar span{display:block;height:100%;background:var(--amber);border-radius:99px}.bv{font-size:13px}
.grow{display:grid;grid-template-columns:96px 1fr;gap:8px;align-items:center;margin:8px 0}.gn b{display:block;font-size:14px;line-height:1.2}.gn small{color:var(--mute);font-size:12px}.gbar{display:flex;height:20px;border-radius:8px;overflow:hidden;gap:2px}
.route{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:8px 0;border-top:1px solid var(--line)}.route:first-of-type{border-top:0}.rchips{display:flex;align-items:center;flex-wrap:wrap;gap:6px}.rc{background:var(--g2);color:var(--g);font-weight:700;font-size:13.5px;border-radius:8px;padding:3px 10px}.ra{color:#b6c0bb}.rn{white-space:nowrap;font-size:14px}.rlen{font-size:12px;color:var(--mute);margin-left:6px}.rc.off{background:#eceff0;color:#7a8680}
details.fold{padding:0}details.fold>summary{cursor:pointer;display:flex;align-items:baseline;gap:12px;list-style:none;padding:16px 22px}
details.fold>summary::-webkit-details-marker{display:none}details.fold>summary::before{content:'▸';color:var(--g);font-size:14px;width:12px}details.fold[open]>summary::before{content:'▾'}
.ft{font-weight:800;font-size:16.5px;white-space:nowrap}.fs{color:var(--mute);font-size:13.5px;min-width:0}details.fold[open]>summary{padding-bottom:8px}details.fold>:not(summary){margin-left:22px;margin-right:22px}details.fold>:last-child{margin-bottom:18px}
details.cardwrap>article.pcard{box-shadow:none;padding:0;margin:0 22px 18px}.sev{white-space:nowrap}
.tg{margin-left:10px}.tgb{font:inherit;font-size:12.5px;font-weight:700;border:1px solid var(--line);background:#fff;color:var(--g);border-radius:999px;padding:2px 11px;margin-left:6px;cursor:pointer}
details.rest{margin-top:8px}details.rest summary{cursor:pointer;font-weight:700;color:var(--g);font-size:13.5px;padding:4px 0}details.rest.card{background:#fff;border-radius:18px;padding:10px 22px;margin-bottom:14px;box-shadow:0 1px 2px rgba(20,40,30,.05)}
.restlist{list-style:none;margin:6px 0 0;padding:0}.restlist li{display:flex;justify-content:space-between;gap:12px;padding:8px 0;border-top:1px solid var(--line);font-size:14px}.restlist span{color:var(--mute)}
table.gh{width:100%;border-collapse:separate;border-spacing:6px}.gh th{font-size:13px;font-weight:700;text-align:center;vertical-align:bottom}.gh th small{display:block;color:var(--mute);font-weight:500;font-size:11.5px}.gh th.rn2{text-align:left;font-size:14px;white-space:nowrap}.gh td{text-align:center}
.hc{display:block;border-radius:10px;padding:7px 0;font-weight:800;font-size:14.5px}.h-none{background:#f0f2f1;color:#9aa5a0}.h0{background:#eef1ef;color:#7a8680}.h1{background:#fdf0cf;color:#8a6410}.h2{background:#f7cfc9;color:#a3322a}.h3{background:#e9a79e;color:#fff}
.pcard{display:grid;grid-template-columns:190px 1fr;gap:18px;background:#fff;border-radius:18px;padding:18px;margin-bottom:14px;box-shadow:0 1px 2px rgba(20,40,30,.05),0 8px 24px rgba(20,40,30,.05)}
.shot{background:var(--bg);border-radius:12px;padding:7px;align-self:start}.shot img{width:100%;max-height:240px;object-fit:cover;object-position:top;border-radius:8px;display:block;border:1px solid var(--line)}.shot-cap{font-size:11.5px;color:var(--mute);margin-top:5px;text-align:center}
.phead{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.phead h3{margin:0;font-size:20px}.sev{font-size:12.5px;font-weight:700;border-radius:99px;padding:2px 10px}
.sev-moderate{background:#fdf0cf;color:#8a6410}.sev-blocking{background:#fbe4e1;color:var(--red)}.sev-minor{background:#eceff0;color:#5a6761}
.pstat{font-size:13.5px;color:var(--mute)}.pstat b{color:var(--ink);font-size:16px}.gsplit{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}.gchip{font-size:12.5px;font-weight:700;border-radius:8px;padding:2px 9px}
.fact{font-size:12.5px;color:var(--mute);margin-top:7px}
.quotes{list-style:none;margin:10px 0 0;padding:0;display:flex;flex-direction:column;gap:8px}.q{display:flex;flex-direction:column;gap:1px;padding-left:12px;border-left:3px solid var(--line)}
.q.iss{border-left-color:#e6a9a1}.q.gd{border-left-color:#9cc8ae}.who{font-size:12.5px;font-weight:700;color:var(--mute);text-decoration:none}a.who:hover{color:var(--g);text-decoration:underline}.txt{font-size:14px}
.tags{margin-top:10px;font-size:12.5px;color:var(--mute)}.crit{display:inline-block;background:#eef1ef;color:#4d5a54;border-radius:8px;padding:1px 8px;margin-left:4px}
.fix{background:var(--g);color:#fff;border-radius:18px;padding:20px 24px;margin-bottom:14px}.fix-t{font-size:14px;opacity:.9}.tag-ai{background:#fff;color:var(--g);font-size:11.5px;font-weight:800;border-radius:99px;padding:1px 8px;margin-left:6px}
.fix-m{font-size:21px;margin:4px 0 2px}.fix-s{font-size:13px;opacity:.85;margin-bottom:8px}.fix-q{font-size:13.5px;background:rgba(255,255,255,.12);border-radius:10px;padding:7px 12px;margin-top:6px}.fix-q .who{color:#cfe3d7;margin-right:8px}
details.eval{background:#fff;border-radius:18px;padding:12px 22px;margin-bottom:14px;box-shadow:0 1px 2px rgba(20,40,30,.05)}details.eval summary{cursor:pointer;font-weight:700;display:flex;align-items:center;gap:10px}
.srow{display:grid;grid-template-columns:180px 1fr;gap:12px;align-items:center;margin:6px 0}.sname{font-size:14px;font-weight:600}.sbar{display:flex;gap:3px;height:26px}
.ls{display:grid;place-items:center;border-radius:8px;font-size:12.5px;font-weight:700}.lab-good{background:#d8ecdf;color:#1f5a38}.lab-mid{background:#fdf0cf;color:#8a6410}.lab-bad{background:#fbe4e1;color:var(--red)}.lab-na{background:#eceff0;color:#7a8680}
.filters{display:flex;flex-direction:column;gap:8px;margin-bottom:10px}.frow{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.flab{font-size:12.5px;color:var(--mute);width:40px}
.fchip{font:inherit;font-size:13px;font-weight:700;border:1px solid var(--line);background:#fff;color:var(--mute);border-radius:999px;padding:3px 12px;cursor:pointer}.fchip.on{background:var(--g);color:#fff;border-color:var(--g)}
.plist{max-height:440px;overflow:auto;border-top:1px solid var(--line)}
details.person{border-bottom:1px solid var(--line)}details.person summary{cursor:pointer;display:grid;grid-template-columns:150px 100px 1fr auto 80px;gap:10px;align-items:center;padding:10px 4px;font-size:14px;list-style:none}
details.person summary::-webkit-details-marker{display:none}details.person[open] summary{background:#f7faf8}.pn{font-weight:700}.pg,.pe,.pc{color:var(--mute);font-size:13px}
.badge{font-size:12.5px;font-weight:700;border-radius:99px;padding:2px 11px;white-space:nowrap}.b-ok{background:var(--g2);color:var(--g)}.b-drop{background:#fbe4e1;color:var(--red)}.b-sys{background:#fdf0cf;color:#8a6410}.b-err{background:#e9edeb;color:#5a6761}
.pdetail{padding:6px 8px 16px 14px}.ph{font-size:12.5px;font-weight:800;color:var(--g);margin:10px 0 4px}.tl{margin:0;padding-left:20px;display:flex;flex-direction:column;gap:6px}.tl-h{font-size:14px}.tl-h em{font-style:normal;color:var(--mute);font-size:12.5px}
.tl-r{font-size:13px;color:#4d5a54;margin-top:1px}.tl-err .tl-h{color:#5a6761}.pis{margin:0;padding-left:18px;font-size:13.5px}.pis span{color:#4d5a54}.pask{margin-top:12px;font-size:12.5px;color:var(--mute);background:var(--bg);border-radius:10px;padding:7px 12px}
details.more{margin-top:26px;background:#fff;border-radius:18px;padding:4px 22px;box-shadow:0 1px 2px rgba(20,40,30,.05)}details.more summary{cursor:pointer;font-weight:700;padding:14px 0}
details.more h4{margin:12px 0 6px}details.more ul{margin:0 0 12px;padding-left:20px;font-size:14px;color:#33423b}code{background:#eef1ef;border-radius:6px;padding:1px 6px;font-size:12.5px}
.foot{margin-top:22px;font-size:12.5px;color:var(--mute);text-align:center}
@media(max-width:760px){.two,.pcard{grid-template-columns:1fr}.srow{grid-template-columns:1fr}details.person summary{grid-template-columns:1fr 1fr}}
@media print{body{background:#fff}.card,.pcard{box-shadow:none;border:1px solid var(--line)}.plist{max-height:none}}
</style></head><body><div class="wrap">
<div class="eyebrow">PersonaLab · 리포트 예시</div>
<h1>Plani 회원가입, AI 페르소나가 써 봤어요</h1>
<div class="concl">@@CONCL@@@@DIFF@@</div>
<div class="meta">AI 페르소나 @@N@@명 (@@GROUPS@@) · @@MODEL@@ <span class="tg"><button class="tgb" onclick="foldAll(true)">모두 펼치기</button><button class="tgb" onclick="foldAll(false)">모두 접기</button></span></div>

<section class="part"><div class="parthead"><h2>이탈 현황</h2></div>
  <div class="card"><h3 class="t">이탈률</h3>@@BAR@@</div>
  <details class="fold card"><summary><span class="ft">이탈 화면</span><span class="fs">@@S_STOP@@</span></summary>@@STOPS@@</details>
  <details class="fold card"><summary><span class="ft">그룹별 이탈률</span><span class="fs">@@S_GROUP@@</span></summary>@@GOUT@@<div class="legend" style="margin-top:8px">@@GLEG@@</div></details>
  <details class="fold card"><summary><span class="ft">주요 경로</span><span class="fs">@@S_ROUTE@@</span></summary>@@ROUTES@@</details>
</section>

<section class="part"><div class="parthead"><h2>발견한 문제</h2><span class="chip c-ai">AI 분석</span></div>
  <div class="card"><div class="parthead" style="margin-bottom:6px"><h3 class="t" style="margin:0">휴리스틱 평가 <span class="sub">닐슨 10대 휴리스틱을 통합한 8개 기준</span></h3><span class="chip c-exp">별도 실험 · 리포트 연결 전</span></div>
    <p class="tiny" style="margin:0 0 8px">평가 에이전트가 @@NE@@명의 기록을 기준별로 평가했어요. 막대는 좋음 · 보통 · 나쁨 · 판단불가 인원이에요.</p>@@STRIP@@</div>
  <details class="fold card"><summary><span class="ft">그룹별 차이</span><span class="fs">@@S_HEAT@@</span></summary><p class="tiny" style="margin:0 0 6px">불편을 적은 사람 수 / 그룹 인원 · 차이가 큰 화면 순. 색이 진할수록 그 그룹에서 불편을 적은 사람이 많아요. 그룹마다 사람 수가 적어 참고용이에요.</p>@@GHEAT@@</details>
@@CARDS@@
@@FIX@@
</section>

<section class="part"><div class="parthead"><h2>사람별 보기</h2></div>
  <details class="fold card"><summary><span class="ft">사람 목록</span><span class="fs">@@S_PERSON@@</span></summary>
    <div class="filters"><div class="frow"><span class="flab">그룹</span>@@FG@@</div><div class="frow"><span class="flab">결과</span>@@FO@@</div></div>
    <div class="plist">@@PERSONS@@</div>
  </details>
</section>

<details class="more"><summary>자세히 보기: 용어와 기준</summary>
  <h4>그만둔 이유 8가지 (고정)</h4><ul>@@CODES@@</ul>
  <h4>평가 기준 8가지</h4><ul>@@CRITS@@</ul>
</details>
<div class="foot">AI 페르소나의 응답이며 실제 사용자 결과가 아니에요. 사람 수가 적어 참고용으로만 봐 주세요.</div>
</div>
<script>
var st={g:'all',o:'all'};
function applyFilter(){document.querySelectorAll('details.person').forEach(function(d){var ok=(st.g==='all'||d.dataset.group===st.g)&&(st.o==='all'||d.dataset.out===st.o);d.style.display=ok?'':'none'})}
document.querySelectorAll('.fchip').forEach(function(b){b.addEventListener('click',function(){var k=b.dataset.k;st[k]=b.dataset.v;document.querySelectorAll('.fchip[data-k="'+k+'"]').forEach(function(x){x.classList.toggle('on',x===b)});applyFilter()})});
function foldAll(o){document.querySelectorAll('details.fold').forEach(function(d){d.open=o})}
function openAncestors(d){var x=d;while(x){if(x.tagName==='DETAILS')x.open=true;x=x.parentElement}}
function openPerson(id){st.g='all';st.o='all';document.querySelectorAll('.fchip').forEach(function(x){x.classList.toggle('on',x.dataset.v==='all')});applyFilter();var d=document.getElementById('p-'+id);if(d){openAncestors(d);d.scrollIntoView({block:'center'})}}
</script>
</body></html>"""


if __name__ == "__main__":
    ex, ev, samples, out = (Path(a) for a in sys.argv[1:5])
    people = [json.loads(x) for x in (ex / "logs.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    run = json.loads((ex / "run.json").read_text(encoding="utf-8"))
    evals = [json.loads(x) for x in (ev / "results.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    out.write_text(build(people, run, evals, shoot_samples(samples)), encoding="utf-8")
    print("written", out)
