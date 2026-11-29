"""리포트 예시 HTML 생성. 실제로 돌린 탐색 기록(explore_logs.py)과 평가 결과(evaluate_logs.py)로 만든다.

  backend/.venv/Scripts/python.exe data/ux_eval/scripts/make_report_example.py <explore 폴더> <eval 폴더> <출력.html>

숫자는 모두 기록에서 센다. 예시용으로 지어낸 값은 없다. AI 페르소나 응답이며 실제 사용자 결과가 아니다.
"""
import html
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import config as C  # noqa: E402

# 탐색 관찰 차원 -> 닐슨 8개 기준 (팀의 매핑, 차원당 하나). 닐슨 기준 밖은 따로 둔다.
DIM_TO_CRITERION = {"이해": "익숙한 표현 사용", "길찾기": "자유로운 되돌리기", "피드백": "현재 상태 안내",
                    "시각": "일관성과 표준 준수", "입력": "간결한 화면 구성", "인상": "간결한 화면 구성"}
OUTSIDE = ("신뢰", "조작성")
# 평가 에이전트 응답 키 -> 표시 이름 (config.CRITERIA_NN 의 순서와 같다)
NAMES = ["현재 상태 안내", "익숙한 표현 사용", "자유로운 되돌리기", "일관성과 표준 준수",
         "오류 예방과 복구 지원", "기억보다 인식", "빠른 경로와 도움말 제공", "간결한 화면 구성"]
EVAL_KEYS = list(C.CRITERIA_NN)
SEV_RANK = {"blocking": 3, "moderate": 2, "minor": 1, None: 0}
SEV_KO = {"blocking": "중단 수준", "moderate": "보통", "minor": "경미"}
LABEL_CLASS = {"좋음": "good", "보통": "mid", "나쁨": "bad", "판단불가": "na"}
e = html.escape
DATA: dict = {}        # PPT 슬라이드가 같은 숫자를 쓰도록 build()가 채운다


