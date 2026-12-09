"""회차 비교 HTML. 같은 테스트의 두 회차(예: 화면을 고치기 전과 후)를 나란히 본다.

  backend/.venv/Scripts/python.exe data/ux_eval/scripts/make_compare_html.py <1회차 explore 폴더> <2회차 explore 폴더> <출력.html>
      [--a-label "1회차 · 수정 전"] [--b-label "2회차 · 수정 후"]

두 회차의 사람·모델·과제·최대 턴이 같아야 비교가 의미 있다. 다르면 위쪽에 '비교하기 어려워요'로 표시한다.
화면이 바뀐 곳은 두 회차에서 AI가 본 화면 요소를 세어 자동으로 찾는다. 숫자는 모두 기록에서 센 값이다.
AI 응답은 같은 조건에서도 달라질 수 있어, 작은 차이는 우연일 수 있다.
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make_report_html import (BADGE, CODE_KO, DIM_TO_CRITERION, OUT_META, PAGE as REPORT_PAGE, e, facts_of, gname,  # noqa: E402
                              outcome, pct, pid, who)

OUT_LABEL = {"도달": "끝까지 도착", "그만둠": "그만둠", "횟수": "횟수 제한", "오류": "중간에 오류"}
STATUS = {"gone": ("사라졌어요", "st-good"), "less": ("줄었어요", "st-good"), "same": ("그대로예요", "st-same"),
          "more": ("늘었어요", "st-bad"), "new": ("새로 생겼어요", "st-bad"), "newscreen": ("새로 본 화면", "st-same")}


def load(folder: Path):
    people = [json.loads(x) for x in (folder / "logs.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    return people, run


def collect(people):
    out = {"n": len(people), "outcome": Counter(outcome(p) for p in people), "order": [], "stop": defaultdict(Counter),
           "arrive": Counter(), "issue": defaultdict(lambda: defaultdict(set)), "elements": {}, "by_pid": {}, "group": defaultdict(Counter),
           "gsize": Counter(gname(p) for p in people)}
    for p in people:
        seen = []
        for s in p["steps"]:
            if s["screen_label"] not in seen:
                seen.append(s["screen_label"])
            if s["screen_label"] not in out["order"]:
                out["order"].append(s["screen_label"])
            out["elements"].setdefault(s["screen_label"], s["elements"])
            for o in (s["action"].get("observations") or []):
                if o["polarity"] == "issue":
                    out["issue"][s["screen_label"]][DIM_TO_CRITERION.get(o["dimension"], "그 밖의 불편")].add(pid(p))
        for lab in seen:
            out["arrive"][lab] += 1
        last = next((s for s in reversed(p["steps"]) if s.get("row")), p["steps"][-1])
        if outcome(p) != "도달":                       # 이탈 화면은 멈춘 사람만 센다 (끝까지 간 사람의 마지막 화면은 제외)
            out["stop"][last["screen_label"]][outcome(p)] += 1
        out.setdefault("acts", []).append(sum(1 for s in p["steps"] if (s.get("row") or {}).get("action") in ("click", "fill", "scroll")))
        out["by_pid"][pid(p)] = {"who": who(p), "group": gname(p), "o": outcome(p), "screens": len(seen), "end": last["screen_label"]}
        out["group"][gname(p)][outcome(p)] += 1
    return out


def stacked(c: Counter, total: int) -> str:
    return "".join(f'<span class="os {cl}" style="flex:{c[k]}">{c[k]}</span>' for k, _, cl in OUT_META if c[k])


def delta(a: int, b: int, good_when_up: bool) -> str:
    d = b - a
    if d == 0:
        return '<span class="dl dl0">변화 없음</span>'
    good = (d > 0) == good_when_up
    return f'<span class="dl {"dlg" if good else "dlb"}">{"+" if d > 0 else ""}{d}명</span>'


NAMES = ["현재 상태 안내", "익숙한 표현 사용", "자유로운 되돌리기", "일관성과 표준 준수",
         "오류 예방과 복구 지원", "기억보다 인식", "빠른 경로와 도움말 제공", "간결한 화면 구성"]
LCLS = {"좋음": "lab-good", "보통": "lab-mid", "나쁨": "lab-bad", "판단불가": "lab-na"}


def load_eval(folder):
    if not folder:
        return []
    f = Path(folder) / "results.jsonl"
    return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()] if f.exists() else []


def heuristic_html(ea, eb, la, lb) -> str:
    """평가 에이전트의 닐슨 8개 기준 판정을 두 회차에 같은 기준으로 비교한다."""
    if not ea or not eb:
        return ""
    keys = list(ea[0]["eval"]["criteria"])

    def bar(rows, key):
        c = Counter(r["eval"]["criteria"][key]["label"] for r in rows)
        return "".join(f'<span class="ls {LCLS[l]}" style="flex:{c[l]}">{l} {c[l]}</span>' for l in ("좋음", "보통", "나쁨", "판단불가") if c[l])

    def score(rows, key):
        c = Counter(r["eval"]["criteria"][key]["label"] for r in rows)
        m = c["좋음"] + c["보통"] + c["나쁨"]
        return None if m == 0 else (c["좋음"] * 2 + c["보통"]) / (2 * m)

    body = ""
    for i, key in enumerate(keys):
        sa, sb = score(ea, key), score(eb, key)
        if sa is None or sb is None:
            tag = ("판단불가", "st-same")
        elif sb - sa >= 0.25:
            tag = ("좋아졌어요", "st-good")
        elif sb - sa <= -0.25:
            tag = ("나빠졌어요", "st-bad")
        else:
            tag = ("비슷해요", "st-same")
        body += (f'<div class="hrow"><div class="hn">{e(NAMES[i])}</div><div class="hb">'
                 f'<div class="sbar">{bar(ea, key)}</div><div class="sbar">{bar(eb, key)}</div></div><span class="st {tag[1]}">{tag[0]}</span></div>')
    return ('<section class="part"><div class="parthead"><h2>휴리스틱 평가 비교</h2><span class="chip c-exp">별도 실험 · 리포트 연결 전</span></div>'
            f'<div class="card"><p class="tiny" style="margin:0 0 8px">평가 에이전트가 두 회차의 기록을 닐슨 10대 휴리스틱을 통합한 8개 기준으로 같게 평가했어요. '
            f'위 막대는 {e(la)}({len(ea)}명), 아래 막대는 {e(lb)}({len(eb)}명)예요. 평가한 사람 수가 달라 막대 길이는 비율로 봐요.</p>{body}'
            '<p class="tiny">“좋아졌어요 · 나빠졌어요”는 좋음 · 보통 · 나쁨을 점수로 바꿔 0.25 이상 달라졌을 때만 표시해요. AI 판정이라 참고용이에요.</p></div></section>')


def build(A, B, ra, rb, la, lb, evals=((), ())) -> str:
    na, nb = A["n"], B["n"]
    # ---- 비교 가능 여부
    problems = []
    if set(A["by_pid"]) != set(B["by_pid"]):
        problems.append(f"사람이 달라요 ({na}명 / {nb}명, 겹치는 사람 {len(set(A['by_pid']) & set(B['by_pid']))}명)")
    for k, t in (("model", "모델"), ("max_turns", "최대 턴"), ("task", "과제"), ("goal", "목표")):
        if ra.get(k) != rb.get(k):
            problems.append(f"{t}이 달라요 ({e(str(ra.get(k)))} / {e(str(rb.get(k)))})")
    ban = ""
    if problems:
        ban = '<div class="banner warn"><b>조건이 달라 비교하기 어려워요.</b> ' + " · ".join(problems) + "</div>"

    # ---- 한 줄 결론
    ra_ok, rb_ok = A["outcome"]["도달"], B["outcome"]["도달"]
    if rb_ok > ra_ok:
        concl = f"{lb}에서 끝까지 간 사람이 <b>{ra_ok}명 → {rb_ok}명</b>으로 늘었어요."
    elif rb_ok < ra_ok:
        concl = f"{lb}에서 끝까지 간 사람이 <b>{ra_ok}명 → {rb_ok}명</b>으로 줄었어요."
    else:
        concl = f"끝까지 간 사람 수는 두 회차가 <b>{ra_ok}명</b>으로 같았어요."
    sa = sum(v.get("횟수", 0) for v in A["stop"].values())
    sb = sum(v.get("횟수", 0) for v in B["stop"].values())
    concl2 = f"횟수 제한에 걸린 사람은 {sa}명 → {sb}명이에요." if (sa or sb) else ""

    # ---- 무엇이 달라졌나 (화면 요소 자동 비교)
    changes = []
    for lab in A["order"]:
        if lab in B["elements"]:
            fa, fb = facts_of(A["elements"][lab]), facts_of(B["elements"][lab])
            if fa != fb:
                changes.append(f"<li><b>{e(lab)}</b> 화면: {e(fa or '요소 없음')} → <b>{e(fb or '요소 없음')}</b></li>")
    added = [x for x in B["order"] if x not in A["order"]]
    removed = [x for x in A["order"] if x not in B["order"]]
    if added:
        changes.append(f"<li>2회차에서 새로 보인 화면: {', '.join(e(x) for x in added)}</li>")
    if removed:
        changes.append(f"<li>2회차에서 안 보인 화면: {', '.join(e(x) for x in removed)}</li>")
    same_bits = [f"같은 사람 {len(set(A['by_pid']) & set(B['by_pid']))}명", f"모델 {e(str(rb.get('model')))}", f"최대 {rb.get('max_turns')}턴"]
    if changes:
        changed_html = "<ul class='chg'>" + "".join(changes[:3]) + "</ul>"
        if len(changes) > 3:
            changed_html += f'<details class="rest"><summary>나머지 {len(changes) - 3}개 보기</summary><ul class="chg">{"".join(changes[3:])}</ul></details>'
    else:
        changed_html = "<p class='tiny'>화면 요소가 바뀐 곳을 찾지 못했어요.</p>"

    # ---- 이탈률 전후
    def rate_box(title, a_txt, b_txt, d_html):
        return f'<div class="rb"><b>{title}</b><div class="rbv"><span>{a_txt}</span><i>→</i><span class="after">{b_txt}</span></div>{d_html}</div>'
    ea, eb = ra_ok + A["outcome"]["그만둠"], rb_ok + B["outcome"]["그만둠"]
    legend = "".join(f'<span class="lg"><i class="sw {c}"></i>{t}</span>' for _, t, c in OUT_META)
    bars = (f'<div class="cmp"><div class="cl">{e(la)}</div><div class="obar">{stacked(A["outcome"], na)}</div></div>'
            f'<div class="cmp"><div class="cl">{e(lb)}</div><div class="obar">{stacked(B["outcome"], nb)}</div></div>'
            f'<div class="legend">{legend}</div>')
    avg_a, avg_b = sum(A["acts"]) / na, sum(B["acts"]) / nb
    d_avg = avg_b - avg_a
    avg_delta = ('<span class="dl dl0">변화 없음</span>' if abs(d_avg) < 0.05
                 else f'<span class="dl {"dlg" if d_avg < 0 else "dlb"}">{d_avg:+.1f}번</span>')
    rates = ('<div class="rates2">'
             + rate_box("완주율", f"{ra_ok}/{na}명", f"{rb_ok}/{nb}명", delta(ra_ok, rb_ok, True))
             + rate_box("이탈률", f"{A['outcome']['그만둠']}/{ea}명", f"{B['outcome']['그만둠']}/{eb}명", delta(A['outcome']['그만둠'], B['outcome']['그만둠'], False))
             + rate_box("평균 행동 수", f"{avg_a:.1f}번", f"{avg_b:.1f}번", avg_delta)
             + "</div><p class='tiny'>횟수 제한과 오류는 이탈로 세지 않아요. 행동 수는 클릭 · 입력 · 스크롤 횟수예요. 두 회차 모두 한 번씩만 돌렸어요.</p>")

    # ---- 이탈 화면 전후
    screens = sorted(set(A["stop"]) | set(B["stop"]), key=lambda s: -(sum(A["stop"][s].values()) + sum(B["stop"][s].values())))

    def srow(s):
        a, b = sum(A["stop"][s].values()), sum(B["stop"][s].values())
        return (f'<div class="srow2"><div class="sn">{e(s)}</div><div class="sbars">'
                f'<div class="sb"><span class="bA" style="width:{a / na * 100:.0f}%"></span><em>{a}명</em></div>'
                f'<div class="sb"><span class="bB" style="width:{b / nb * 100:.0f}%"></span><em>{b}명</em></div></div></div>')
    stop_html = "".join(srow(s) for s in screens[:4])
    if len(screens) > 4:
        stop_html += f'<details class="rest"><summary>나머지 {len(screens) - 4}개 화면</summary>{"".join(srow(s) for s in screens[4:])}</details>'
    if not screens:
        stop_html = "<p class='tiny'>두 회차 모두 중간에 멈춘 사람이 없어요.</p>"
    else:
        stop_html += f'<div class="legend" style="margin-top:8px"><span class="lg"><i class="sw bA"></i>{e(la)}</span><span class="lg"><i class="sw bB"></i>{e(lb)}</span></div>'

    # ---- 그룹별 전후
    groups = list(dict.fromkeys(list(A["gsize"]) + list(B["gsize"])))
    grows = "".join(
        f'<div class="grow2"><div class="gn"><b>{e(g)}</b><small>{A["gsize"][g]}명</small></div><div class="g2">'
        f'<div class="gbar">{stacked(A["group"][g], A["gsize"][g])}</div><div class="gbar">{stacked(B["group"][g], B["gsize"][g])}</div></div></div>' for g in groups)

    # ---- 문제 상태 (화면 x 기준 별 불편을 적은 사람 수)
    pairs = []
    for lab in dict.fromkeys(A["order"] + B["order"]):
        for crit in set(A["issue"][lab]) | set(B["issue"][lab]):
            a, b = len(A["issue"][lab][crit]), len(B["issue"][lab][crit])
            arr_a, arr_b = A["arrive"][lab], B["arrive"][lab]          # 그 화면을 본 사람 수 (분모)
            ra_, rb_ = (a / arr_a if arr_a else None), (b / arr_b if arr_b else None)
            if ra_ is None:
                kind = "newscreen"                                       # 1회차에는 보지 못한 화면
            elif rb_ is None:
                kind = "gone"
            elif rb_ == 0 and ra_ > 0:
                kind = "gone"
            elif ra_ == 0 and rb_ > 0:
                kind = "new"
            elif rb_ - ra_ <= -0.2:
                kind = "less"
            elif rb_ - ra_ >= 0.2:
                kind = "more"
            else:
                kind = "same"
            pairs.append((lab, crit, a, b, kind, arr_a, arr_b))
    pairs.sort(key=lambda t: (-max(t[2] / max(t[5], 1), t[3] / max(t[6], 1)), t[0]))

    def prow(t):
        lab, crit, a, b, kind, arr_a, arr_b = t
        txt, cls = STATUS[kind]
        return (f'<div class="prow2"><div class="pt"><b>{e(lab)}</b><span class="crit">{e(crit)}</span></div>'
                f'<div class="pn2">{a}/{arr_a}명 <i>→</i> <b>{b}/{arr_b}명</b></div><span class="st {cls}">{txt}</span></div>')
    prob_html = "".join(prow(t) for t in pairs[:5])
    if len(pairs) > 5:
        prob_html += f'<details class="rest"><summary>나머지 {len(pairs) - 5}개</summary>{"".join(prow(t) for t in pairs[5:])}</details>'
    prob_html += '<p class="tiny">“불편을 적은 사람 / 그 화면을 본 사람”이에요. 화면에 간 사람 수가 달라도 공평하게 비교하려고 나눴어요. AI가 적은 말이라 같은 조건에서도 달라질 수 있어요.</p>'

    # ---- 같은 사람 비교
    prs = ""
    for k in A["by_pid"]:
        a = A["by_pid"][k]
        b = B["by_pid"].get(k)
        if not b:
            continue
        flag = "" if a["o"] == b["o"] else ' class="chgd"'
        prs += (f'<div class="pp"{flag}><div class="pw"><b>{e(a["who"])}</b><small>{e(a["group"])}</small></div>'
                f'<span class="badge {BADGE[a["o"]]}">{OUT_LABEL[a["o"]]}</span><i>→</i><span class="badge {BADGE[b["o"]]}">{OUT_LABEL[b["o"]]}</span>'
                f'<span class="pe2">{e(a["end"])} → {e(b["end"])}</span></div>')
    changed = sum(1 for k in A["by_pid"] if k in B["by_pid"] and A["by_pid"][k]["o"] != B["by_pid"][k]["o"])

    # ---- 접힌 줄에 보일 한 줄 요약
    if screens:
        t = screens[0]
        s_stop = f"{e(t)} {sum(A['stop'][t].values())}명 → {sum(B['stop'][t].values())}명"
    else:
        s_stop = "두 회차 모두 중간에 멈춘 사람이 없어요"
    up = [g for g in groups if B["group"][g]["도달"] > A["group"][g]["도달"]]
    s_grp = ("끝까지 간 사람이 늘어난 그룹: " + ", ".join(e(g) for g in up)) if up else "그룹별로 큰 변화가 없어요"
    kinds = Counter(t[4] for t in pairs)
    s_prob = " · ".join(f"{STATUS[k][0]} {kinds[k]}" for k in ("less", "gone", "same", "more", "new", "newscreen") if kinds[k]) or "비교할 문제가 없어요"
    rep = {"@@BAN@@": ban, "@@S_STOP@@": s_stop, "@@S_GRP@@": s_grp, "@@S_PROB@@": e(s_prob), "@@CONCL@@": concl + (f" <span class='c2'>{concl2}</span>" if concl2 else ""), "@@LA@@": e(la), "@@LB@@": e(lb),
           "@@SAME@@": " · ".join(same_bits), "@@CHG@@": changed_html, "@@BARS@@": bars, "@@RATES@@": rates, "@@STOP@@": stop_html,
           "@@HEUR@@": heuristic_html(evals[0], evals[1], la, lb), "@@GROUPS@@": grows, "@@PROBS@@": prob_html, "@@PEOPLE@@": prs, "@@NCH@@": str(changed), "@@NP@@": str(len(A["by_pid"]))}
    page = PAGE.replace("@@STYLE@@", re.search(r"<style>(.*?)</style>", REPORT_PAGE, re.S).group(1))
    for k, v in rep.items():
        page = page.replace(k, v)
    return page


PAGE = """<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>회차 비교 · PersonaLab</title>
<style>@@STYLE@@
.banner{border-radius:12px;padding:10px 14px;font-size:14px;margin:0 0 14px}.banner.warn{background:#fbe4e1;color:#8c2a20;border:1px solid #f0bdb6}.banner.info{background:#FFF6DD;color:#6b5314;border:1px solid #F0DDA0}
.c2{display:block;font-size:15px;font-weight:500;color:#33423b;margin-top:6px}.concl b{color:var(--g)}
.chg{margin:0;padding-left:20px;font-size:15px}.chg li{margin:4px 0}.same{margin-top:10px;font-size:13px;color:var(--mute)}
.cmp{display:grid;grid-template-columns:130px 1fr;gap:10px;align-items:center;margin:6px 0}.cl{font-size:13.5px;font-weight:700}
.rates2{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:12px}.rb{background:var(--g2);border-radius:14px;padding:10px 14px}.rb>b{font-size:13px;color:var(--g)}.rbv{display:flex;align-items:baseline;gap:8px;font-size:18px;font-weight:700;color:var(--mute)}.rbv .after{color:var(--ink);font-weight:800;font-size:22px}.rbv i{font-style:normal;color:#b6c0bb}
.dl{font-size:12.5px;font-weight:800;border-radius:99px;padding:1px 9px}.dlg{background:#d8ecdf;color:#1f5a38}.dlb{background:#fbe4e1;color:var(--red)}.dl0{background:#eceff0;color:#7a8680}
.srow2{display:grid;grid-template-columns:96px 1fr;gap:8px;align-items:center;margin:8px 0}.sn{font-weight:700;font-size:14px}.sbars{display:flex;flex-direction:column;gap:4px}.sb{display:flex;align-items:center;gap:8px;height:12px}.sb span{display:block;height:100%;border-radius:99px;min-width:2px}.sb em{font-style:normal;font-size:12px;color:var(--mute)}
.hrow{display:grid;grid-template-columns:170px 1fr 100px;gap:10px;align-items:center;margin:8px 0}.hn{font-size:14px;font-weight:600}.hb{display:flex;flex-direction:column;gap:3px}.hb .sbar{height:22px}
.bA{background:#b9c3be}.bB{background:var(--g)}.sw.bA{background:#b9c3be}.sw.bB{background:var(--g)}
.grow2{display:grid;grid-template-columns:96px 1fr;gap:8px;align-items:center;margin:8px 0}.g2{display:flex;flex-direction:column;gap:3px}.g2 .gbar{height:16px}
.prow2{display:grid;grid-template-columns:1fr 110px 110px;gap:10px;align-items:center;padding:9px 0;border-top:1px solid var(--line)}.prow2:first-of-type{border-top:0}.pt{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.pn2{font-size:14px;color:var(--mute);white-space:nowrap}.pn2 i{font-style:normal;color:#b6c0bb}.pn2 b{color:var(--ink)}
.st{font-size:12.5px;font-weight:800;border-radius:99px;padding:2px 10px;text-align:center}.st-good{background:#d8ecdf;color:#1f5a38}.st-same{background:#eceff0;color:#5a6761}.st-bad{background:#fbe4e1;color:var(--red)}
.pplist{max-height:420px;overflow:auto;border-top:1px solid var(--line)}.pp{display:grid;grid-template-columns:170px auto auto auto 1fr;gap:10px;align-items:center;padding:9px 4px;border-bottom:1px solid var(--line)}.pp.chgd{background:#f7faf8}.pw b{display:block;font-size:14px}.pw small{color:var(--mute);font-size:12px}.pp i{font-style:normal;color:#b6c0bb}.pe2{font-size:12.5px;color:var(--mute)}
@media(max-width:760px){.cmp,.prow2,.pp{grid-template-columns:1fr}.rates2{grid-template-columns:1fr}}
</style></head><body><div class="wrap">
<div class="eyebrow">PersonaLab · 회차 비교 예시</div>
<h1>Plani 회원가입, 화면을 고친 뒤 달라졌나요?</h1>
@@BAN@@
<div class="concl">@@CONCL@@</div>
<div class="banner info" style="margin-top:12px">AI 응답은 같은 조건에서 다시 돌려도 달라질 수 있어요. 한 번씩만 돌렸고 사람 수가 적어서, <b>작은 차이는 우연일 수 있어요.</b></div>

<section class="part"><div class="parthead"><h2>무엇이 달라졌나</h2></div>
  <div class="card"><h3 class="t">바뀐 화면 <span class="sub">@@LA@@ → @@LB@@</span></h3>@@CHG@@<div class="same">같은 것: @@SAME@@</div></div>
</section>

@@HEUR@@

<section class="part"><div class="parthead"><h2>이탈률 비교</h2></div>
  <div class="card"><h3 class="t">끝난 모습</h3>@@BARS@@@@RATES@@</div>
  <details class="fold card"><summary><span class="ft">이탈 화면</span><span class="fs">@@S_STOP@@</span></summary>@@STOP@@</details>
  <details class="fold card"><summary><span class="ft">그룹별</span><span class="fs">@@S_GRP@@</span></summary><p class="tiny" style="margin:0 0 4px">위: 1회차 · 아래: 2회차</p>@@GROUPS@@</details>
</section>

<section class="part"><div class="parthead"><h2>문제 비교</h2><span class="chip c-ai">AI 분석</span></div>
  <details class="fold card"><summary><span class="ft">화면별 불편</span><span class="fs">@@S_PROB@@</span></summary>@@PROBS@@</details>
</section>

<section class="part"><div class="parthead"><h2>같은 사람 비교</h2></div>
  <details class="fold card"><summary><span class="ft">사람 목록</span><span class="fs">@@NP@@명 중 @@NCH@@명의 결과가 달라졌어요</span></summary><div class="pplist">@@PEOPLE@@</div></details>
</section>
<p style="text-align:center;margin:18px 0 0"><button class="tgb" onclick="foldAll(true)">모두 펼치기</button><button class="tgb" onclick="foldAll(false)">모두 접기</button></p>
<div class="foot">AI 페르소나의 응답이며 실제 사용자 결과가 아니에요. 사람 수가 적어 참고용으로만 봐 주세요.</div>
</div>
<script>function foldAll(o){document.querySelectorAll('details.fold').forEach(function(d){d.open=o})}</script>
</body></html>"""


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("out")
    ap.add_argument("--a-label", default="1회차 · 수정 전")
    ap.add_argument("--b-label", default="2회차 · 수정 후")
    ap.add_argument("--a-eval", help="1회차 평가 결과 폴더(results.jsonl)")
    ap.add_argument("--b-eval", help="2회차 평가 결과 폴더(results.jsonl)")
    x = ap.parse_args()
    pa, ra = load(Path(x.a))
    pb, rb = load(Path(x.b))
    Path(x.out).write_text(build(collect(pa), collect(pb), ra, rb, x.a_label, x.b_label, (load_eval(x.a_eval), load_eval(x.b_eval))), encoding="utf-8")
    print("written", x.out)