def load(explore_dir: Path, eval_dir: Path):
    people = [json.loads(x) for x in (explore_dir / "logs.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    run = json.loads((explore_dir / "run.json").read_text(encoding="utf-8"))
    evals = [json.loads(x) for x in (eval_dir / "results.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    return people, run, evals


def outcome(p) -> str:
    if p["status"] != "ok":
        return "오류"
    last = next((s["row"] for s in reversed(p["steps"]) if s.get("row")), None) or {}
    if last.get("action") == "complete":
        return "도달"
    if last.get("action") == "abandon":
        return "이탈"
    return "마침"                                                       # 턴 한도 등 시스템 종료


def who(p) -> str:
    q = p["persona"]
    return f"{q['age']}세 {q['sex']} · {q['job_group']}"


def build(people, run, evals) -> str:
    n = len(people)
    out = Counter(outcome(p) for p in people)
    dropped = [p for p in people if outcome(p) == "이탈"]
    codes = Counter(next(s["row"] for s in reversed(p["steps"]) if s.get("row"))["drop_reason"] for p in dropped)
    # 화면별: 도착 / 멈춘 곳
    order, arrive, stop = [], Counter(), defaultdict(Counter)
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
        stop[last["screen_label"]][outcome(p)] += 1
    # 문제 목록: 정상 종료한 사람만(평가와 같은 사람), 닐슨 기준별로 묶는다
    ok = [p for p in people if p["status"] == "ok"]
    groups = {}
    for p in ok:
        for s in p["steps"]:
            for o in (s["action"].get("observations") or []):
                if o["polarity"] != "issue":
                    continue
                crit = DIM_TO_CRITERION.get(o["dimension"], "닐슨 기준 밖")
                key = (crit, s["screen_label"])
                g = groups.setdefault(key, {"people": set(), "sev": None, "note": "", "dims": set()})
                g["people"].add(p["persona"]["persona_id"] + p["persona"]["panel"])
                g["dims"].add(o["dimension"])
                if SEV_RANK[o.get("severity")] > SEV_RANK[g["sev"]] or not g["note"]:
                    g["sev"], g["note"] = o.get("severity"), o["note"]
    issues = sorted(groups.items(), key=lambda kv: (-SEV_RANK[kv[1]["sev"]], -len(kv[1]["people"])))

    def tile(label, value, cls, sub=""):
        return f'<div class="tile {cls}"><div class="num">{value}</div><div class="lab">{label}</div><div class="sub">{sub}</div></div>'

    ended = out["도달"] + out["이탈"]
    seg = lambda cls, k: f'<span class="seg {cls}" style="flex:{out[k]}" title="{k} {out[k]}명"></span>' if out[k] else ""
    css_part1 = f"""
<div id="part1" class="grid2">
  <section class="card">
    <h2><span class="dot g"></span>사실 <small>코드가 센 값</small></h2>
    <div class="tiles">
      {tile("전체", n, "t-all", "페르소나")}
      {tile("목표 도달", out["도달"], "t-ok", "완주")}
      {tile("탐색 중단", out["이탈"], "t-drop", "이탈")}
      {tile("탐색 마침", out["마침"], "t-sys", "턴 한도 등")}
      {tile("실행 오류", out["오류"], "t-err", "조작 실패")}
    </div>
    <div class="bar">{seg("s-ok", "도달")}{seg("s-drop", "이탈")}{seg("s-sys", "마침")}{seg("s-err", "오류")}</div>
    <div class="metrics">
      <div class="m"><b>완주율</b><span>{out["도달"]}명 / {n}명</span></div>
      <div class="m"><b>이탈률</b><span>{out["이탈"]}명 / {ended}명 <em>목표 도달 + 탐색 중단 기준</em></span></div>
    </div>
    <p class="note">시스템이 끊은 종료와 실행 오류는 이탈로 세지 않습니다. 표본이 작아 비율보다 인원 수를 먼저 봅니다.</p>
  </section>
  <section class="card">
    <h2><span class="dot g"></span>화면별 잔존 <small>도착한 사람 수</small></h2>
    <div class="flow">"""
    for i, lab in enumerate(order):
        st = stop[lab]
        stops = " ".join(f'<i class="pill {c}">{k} {st[k]}</i>' for k, c in (("이탈", "p-drop"), ("마침", "p-sys"), ("오류", "p-err")) if st[k])
        css_part1 += f"""
      <div class="step"><div class="step-n">{i + 1}</div><div class="step-b"><div class="step-t">{e(lab)}</div>
        <div class="step-bar"><span style="width:{arrive[lab] / n * 100:.0f}%"></span></div>
        <div class="step-s"><b>{arrive[lab]}명 도착</b>{(" · 여기서 멈춤 " + stops) if stops else ""}</div></div></div>"""
    css_part1 += f"""
      <div class="step ghost"><div class="step-n">+</div><div class="step-b"><div class="step-t">이후 화면 (인증 · 가입 완료)</div>
        <div class="step-s">열리지 않음. 폼 제출이 막혀 누구도 지나가지 못함</div></div></div>
    </div>
    <h3>이탈 이유 분포 <small>8개 코드 고정</small></h3>
    <div class="codes">"""
    for code in C.DROP_REASONS:
        c = codes.get(code, 0)
        css_part1 += f'<span class="code {"on" if c else ""}">{code}{f" <b>{c}</b>" if c else ""}</span>'
    css_part1 += "</div></section></div>"

    # 문제 목록
    rows = ""
    for (crit, screen), g in issues[:6]:
        note = g["note"] if len(g["note"]) <= 96 else g["note"][:94].rstrip() + "…"
        rows += f"""
      <li class="issue"><div class="i-h"><span class="crit {'out' if crit == '닐슨 기준 밖' else ''}">{e(crit)}</span>
        <span class="sev sev-{g['sev'] or 'minor'}">{SEV_KO.get(g['sev'], '경미')}</span>
        <span class="i-m">{e(screen)} · {len(g['people'])}명 / {len(ok)}명</span></div>
        <div class="i-n">“{e(note)}”</div></li>"""
    # 평가 히트맵
    head = "".join(f'<th><div class="pc">{e(str(p["persona"]["age"]))}세<br>{e(p["persona"]["job_group"])}</div></th>'
                   for p in evals)
    hm = ""
    for i, key in enumerate(EVAL_KEYS):
        cells = "".join(f'<td><span class="lab-{LABEL_CLASS[p["eval"]["criteria"][key]["label"]]}">{p["eval"]["criteria"][key]["label"]}</span></td>'
                        for p in evals)
        hm += f"<tr><th class='rn'>{e(NAMES[i])}</th>{cells}</tr>"
    allbad = [NAMES[i] for i, k in enumerate(EVAL_KEYS) if all(p["eval"]["criteria"][k]["label"] == "나쁨" for p in evals)]
    css_part2 = f"""
<div id="part2" class="grid2">
  <section class="card">
    <h2><span class="dot g"></span>문제 목록 <small>탐색 에이전트의 관찰 · 닐슨 기준으로 묶음</small></h2>
    <ul class="issues">{rows}</ul>
    <p class="note">정상 종료한 {len(ok)}명의 관찰입니다. 관찰 차원을 닐슨 기준으로 옮긴 대응은 팀의 해석입니다.</p>
  </section>
  <section class="card">
    <h2><span class="dot a"></span>흐름 평가 <small>평가 에이전트 · 닐슨 8개 기준</small></h2>
    <span class="tag-exp">별도 실험 · 리포트 연결 전</span>
    <table class="hm"><thead><tr><th></th>{head}</tr></thead><tbody>{hm}</tbody></table>
    <p class="note">{("모두 '나쁨': " + ", ".join(allbad) + ". ") if allbad else ""}평가도 AI 응답이며 정확도는 아직 검증하지 않았습니다.</p>
  </section>
</div>"""

    seen_screens = len(order)
    DATA.update({
        "issues": [{"crit": c, "screen": s_, "people": len(g["people"]), "total": len(ok),
                    "sev": SEV_KO.get(g["sev"], "경미"), "note": g["note"]} for (c, s_), g in issues],
        "cols": [f'{p["persona"]["age"]}세 {p["persona"]["job_group"]}' for p in evals],
        "rows": [{"name": NAMES[i], "labels": [p["eval"]["criteria"][k]["label"] for p in evals]}
                 for i, k in enumerate(EVAL_KEYS)]})
    return PAGE.format(
        title="Plani 회원가입 흐름 · 탐색 결과", n=n, model=e(run["model"]), turns=run["max_turns"], seen=seen_screens,
        part1=css_part1, part2=css_part2,
        scope=f"""<li>확인한 화면 <b>{seen_screens}개</b> / 샘플 5화면. 인증 · 가입 완료 화면은 보지 못했습니다.</li>
        <li>실행 오류 <b>{out['오류']}명</b>: 필수칸을 채우고 '인증하기'를 눌렀지만 폼 제출이 막혀 이동하지 못하고 시간 초과로 멈췄습니다. 기록이 불완전해 이탈로 세지 않았습니다.</li>
        <li>목표 도달 {out['도달']}명은 에이전트 성능이 아니라 샘플의 한계입니다. 이 샘플은 폼 제출로 화면을 넘기는데, 실행 환경이 폼 제출을 막아 3번째 화면을 넘을 수 없습니다.</li>
        <li>체류 시간 · 시선 · 감정 · 만족도 점수는 만들지 않습니다.</li>""")


PAGE = """<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · PersonaLab 리포트 예시</title>
<style>
:root{{--g:#2F5D46;--g2:#E6EFEA;--ink:#1d2b24;--mute:#66726c;--line:#e3e8e5;--bg:#f3f5f4;--red:#C0392B;--amber:#E0A21B;--gray:#9aa5a0}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:'Pretendard','Noto Sans KR','Malgun Gothic',system-ui,sans-serif;line-height:1.5}}
.wrap{{max-width:1040px;margin:0 auto;padding:36px 20px 56px}}
.eyebrow{{color:var(--g);font-weight:700;font-size:13px;letter-spacing:.04em}}
h1{{margin:6px 0 14px;font-size:30px;letter-spacing:-.02em}}
.chips{{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:14px}}.chip{{background:#fff;border:1px solid var(--line);border-radius:999px;padding:5px 12px;font-size:13px;color:var(--mute)}}
.banner{{background:#FFF6DD;border:1px solid #F0DDA0;color:#6b5314;border-radius:12px;padding:10px 14px;font-size:14px;margin-bottom:22px}}
.grid2{{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-bottom:18px;align-items:start}}
.card{{background:#fff;border-radius:18px;padding:22px 22px 18px;box-shadow:0 1px 2px rgba(20,40,30,.05),0 8px 24px rgba(20,40,30,.05)}}
h2{{margin:0 0 14px;font-size:18px;display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}}h2 small{{font-size:12.5px;color:var(--mute);font-weight:500}}
h3{{margin:18px 0 8px;font-size:14.5px}}h3 small{{color:var(--mute);font-weight:500;font-size:12px}}
.dot{{width:10px;height:10px;border-radius:50%;display:inline-block;align-self:center}}.dot.g{{background:var(--g)}}.dot.a{{background:var(--amber)}}
.tiles{{display:grid;grid-template-columns:repeat(5,1fr);gap:8px}}
.tile{{border-radius:12px;padding:10px 8px;background:var(--bg);text-align:center}}.tile .num{{font-size:26px;font-weight:800;line-height:1.1}}.tile .lab{{font-size:12.5px;font-weight:700;margin-top:2px}}.tile .sub{{font-size:11px;color:var(--mute);margin-top:2px;line-height:1.3}}
.t-ok .num{{color:var(--g)}}.t-drop .num{{color:var(--red)}}.t-sys .num{{color:var(--amber)}}.t-err .num{{color:var(--gray)}}
.bar{{display:flex;height:12px;border-radius:999px;overflow:hidden;margin:14px 0 14px;background:var(--bg);gap:2px}}
.seg.s-ok{{background:var(--g)}}.seg.s-drop{{background:var(--red)}}.seg.s-sys{{background:var(--amber)}}.seg.s-err{{background:var(--gray)}}
.metrics{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}.m{{background:var(--g2);border-radius:12px;padding:10px 12px;display:flex;flex-direction:column}}.m b{{font-size:13px;color:var(--g)}}.m span{{font-size:19px;font-weight:800}}.m em{{display:block;font-style:normal;font-size:11px;color:var(--mute);font-weight:500}}
.note{{font-size:12.5px;color:var(--mute);margin:12px 0 0}}
.flow{{display:flex;flex-direction:column;gap:10px}}.step{{display:flex;gap:10px}}.step-n{{width:26px;height:26px;border-radius:50%;background:var(--g);color:#fff;font-size:13px;font-weight:700;display:grid;place-items:center;flex:none;margin-top:1px}}
.step-b{{flex:1}}.step-t{{font-weight:700;font-size:14.5px}}.step-bar{{height:8px;background:var(--bg);border-radius:99px;margin:5px 0;overflow:hidden}}.step-bar span{{display:block;height:100%;background:var(--g);border-radius:99px}}
.step-s{{font-size:12.5px;color:var(--mute)}}.step-s b{{color:var(--ink)}}
.step.ghost{{opacity:.75}}.step.ghost .step-n{{background:#cfd6d2}}.step.ghost .step-t{{color:var(--mute)}}
.pill{{font-style:normal;font-size:11.5px;font-weight:700;border-radius:99px;padding:1px 8px;margin-left:2px}}.p-drop{{background:#fbe4e1;color:var(--red)}}.p-sys{{background:#fdf0cf;color:#8a6410}}.p-err{{background:#e9edeb;color:#5a6761}}
.codes{{display:flex;flex-wrap:wrap;gap:6px}}.code{{font-size:11.5px;font-weight:600;border:1px dashed #cfd6d2;color:var(--gray);border-radius:8px;padding:3px 8px}}.code.on{{border:1px solid var(--red);background:#fbe4e1;color:var(--red)}}.code b{{margin-left:2px}}
.issues{{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:10px}}.issue{{border:1px solid var(--line);border-radius:12px;padding:10px 12px}}
.i-h{{display:flex;flex-wrap:wrap;align-items:center;gap:6px}}.crit{{background:var(--g2);color:var(--g);font-weight:700;font-size:12.5px;border-radius:8px;padding:2px 8px}}.crit.out{{background:#eceff0;color:#5a6761}}
.sev{{font-size:11.5px;font-weight:700;border-radius:99px;padding:1px 8px}}.sev-moderate{{background:#fdf0cf;color:#8a6410}}.sev-blocking{{background:#fbe4e1;color:var(--red)}}.sev-minor{{background:#eceff0;color:#5a6761}}
.i-m{{margin-left:auto;font-size:12px;color:var(--mute)}}.i-n{{font-size:13px;margin-top:5px;color:#33423b}}
.tag-exp{{display:inline-block;background:#FFF1CC;color:#6b5314;font-size:12px;font-weight:700;border-radius:99px;padding:2px 10px;margin:-4px 0 10px}}
.hm{{width:100%;border-collapse:separate;border-spacing:0 5px}}.hm th{{font-weight:600;font-size:11.5px;color:var(--mute);text-align:center;vertical-align:bottom;padding:0 2px}}.hm th.rn{{text-align:left;font-size:13px;color:var(--ink);font-weight:600;padding-right:6px;white-space:nowrap}}
.pc{{line-height:1.25}}.hm td{{text-align:center;padding:0 2px}}.hm td span{{display:block;border-radius:8px;padding:5px 0;font-size:12.5px;font-weight:700}}
.lab-good{{background:#d8ecdf;color:#1f5a38}}.lab-mid{{background:#fdf0cf;color:#8a6410}}.lab-bad{{background:#fbe4e1;color:var(--red)}}.lab-na{{background:#eceff0;color:#7a8680}}
.scope{{background:#fff;border-radius:18px;padding:18px 22px;box-shadow:0 1px 2px rgba(20,40,30,.05),0 8px 24px rgba(20,40,30,.05)}}.scope h2{{margin-bottom:8px}}.scope ul{{margin:0;padding-left:18px;font-size:13.5px;color:#33423b}}.scope li{{margin:3px 0}}
.foot{{margin-top:16px;font-size:12px;color:var(--mute)}}
@media(max-width:820px){{.grid2{{grid-template-columns:1fr}}.tiles{{grid-template-columns:repeat(3,1fr)}}}}
@media print{{body{{background:#fff}}.card,.scope{{box-shadow:none;border:1px solid var(--line)}}}}
</style></head><body><div class="wrap">
<div class="eyebrow">PersonaLab · 리포트 예시</div>
<h1>{title}</h1>
<div class="chips"><span class="chip">AI 페르소나 {n}명</span><span class="chip">{model}</span><span class="chip">최대 {turns}턴</span><span class="chip">확인한 화면 {seen}개 / 5개</span></div>
<div class="banner">AI 페르소나의 응답(Synthetic User Response)입니다. 실제 사용자 결과가 아니며, 작은 규모의 예시입니다.</div>
{part1}
{part2}
<section class="scope"><h2><span class="dot g"></span>해석 범위</h2><ul>{scope}</ul></section>
<div class="foot">근거: data/ux_eval/outputs (explore_logs · evaluate_logs 실행 기록). 숫자는 기록에서 센 값이며 지어낸 값이 없습니다.</div>
</div></body></html>"""


if __name__ == "__main__":
    ex, ev, out = (Path(a) for a in sys.argv[1:4])
    people, run, evals = load(ex, ev)
    # 평가 행의 사람 표기를 위해 탐색 기록의 persona 정보를 쓴다
    out.write_text(build(people, run, evals), encoding="utf-8")
    out.with_name(out.stem + "_data.json").write_text(json.dumps(DATA, ensure_ascii=False, indent=1), encoding="utf-8")
    print("written", out)
