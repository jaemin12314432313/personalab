import glob, json, re, html, os, sys
import pandas as pd

OUT = "frontend/public/concepts/persona-ppt"
os.makedirs(OUT, exist_ok=True)
E = html.escape
PANEL_LABEL = {"univ": "20대 대학생", "30s_office": "30대 사무·관리", "40s_all": "40대 전체", "60plus": "60세 이상"}
ORDER = ["univ", "30s_office", "40s_all", "60plus"]

frames, reports = [], {}
for k in ORDER:
    df = pd.read_csv(f"data/persona_engine/outputs/panel_{k}_n100_seed42.csv", encoding="utf-8-sig")
    df["panel"] = k
    frames.append(df)
    reports[k] = json.load(open(f"data/persona_engine/outputs/panel_{k}_n100_seed42_report.json", encoding="utf-8"))
al = pd.concat(frames, ignore_index=True)
al["pc"] = al.privacy_concern.round().astype(int)

RULES = {
    "privacy": {5: "이유 설명 없이 휴대폰 번호·주소 같은 민감한 항목을 요구하면 크게 불안해하며 그만둔다.",
                4: "휴대폰 번호·주소 같은 민감한 항목을 요구하면 망설이고, 이유가 보이면 계속한다.",
                3: "민감한 항목도 이유가 설명되면 크게 신경 쓰지 않고 입력한다.", 2: "민감한 항목도 이유가 설명되면 크게 신경 쓰지 않고 입력한다.",
                1: "민감한 항목도 이유가 설명되면 크게 신경 쓰지 않고 입력한다."},
    "le": {"낮음": "처음 보는 화면에서 무엇을 눌러야 할지 안내가 없으면 두세 번 헤매다 그만둔다.",
           "중간": "처음 보는 화면은 안내가 있으면 따라 하고, 없으면 한두 번 더 눌러 본다.",
           "높음": "처음 보는 화면도 안내 없이 스스로 눌러 보며 익힌다."},
    "help": {"낮음": "막혀도 도움말이나 문의가 보이지 않으면 오래 붙잡지 않고 그만둔다.",
             "중간": "막히면 도움말을 찾아보거나 한두 번 더 시도한다.", "높음": "막히면 도움말이나 주변에 물어보며 계속한다."},
    "ic": {"높음": "출처가 없는 광고성 문구나 과장된 약속은 믿지 않고 다른 곳에서 확인하려 한다.",
           "중간": "안내 문구는 믿고 따르되 결제·개인정보 같은 중요한 내용은 한 번 더 확인한다.", "낮음": "일반 안내 문구는 그대로 믿고 진행한다."},
    "ds": {"낮음": "인증·설치·설정 같은 단계가 나오면 혼자 하기 어렵다고 느끼고 멈춘다.",
           "중간": "설정이나 인증이 나오면 천천히 따라 하며 한 번 더 확인한다."},
    "ot": {"낮음": "입력·결제·예약 단계가 길어지면 부담을 느끼고 그만둘 수 있다.", "중간": "처음 보는 절차는 천천히 확인한다.",
           "높음": "익숙한 결제·예약 절차는 빠르게 넘긴다."},
}


def rules_for(r):
    out = [RULES["privacy"][int(r["pc"])], RULES["le"][r["le_grade"]], RULES["help"][r["help_grade"]],
           RULES["ic"][r["ic_grade"]], RULES["ot"][r["ot_grade"]]]
    if r["ds_level"] in RULES["ds"]:
        out.append(RULES["ds"][r["ds_level"]])
    return out


sys.path.insert(0, "data/persona_engine")
from src.cards import (ALL_BEHAVIOR, APP_PREFIX, AI_S, HELP_S, INFO_S, LEARN_S, NOVELTY_S, SKILL_S, TX_S, app_sentence,
                       learn_line, privacy_line, privacy_sentence, tx_line)

BEH = ALL_BEHAVIOR


def split_card(t):
    from src.cards import RULE_HEADER
    L = t.split("\n")
    if RULE_HEADER in L:                       # v0.4: 행동 규칙 블록은 따로 보여 주므로 서술·행동 문장에서 뗀다
        L = L[:L.index(RULE_HEADER)]
    head = [L[0]] + [x for x in L[1:3] if x.startswith("전공 계열은")]
    rest = L[len(head):]
    beh = [x for x in rest if x in BEH or x.startswith(APP_PREFIX)]
    story = [x for x in rest if x not in beh]
    return head, story, beh


def mask(t):
    return re.sub(r"([가-힣])[가-힣]{2}( 씨)", r"\1○○\2", t)


CSS = """
:root{--bg:#f6f7f9;--panel:#fff;--ink:#1c2024;--muted:#60656c;--line:#e3e5e8;--accent:#3b5bdb;--accent-soft:#e7ecff;
--low:#2f9e44;--low-soft:#e6f6ea;--mid:#b7791f;--mid-soft:#fdf3e1;--high:#d6336c;--high-soft:#fde8ef;--warn:#c92a2a;--warn-soft:#fff0f0;--story:#f1f3f5;
--data:#2f6fed;--data-soft:#e8f0ff;--syn:#7048e8;--syn-soft:#f1ebff;--hyp:#5f6b7a;--hyp-soft:#eef1f4}
*{box-sizing:border-box;margin:0}body{background:var(--bg);color:var(--ink);font:14px/1.6 "Pretendard Variable",Pretendard,"IBM Plex Sans KR","Malgun Gothic",system-ui,sans-serif;padding:32px 0 80px}
.wrap{width:1280px;margin:0 auto;display:flex;flex-direction:column;gap:28px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:34px 40px}
.kick{color:var(--accent);font-weight:700;font-size:13px;letter-spacing:.02em}.panel h2{font-size:28px;letter-spacing:-.03em;margin:4px 0 6px}.lead{color:var(--muted);margin-bottom:22px;max-width:900px}
.row{display:flex;gap:16px}.col{flex:1;display:flex;flex-direction:column;gap:12px}
.tile{background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:14px 16px}.tile b{display:block;font-size:26px;letter-spacing:-.03em}.tile span{color:var(--muted);font-size:12px}
.tile.ok b{color:var(--low)}.tile.warn b{color:var(--warn)}
.chip{font-size:12px;padding:2px 9px;border-radius:999px;background:var(--story);color:var(--muted);white-space:nowrap}
.chip.낮음{background:var(--low-soft);color:var(--low)}.chip.중간{background:var(--mid-soft);color:var(--mid)}.chip.높음{background:var(--high-soft);color:var(--high)}.chip.충분{background:var(--low-soft);color:var(--low)}
.chip.data{background:var(--data-soft);color:var(--data)}.chip.syn{background:var(--syn-soft);color:var(--syn)}.chip.hyp{background:var(--hyp-soft);color:var(--hyp)}
.src{border-radius:14px;padding:20px 22px;border:1.5px solid}.src h3{font-size:18px;margin-bottom:2px}.src .big{font-size:34px;font-weight:800;letter-spacing:-.04em}
.src.a{border-color:var(--syn);background:var(--syn-soft)}.src.b{border-color:var(--data);background:var(--data-soft)}
ul.t{padding-left:18px;color:var(--muted);font-size:13px}ul.t li{margin:2px 0}
table{border-collapse:collapse;width:100%;font-size:13px}th{text-align:left;color:var(--muted);font-weight:600;padding:8px 10px;border-bottom:1.5px solid var(--line);background:var(--bg)}td{padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:top}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px;display:flex;flex-direction:column;gap:10px}
.top{display:flex;justify-content:space-between;align-items:baseline}.pid{font-weight:700;color:var(--accent)}.meta{color:var(--muted);font-size:12px}.who{font-weight:600;font-size:15px}
.chips{display:flex;flex-wrap:wrap;gap:5px}.lab{font-size:11px;font-weight:700;color:var(--muted);margin-top:2px;display:flex;gap:6px;align-items:center}
.story{background:var(--syn-soft);border-radius:8px;padding:9px 11px;font-size:12.5px;color:#443a63;display:flex;flex-direction:column;gap:6px}
.beh{border-left:3px solid var(--data);padding:2px 0 2px 10px;display:flex;flex-direction:column;gap:5px;font-size:13px}
.hypb{border:1.5px dashed var(--hyp);background:var(--hyp-soft);border-radius:8px;padding:9px 11px;display:flex;flex-direction:column;gap:5px;font-size:13px}
.foot{color:var(--muted);font-size:11.5px;border-top:1px dashed var(--line);padding-top:7px}
.legend{display:flex;gap:14px;font-size:12px;margin:6px 0 14px;flex-wrap:wrap}.legend i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.step{flex:1;background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:14px 16px}.step .n{color:var(--accent);font-weight:800;font-size:12px}.step b{display:block;font-size:16px;margin:2px 0}.step span{color:var(--muted);font-size:12.5px}
.arrow{align-self:center;color:var(--muted);font-size:20px}
.bar{height:22px;border-radius:6px;display:flex;overflow:hidden;background:var(--story)}.bar i{display:block;height:100%}
.foot2{margin-top:14px;color:var(--muted);font-size:12.5px}
.note{background:var(--warn-soft);border:1px solid #f3c7c7;color:#7a2020;border-radius:10px;padding:10px 14px;font-size:13px}
.stamp{position:fixed;right:14px;bottom:10px;font-size:11px;background:#fffc;border:1px solid var(--line);border-radius:99px;padding:3px 12px;color:var(--muted)}
"""


def page(title, body):
    return ('<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=1320">'
            f'<title>{title}</title><link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">'
            f'<style>{CSS}</style></head><body><div class="wrap">{body}</div>'
            '<div class="stamp">PersonaLab 페르소나 엔진 · 점수 v0.3.3 · 합성 인물(실제 사람 아님)</div></body></html>')


def card_html(r, with_rules=True):
    head, story, beh = split_card(r["card_text"])
    chips = [("학습 용이성", r["le_grade"]), ("온라인 거래", r["ot_grade"]), ("정보 검증", r["ic_grade"]),
             ("도움 가용성", r["help_grade"]), ("디지털 활용", r["ds_level"]), ("새것 선호", r["ns_grade"])]
    ch = "".join(f'<span class="chip {g}">{E(n)} {E(g)}</span>' for n, g in chips)
    ch += f'<span class="chip">개인정보 우려 {int(r["pc"])}/5</span><span class="chip">생성형 AI {E(str(r["ai_familiarity"]))}</span>'
    rules = "".join(f"<div>• {E(x)}</div>" for x in rules_for(r))
    hyp = ""
    if with_rules:
        hyp = ('<div class="lab"><span class="chip hyp">설계 가설 · 행동 규칙</span></div>'
               f'<div class="hypb">{rules}</div>')
    story_html = "".join(f"<div>{E(mask(x))}</div>" for x in story)
    beh_html = "".join(f"<div>{E(x)}</div>" for x in beh)
    return (f'<div class="card"><div class="top"><span class="pid">{E(r["persona_id"])} · {PANEL_LABEL[r["panel"]]}</span>'
            f'<span class="meta">{int(r["age"])}세 · {E(r["job_group"])}</span></div>'
            f'<div class="who">{E(mask(head[0]))}</div><div class="chips">{ch}</div>'
            '<div class="lab"><span class="chip syn">합성 서술</span> NVIDIA Nemotron-Personas-Korea</div>'
            f'<div class="story">{story_html}</div>'
            '<div class="lab"><span class="chip data">데이터 근거</span> 한국미디어패널조사 2024</div>'
            f'<div class="beh">{beh_html}</div>{hyp}'
            f'<div class="foot">핫덱 매칭 level {int(r["match_level"])} · 후보 {int(r["pool_size"])}명 · 원본 응답자 ID는 내부 보관</div></div>')


picks = []
for k in ORDER:
    g = al[al.panel == k]
    cand = g[(g.le_grade == "낮음") & (g.pc >= 4)]
    if k == "univ":
        cand = g[g.persona_id == "P003"]
    picks.append((cand if len(cand) else g).iloc[0])

cards_body = ('<section class="panel"><div class="kick">페르소나 카드</div><h2>카드 한 장 = 사람 한 명</h2>'
              '<p class="lead">같은 구조의 카드를 패널마다 100장 만듭니다. 색은 정보의 출처를 뜻합니다. 보라색은 NVIDIA가 만든 합성 서술, 파란색은 실제 조사 응답, 주황 점선은 우리가 정한 설계 가설입니다. 이름은 가렸습니다.</p>'
              '<div class="legend"><span><i style="background:var(--syn)"></i>합성 서술(NVIDIA)</span><span><i style="background:var(--data)"></i>데이터 근거(미디어패널)</span><span><i style="background:var(--hyp)"></i>설계 가설(행동 규칙)</span></div>'
              f'<div style="display:grid;grid-template-columns:repeat(2,1fr);gap:16px">{"".join(card_html(r) for r in picks)}</div></section>')
open(f"{OUT}/cards.html", "w", encoding="utf-8").write(page("페르소나 카드 4종", cards_body))

n_total = len(al)
n_don = al.donor_pid.nunique()
mc = al.match_level.value_counts().sort_index().to_dict()


def chev(n, t, d, key):
    return (f'<div class="step"><div class="n">{n}</div><b>{t}</b><span>{d}</span>'
            f'<div style="margin-top:8px;font-weight:700;color:var(--accent)">{key}</div></div>')


ARR = '<div class="arrow">→</div>'
s0 = ('<section class="panel"><div class="kick">페르소나 엔진</div><h2>두 개의 실제 자료를 짝지어 사람 한 명을 만든다</h2>'
      '<p class="lead">모델 학습은 없습니다. 표본 추출, 실제 응답자 값 복사(핫덱 매칭), 문장 변환만 합니다. 시드를 고정해 같은 입력은 같은 결과를 냅니다.</p>'
      f'<div class="row">{chev("1","사용 데이터","NVIDIA 100만 명 + 미디어패널 8,693명","두 자료")}{ARR}{chev("2","데이터 처리","타깃 조건 → 칸별 할당 → 매칭","400명")}{ARR}'
      f'{chev("3","특성 점수화","약 51문항을 9개 특성으로","v0.3")}{ARR}{chev("4","카드 생성","서술 + 행동 문장 + 앱 습관","카드 400장")}{ARR}{chev("5","품질 검증","중복·분포·매칭·재사용 자동 점검","__DIST__")}</div></section>')

s1 = ('<section class="panel"><div class="kick">1 · 사용 데이터</div><h2>누구인가 + 화면을 어떻게 쓰는가</h2>'
      '<p class="lead">한 자료는 사람의 모습을, 다른 자료는 실제 사람이 디지털 서비스를 쓰는 방식을 줍니다. 두 자료를 조건이 같은 사람끼리 짝지어 카드 한 장을 만듭니다.</p>'
      '<div class="row"><div class="src a" style="flex:1"><div class="chip syn" style="display:inline-block">합성 데이터</div><h3 style="margin-top:6px">NVIDIA Nemotron-Personas-Korea</h3><div class="big">1,000,000명</div>'
      '<ul class="t"><li>역할: <b>누구인가</b></li><li>쓰는 칸: 나이·성별·직업·지역·성격과 취미 서술</li><li>한국 통계 분포에 맞춰 만든 가상 인물 (실제 사람 아님)</li><li>라이선스 CC BY 4.0</li></ul></div>'
      '<div style="align-self:center;text-align:center;color:var(--muted);font-size:12.5px;width:150px"><div style="font-size:28px;color:var(--accent)">⇄</div><b style="color:var(--ink)">핫덱 매칭</b><br>조건이 같은 실제 응답자 1명의 값을 통째로 복사</div>'
      '<div class="src b" style="flex:1"><div class="chip data" style="display:inline-block">실제 조사</div><h3 style="margin-top:6px">한국미디어패널조사 2024 (개인)</h3><div class="big">8,693명</div>'
      '<ul class="t"><li>역할: <b>화면을 어떻게 쓰는가</b></li><li>성인(만 19세 이상) 8,266명 사용</li><li>약 51문항: 기술 수용도·개인정보 우려·정보 검증·온라인 거래·스마트기기 활용·앱 이용</li><li>출처: 정보통신정책연구원</li></ul></div></div>'
      '<div class="row" style="margin-top:16px"><div class="tile" style="flex:1"><b style="font-size:18px">쓰지 않은 것</b><span>소득·구독 금액·가격 민감도·OTT 결제 방식은 계산·저장만 하고 카드에는 넣지 않았습니다 (제품이 가격을 묻지 않음)</span></div>'
      '<div class="tile" style="flex:1"><b style="font-size:18px">2025년 자료 제외</b><span>필요한 변수(기술 수용도, 만 나이)가 2024년 조사에만 있습니다</span></div>'
      '<div class="tile" style="flex:1"><b style="font-size:18px">이 자료에 없는 것</b><span>막혔을 때 포기하는 행동 문항은 이 조사에 없습니다 → 포기 기준은 설계 가설</span></div></div></section>')

rows = ""
SEGCOL = ["#3b5bdb", "#74c0fc", "#ffc078", "#ff8787"]
for k in ORDER:
    r = reports[k]
    c = r["checks"]
    m = {int(a): b for a, b in c["match_level"]["counts"].items()}
    tot = sum(m.values())
    seg = "".join(f'<i style="width:{100*m.get(lv, 0)/tot:.1f}%;background:{SEGCOL[lv-1]}"></i>' for lv in (1, 2, 3, 4))
    rows += (f'<tr><td><b>{PANEL_LABEL[k]}</b></td><td>{r["report"]["donor_n"]:,}</td><td>{r["report"]["nvidia_pool_n"]:,}</td><td>100</td>'
             f'<td style="width:230px"><div class="bar">{seg}</div></td><td>{c["donor_reuse"]["donors_used"]}</td></tr>')

s2 = ('<section class="panel"><div class="kick">2 · 데이터 처리</div><h2>조건에 맞는 사람을 비율대로 뽑아 실제 응답자와 짝짓는다</h2>'
      '<p class="lead">타깃 조건(예: 19~29세 대학생)을 정하면 칸별 인원을 실제 응답 비율로 나눕니다. 각 칸에서 NVIDIA 후보를 무작위로 뽑고, 같은 조건의 실제 응답자 1명의 값을 붙입니다.</p>'
      f'<div class="row" style="margin-bottom:18px">{chev("①","응답자 8,693","미디어패널 개인 전체","")}{ARR}{chev("②","성인 8,266","만 19세 이상만","")}{ARR}'
      f'{chev("③","타깃 부분집합","예: 19~29세·학생·대졸 375명","")}{ARR}{chev("④","칸별 할당량","성별 × 연령대 × 직업군 × 학력, 응답 비율대로","")}{ARR}'
      f'{chev("⑤","NVIDIA 후보 추출","같은 타깃의 후보에서 칸별 무작위","시드 고정")}{ARR}{chev("⑥","핫덱 매칭","6개 조건이 같은 응답자 1명의 값 복사","100명")}</div>'
      '<table><thead><tr><th>패널</th><th>실제 응답자(donor)</th><th>NVIDIA 후보 풀</th><th>생성 인원</th><th>매칭 수준 비율</th><th>사용한 donor</th></tr></thead>'
      f'<tbody>{rows}</tbody></table>'
      '<div class="legend" style="margin-top:12px"><span><i style="background:#3b5bdb"></i>1단계(6개 조건 모두 일치)</span><span><i style="background:#74c0fc"></i>2단계</span><span><i style="background:#ffc078"></i>3단계</span><span><i style="background:#ff8787"></i>4단계(조건을 가장 많이 푼 것)</span></div>'
      f'<div class="foot2">같은 응답자는 한 패널에서 최대 2번까지만 재사용합니다(분포가 한 사람에게 쏠리는 것을 막기 위해). 전체 400명에 쓴 고유 응답자는 {n_don}명입니다.</div></section>')

TRAITS = [
    ("학습 용이성", "2문항 평균", "낮음·중간·높음 (패널 안 상대)", "0.88", "낯선 화면에 적응하는 속도", "카드"),
    ("정보 검증 성향", "5문항 평균", "낮음·중간·높음 (패널 안 상대)", "0.95", "출처·광고성 문구 판단", "카드"),
    ("온라인 거래 익숙함", "5개 요소 가중합 (쇼핑 빈도·간편결제·인터넷은행·예약·모바일금융)", "낮음·중간·높음 (패널 안 상대)", "-", "가입·결제·예약 절차를 넘기는 정도", "카드"),
    ("개인정보 우려", "5문항 평균 반올림", "1~5점", "0.94", "가입·입력 화면에서의 태도", "카드"),
    ("생성형 AI 친숙도", "이용 여부 + 인지 정도", "이용·앎·들어봄·모름", "-", "AI 기능 화면 이해", "카드"),
    ("디지털 활용 능력", "14문항 평균", "절대 기준: 3.0 미만 낮음, 4.0 미만 중간, 그 이상 충분", "-", "설정·설치가 서툰지 (부족할 때만 문장)", "카드(보조)"),
    ("도움 가용성 (v0.3)", "1문항", "낮음·중간·높음 (패널 안 상대)", "1문항이라 해당 없음", "막혔을 때 물어볼 사람", "카드"),
    ("자주 쓰는 앱 (v0.3)", "1~3순위 범주", "앱 범주 이름", "-", "익숙한 화면 방식", "카드"),
    ("새것 선호", "16문항 평균", "높음일 때만 문장", "-", "새 서비스를 먼저 써 보는지", "카드(높음만)"),
    ("가격 민감도·OTT 결제·디지털 수용도", "소득·구독·OTT·앱 구매 가중합 등", "낮음·중간·높음", "-", "(카드에 쓰지 않음)", "저장만"),
]
trs = "".join(
    f'<tr><td><b>{E(a)}</b></td><td>{E(b)}</td><td>{E(c)}</td><td>{E(d)}</td><td>{E(e)}</td>'
    f'<td><span class="chip {"data" if f.startswith("카드") else ""}">{E(f)}</span></td></tr>'
    for a, b, c, d, e, f in TRAITS)
s3 = ('<section class="panel"><div class="kick">3 · 특성 점수화</div><h2>설문 문항을 화면 행동과 가까운 특성으로 묶는다</h2>'
      '<p class="lead">v0.2부터 가격이 아니라 화면 행동에 가까운 특성을 씁니다. v0.3에서 도움 가용성과 자주 쓰는 앱을 더했습니다. 등급은 <b>그 패널 안에서의 상대 위치</b>라서 패널끼리 절대 수준을 비교하면 안 됩니다.</p>'
      '<table><thead><tr><th>특성</th><th>계산</th><th>등급</th><th>문항 신뢰도(α)</th><th>화면에서 드러날 행동</th><th>카드 반영</th></tr></thead>'
      f'<tbody>{trs}</tbody></table>'
      '<div class="foot2">버전 이력 — v0.1: 가격 민감도 중심 · v0.2: 화면 행동 특성으로 교체, 개인정보 우려 5문항화 · v0.3: 도움 가용성·자주 쓰는 앱 추가, 근거 없는 "바로 멈춘다" 문장 정정, 동네 배경 서술 제거</div></section>')

r0 = picks[0]
s4 = ('<section class="panel"><div class="kick">4 · 페르소나 카드 생성</div><h2>카드는 세 가지 출처의 문장으로 만든다</h2>'
      '<p class="lead">프로필과 서술은 NVIDIA, 행동 문장은 미디어패널 응답, 화면에서의 행동 규칙은 우리가 정한 설계 가설입니다. 금액·비율 숫자가 든 문장과 건강 서술은 카드에 넣지 않습니다. 숫자가 있으면 AI의 응답이 그 숫자로 쏠립니다.</p>'
      f'<div class="row"><div style="flex:1.15">{card_html(r0)}</div><div class="col" style="flex:.85">'
      f'<div class="tile"><b>평균 {int(al.card_text.str.len().mean())}자</b><span>카드 길이 (최소 {al.card_text.str.len().min()}자 ~ 최대 {al.card_text.str.len().max()}자). 행동 문장이 약 56%, 서술이 36%</span></div>'
      '<div class="tile"><b>400장 모두 서로 다름</b><span>같은 카드가 없습니다 (중복 0)</span></div>'
      '<div class="tile"><b>이름은 합성</b><span>NVIDIA가 만든 가상 인물이며 실제 사람이 아닙니다. 화면에 보일 때는 이름을 가립니다</span></div>'
      '<div class="note"><b>꼭 구분해서 쓸 것</b><br>파란색(데이터 근거)과 주황 점선(설계 가설)을 섞어 "데이터로 검증된 행동 규칙"이라고 쓰면 안 됩니다. 이 조사에는 막혔을 때 포기하는 행동 문항이 없습니다.</div></div></div></section>')

vars_ = ["le_grade", "ic_grade", "ot_grade", "privacy_concern", "ai_familiarity", "help_grade"]
vname = {"le_grade": "학습 용이성", "ic_grade": "정보 검증", "ot_grade": "온라인 거래", "privacy_concern": "개인정보 우려",
         "ai_familiarity": "AI 친숙도", "help_grade": "도움 가용성"}
hm = ""
ok_n = tot_n = 0
for k in ORDER:
    d = reports[k]["checks"]["dist"]
    cells = ""
    for v in vars_:
        p = d[v]["p"]
        ok = d[v]["ok"]
        tot_n += 1
        ok_n += bool(ok)
        bg, fg, fw = ("#e6f6ea", "#1f6f35", "500") if ok else ("#ffe3e3", "#a61e1e", "800")
        cells += f'<td style="text-align:center;background:{bg};color:{fg};font-weight:{fw}">{p:.2f}</td>'
    hm += f"<tr><td><b>{PANEL_LABEL[k]}</b></td>{cells}</tr>"
share3 = sum(v for a, v in mc.items() if int(a) >= 3) / n_total * 100
heads = "".join(f"<th style='text-align:center'>{vname[v]}</th>" for v in vars_)
s5 = ('<section class="panel"><div class="kick">5 · 품질 검증</div><h2>만든 카드를 자동으로 점검하고, 안 맞는 것은 숨기지 않는다</h2>'
      '<p class="lead">패널을 만들 때마다 인원 배분, 분포 일치, 카드 중복, 카드 속 숫자, 매칭 수준, 응답자 재사용을 자동으로 확인합니다. 분포가 맞지 않으면 시드를 바꿔 덮지 않고 "확인 필요"로 기록합니다.</p>'
      '<div class="row" style="margin-bottom:18px"><div class="tile ok" style="flex:1"><b>400 / 400</b><span>서로 다른 카드 (중복 0)</span></div>'
      '<div class="tile ok" style="flex:1"><b>4 / 4</b><span>패널 할당량 일치 (부족분 0)</span></div>'
      f'<div class="tile warn" style="flex:1"><b>{ok_n} / {tot_n}</b><span>분포 점검 통과 (40대 2건 확인 필요)</span></div>'
      f'<div class="tile ok" style="flex:1"><b>{mc.get(1, 0)/n_total*100:.0f}%</b><span>매칭 1단계 (3단계 이상 {share3:.2f}%)</span></div>'
      '<div class="tile ok" style="flex:1"><b>최대 2회</b><span>응답자 재사용 상한 (초과 0)</span></div>'
      '<div class="tile ok" style="flex:1"><b>0</b><span>카드 속 숫자 오류</span></div></div>'
      '<div style="font-size:13px;font-weight:700;margin-bottom:6px">분포 일치 검정 p값 (p &lt; 0.05는 확인 필요, 100명 표본이라 우연일 수 있음)</div>'
      f'<table><thead><tr><th>패널</th>{heads}</tr></thead><tbody>{hm}</tbody></table>'
      '<div class="foot2">남은 한계 — 이 점검은 "카드가 원자료의 분포와 맞는가"이지 "AI가 그 카드대로 행동하는가"가 아닙니다. 후자는 별도 효과 실험으로 봅니다(다음 장).</div></section>')

bars = [("카드 없음 (기준선)", 0, 6, "var(--muted)", ""),
        ("v0.2 카드 · 추상적 행동 문장", 0, 12, "var(--muted)", ""),
        ("v0.3 카드 · 추상적 행동 문장", 0, 12, "var(--muted)", ""),
        ("양성 대조 · 중립 카드 + 구체적 지시 1줄", 6, 6, "var(--hyp)", "지시 이행 확인"),
        ("규칙 카드 A · 강한 표현 · 문장 교체", 9, 18, "var(--hyp)", "p = 0.0005"),
        ("규칙 카드 B · 강한 표현 · 문장 유지 (엔진 형태)", 5, 18, "var(--hyp)", "p = 0.023"),
        ("규칙 카드 C · 완화 표현 · 문장 유지", 3, 18, "var(--hyp)", "p = 0.114 (유의 아님)"),
        ("마찰 작음 페르소나 (A·B·C 각각)", 0, 18, "var(--muted)", "세 조건 모두 0")]
bs = ""
for name, a, n, col, note in bars:
    bs += (f'<div style="display:flex;align-items:center;gap:12px;margin:7px 0"><div style="width:360px;font-size:13px">{name}</div>'
           f'<div style="flex:1;background:var(--story);height:24px;border-radius:6px;overflow:hidden"><div style="width:{100*a/n:.1f}%;height:100%;background:{col}"></div></div>'
           f'<div style="width:100px;font-size:13px;font-weight:700">{a}/{n} ({100*a/n:.0f}%)</div><div style="width:150px;font-size:12px;color:var(--muted)">{note}</div></div>')
s6 = ('<section class="panel"><div class="kick">행동 검증 · 7차례 통제 실험</div><h2>카드 문장이 AI의 탐색 행동을 바꾼다</h2>'
      '<p class="lead">일부러 문제를 넣은 회원가입 샘플에서, 마찰이 큰 페르소나와 작은 페르소나가 다르게 행동하는지 막대는 <b>포기한 비율</b>입니다. 추상적인 문장으로는 아무도 포기하지 않았고, 화면 상황을 정해 준 규칙 문장에서만 마찰 큰 페르소나가 포기했습니다. 이것은 <b>카드 문장이 AI의 행동을 바꾼다(지시 이행)</b>는 뜻이며, 규칙이 실제 사람의 행동을 반영한다는 증거는 아닙니다.</p>'
      f'{bs}<div class="row" style="margin-top:16px"><div class="tile" style="flex:1"><b>5/18 대 0/18</b><span>엔진 형태(데이터 문장 유지 + 강한 규칙), 피셔 단측 p = 0.023</span></div>'
      '<div class="tile" style="flex:1"><b>새 12명에서 재현</b><span>처음 6명과 겹치지 않는 페르소나로 같은 방향 확인</span></div>'
      '<div class="note" style="flex:2"><b>한계</b> 규칙은 우리가 정한 가설이라 결과가 순환적 · 사이트 1개 · 표현을 완화하면 효과가 줄어듦(3/18) · 이탈 이유가 규칙과 완전히 일치하지는 않음 · 실제 사람과 비교하지 않음</div></div></section>')

EV = [
    ("개인정보 우려 5", "이유 설명 없이 휴대폰 번호·주소를 요구하면 가입을 그만둔다", "✗", "혼재",
     "우려는 의도에만 영향, 실제 행동엔 유의하지 않다는 메타분석(Yu 2020, 104개 연구)과 우리 데이터(계정 공개 설정 차이 없음)가 반대 신호. 단 화면 상황의 위험은 행동을 낮춤. 업계: 신용카드 불신 19%, 계정 생성 거부 18~19%(Baymard)"),
    ("학습 용이성 낮음", "안내가 없으면 두세 번 헤매다 그만둔다", "B", "간접",
     "TAM의 지각된 사용 용이성(우리 문항과 의미 같음). 효과 크기 미확인, 도입 의도이지 화면 이탈은 아님"),
    ("도움 가용성 낮음", "도움말이 안 보이면 오래 붙잡지 않고 그만둔다", "B", "간접",
     "UTAUT 촉진 조건이 실제 이용을 예측(Venkatesh 2003). 조직·기술 지원이라 화면 안 도움말과는 다름"),
    ("정보 검증 높음", "출처 없는 광고성 문구는 믿지 않고 다른 곳에서 확인한다", "C", "근거 못 찾음",
     "웹 신뢰도 판단(Fogg)은 있으나 미디어 리터러시와의 직접 근거는 찾지 못함"),
    ("디지털 활용 낮음", "인증·설치·설정 단계에서 혼자 하기 어렵다고 느끼고 멈춘다", "B−", "정성·소표본",
     "노인의 2단계 인증 채택 장벽(Das 2021, 10명 정성). 가입 중 이탈률은 측정하지 않음"),
    ("온라인 거래 낮음", "입력·결제·예약 단계가 길어지면 부담을 느끼고 그만둘 수 있다", "B−", "간접",
     "쇼핑객 17%가 결제 과정이 길고 복잡해 포기(Baymard). 일반 수치라 서툰 사람이 더 그렇다는 근거는 아님"),
]
GC = {"✗": ("#ffe3e3", "#a61e1e"), "B": ("#e8f0ff", "#2f6fed"), "B−": ("#e8f0ff", "#2f6fed"), "C": ("#fff1e6", "#e8590c")}
evr = "".join(
    f'<tr><td><b>{E(a)}</b></td><td>{E(b)}</td><td style="text-align:center"><span class="chip" '
    f'style="background:{GC[g][0]};color:{GC[g][1]};font-weight:800">{g}</span>'
    f'<div style="font-size:11px;color:var(--muted);margin-top:2px">{E(t)}</div></td><td style="color:var(--muted)">{E(c)}</td></tr>'
    for a, b, g, t, c in EV)
s7 = ('<section class="panel"><div class="kick">추가 · 행동 규칙의 근거</div><h2>규칙은 우리가 정했다. 근거는 어디까지 있나</h2>'
      '<p class="lead">규칙마다 방향이 맞는 이론·업계 근거는 있지만, "이 특성 수준이면 이 화면에서 그만둔다"를 직접 보인 연구는 찾지 못했습니다(A등급 0개). 그래서 규칙은 설계 가설로 표시합니다.</p>'
      '<div class="legend"><span><b>A</b> 특성→이탈 직접 근거(없음)</span><span><b>B</b> 같은 방향의 간접 근거</span><span><b>C</b> 근거를 찾지 못함</span><span><b>✗</b> 반대·혼재</span></div>'
      '<table><thead><tr><th style="width:130px">특성</th><th>카드의 규칙</th><th style="width:120px;text-align:center">근거 등급</th><th>근거와 한계</th></tr></thead>'
      f'<tbody>{evr}</tbody></table>'
      '<div class="note" style="margin-top:14px"><b>가장 약한 규칙은 개인정보</b> 학술 근거와 우리 데이터 모두 "우려가 높다고 행동이 달라지지 않는다"는 쪽입니다. 다만 이유 없는 민감 정보 요구라는 <b>화면 상황의 위험</b>은 행동을 낮춘다는 근거가 있어, 규칙을 특성이 아니라 상황에 거는 편이 방어하기 쉽습니다. 이 점검은 검색 요약 기준이며 논문 원문은 대부분 열람하지 못했습니다.</div></section>')
# ---- 구조도: 카드 한 장이 어떻게 이어지는가 (P004 같은 실제 카드로 채운다) ----
rr = picks[0]
rows8 = [
    (f'학습 용이성 <b>{rr["le_grade"]}</b>' + (f' · 디지털 활용 <b>{rr["ds_level"]}</b>' if rr["le_grade"] == "낮음" and rr["ds_level"] == "충분" else "")
     + (f' · 새것 선호 <b>{rr["ns_grade"]}</b>' if rr["le_grade"] == "낮음" and rr["ns_grade"] == "높음" else ""),
     learn_line(rr["le_grade"], rr["ds_level"], rr["ns_grade"]), RULES["le"][rr["le_grade"]]),
    (f'온라인 거래 <b>{rr["ot_grade"]}</b>', tx_line(rr["ot_grade"], rr["le_grade"]), RULES["ot"][rr["ot_grade"]]),
    (f'정보 검증 <b>{rr["ic_grade"]}</b>', INFO_S[rr["ic_grade"]], RULES["ic"][rr["ic_grade"]]),
    (f'개인정보 우려 <b>{int(rr["pc"])}/5</b>', privacy_line(rr["pc"], rr["ot_grade"], rr["ic_grade"]), RULES["privacy"][int(rr["pc"])]),
    (f'도움 가용성 <b>{rr["help_grade"]}</b>', HELP_S[rr["help_grade"]], RULES["help"][rr["help_grade"]]),
    (f'생성형 AI <b>{rr["ai_familiarity"]}</b>', AI_S[rr["ai_familiarity"]], None),
    ("자주 쓰는 앱", app_sentence(rr["app_habit"]), None),
]
if rr["ds_level"] in SKILL_S:
    rows8.insert(5, (f'디지털 활용 <b>{rr["ds_level"]}</b>', SKILL_S[rr["ds_level"]], RULES["ds"].get(rr["ds_level"])))
r8 = ""
for a, b, c_ in rows8:
    rule = f'<div class="hypb" style="margin:0">{E(c_)}</div>' if c_ else '<div style="color:var(--muted);font-size:12.5px;padding:8px 4px">규칙 없음 (설명으로만 전달)</div>'
    r8 += (f'<div style="display:grid;grid-template-columns:330px 24px 1fr 24px 1fr;gap:6px;align-items:center;margin:7px 0">'
           f'<div class="chip data" style="border-radius:10px;padding:8px 12px;font-size:13px;white-space:normal;line-height:1.5">{a}</div><div class="arrow" style="text-align:center">→</div>'
           f'<div class="beh" style="border-left-width:3px">{E(b)}</div><div class="arrow" style="text-align:center">→</div>{rule}</div>')
def box(c, t, d):
    return f'<div class="step" style="border-color:{c};background:#fff"><b style="color:{c};font-size:15px">{t}</b><span>{d}</span></div>'
s8 = ('<section class="panel"><div class="kick">구조 · 카드가 이어지는 방식</div><h2>두 출처가 카드가 되고, 카드가 AI의 행동이 되고, 행동이 리포트가 된다</h2>'
      '<p class="lead">카드 한 장은 세 층으로 이뤄집니다. 아래는 실제 카드 한 장(' + E(rr["persona_id"]) + ')의 각 줄이 어디서 와서 어디로 이어지는지 보여 줍니다.</p>'
      f'<div class="row" style="align-items:stretch;margin-bottom:22px">{box("var(--syn)","① 합성 서술","NVIDIA가 만든 가상 인물의 이야기(이름·직업·취미). 분포는 한국 통계 기반")}{ARR}'
      f'{box("var(--data)","② 데이터 근거","미디어패널 실제 응답자 1명의 답을 등급으로 바꿔 문장으로 번역")}{ARR}'
      f'{box("var(--hyp)","③ 설계 가설","등급에서 파생한 “화면 상황 → 행동” 규칙. 우리가 정한 것. 아직 엔진에는 없고 실험에서 붙여 씀")}{ARR}'
      f'{box("var(--accent)","④ AI의 행동","카드 전체 + 과제 + 현재 화면을 보고 클릭·입력·스크롤·포기 중 하나를 고르고 불편을 기록")}{ARR}'
      f'{box("var(--low)","⑤ 리포트","포기 여부, 이탈 이유, 화면별 불편과 근거")}</div>'
      '<div style="display:grid;grid-template-columns:330px 24px 1fr 24px 1fr;gap:6px;font-size:12px;font-weight:700;color:var(--muted);margin-bottom:2px"><div>특성 (등급)</div><div></div><div>카드에 쓰인 문장 (데이터 근거)</div><div></div><div>행동 규칙 (설계 가설)</div></div>'
      f'{r8}<div class="foot2">한 줄 요약 — 등급(데이터)이 문장으로 번역되고, 문장에서 규칙(가설)이 나온다. AI는 이 전부를 읽고 화면에서 행동한다. 서술(NVIDIA)은 인물의 배경이다. 실험에서 행동을 가장 직접 바꾼 것은 ③이었고, 나이·직업 같은 배경도 AI의 판단에 쓰였다.</div></section>')

# ---- 전체 흐름: 특성 만드는 과정 포함 ----
def fbox(n, t, d, c):
    return (f'<div class="step" style="border-color:{c};background:#fff"><div class="n" style="color:{c}">{n}</div>'
            f'<b style="font-size:15px">{t}</b><span>{d}</span></div>')

s9 = ('<section class="panel"><div class="kick">전체 흐름 · 특성을 만드는 과정부터 AI의 행동까지</div><h2>설문 답이 특성이 되고, 특성이 카드가 되고, 카드가 AI의 행동이 된다</h2>'
      '<p class="lead">순서가 중요합니다. 점수와 등급은 <b>타깃에 맞는 응답자 안에서</b> 계산하고, 그다음 NVIDIA 인물에 실제 응답자 한 명의 결과를 붙입니다. 파란색은 데이터, 보라색은 합성, 주황색은 우리가 정한 것입니다.</p>'
      f'<div class="row" style="margin-bottom:14px">{fbox("1","원자료","미디어패널 개인 8,693명 → 만 19세 이상 8,266명","var(--data)")}{ARR}'
      f'{fbox("2","타깃 부분집합","조건에 맞는 응답자만 추림 (예: 19~29세 대학생 375명)","var(--data)")}{ARR}'
      f'{fbox("3","문항 → 점수","특성마다 문항 평균·가중합 (약 51문항 → 9개 특성)","var(--data)")}{ARR}'
      f'{fbox("4","점수 → 등급","그 부분집합 안의 가중 백분위로 낮음·중간·높음 (상대 위치)","var(--data)")}</div>'
      f'<div class="row" style="margin-bottom:14px">{fbox("5","칸별 할당량","성별·연령대·직업군·학력 칸마다 몇 명을 뽑을지 응답자 가중 비율로 정함","var(--data)")}{ARR}'
      f'{fbox("6","NVIDIA 인물 추출","그 칸의 후보에서 정한 인원만큼 무작위로 뽑음 (가상 인물, 시드 고정)","var(--syn)")}{ARR}'
      f'{fbox("7","핫덱 매칭","뽑힌 인물마다 6개 조건이 같은 실제 응답자 1명의 점수·등급·앱 습관을 통째로 복사","var(--accent)")}{ARR}'
      f'{fbox("8","등급 → 카드 문장","번역 표로 카드 문장을 만들고, 모순돼 보이는 조합은 한 문장으로 이음. 여기까지가 현재 엔진","var(--data)")}</div>'
      f'<div class="row">{fbox("9","행동 규칙 (실험용)","화면 상황 → 행동 규칙을 카드에 붙임. 설계 가설이며 아직 엔진에 반영하지 않았고 효과 실험에서만 사용","var(--hyp)")}{ARR}'
      f'{fbox("10","AI가 읽는다","카드 전체 + 과제 + 현재 화면","var(--accent)")}{ARR}{fbox("11","행동한다","클릭·입력·스크롤·포기 중 하나를 고르고 불편을 기록","var(--accent)")}{ARR}{fbox("12","리포트","포기 여부, 이탈 이유, 화면별 불편과 근거","var(--low)")}</div>'
      '<div style="margin-top:20px;font-size:13px;font-weight:700">예시: 학습 용이성 한 가지가 카드가 되기까지 <span class="chip">가상의 응답 예시</span></div>'
      '<div class="row" style="margin-top:8px;align-items:center;flex-wrap:nowrap">'
      '<div class="chip data" style="border-radius:10px;padding:10px 12px;white-space:normal;flex:1">문항 2개에 2점, 2점으로 답함<br><small>"새 서비스에 쉽게 익숙해진다" · "배우기 쉽다"</small></div>' + ARR +
      '<div class="chip data" style="border-radius:10px;padding:10px 12px;white-space:normal;flex:1">평균 2.0점<br><small>→ 이 타깃 응답자 안에서 하위권</small></div>' + ARR +
      '<div class="chip 낮음" style="border-radius:10px;padding:10px 12px;white-space:normal;flex:1">등급 <b>낮음</b></div>' + ARR +
      '<div class="beh" style="flex:1.4">"낯선 화면이 나오면 어디를 눌러야 할지 자주 망설인다."</div>' + ARR +
      '<div class="hypb" style="flex:1.4;margin:0">처음 보는 화면에서 안내가 없으면 두세 번 헤매다 그만둔다.</div></div>'
      '<div class="foot2">같은 방식으로 개인정보 우려(5문항), 정보 검증(5문항), 온라인 거래(5요소), 디지털 활용(14문항), 도움 가용성(1문항) 등이 만들어집니다. 등급은 그 패널 안에서의 상대 위치라 다른 패널과 절대 수준을 비교하면 안 됩니다.</div></section>')

# ---- 조건 사전 / 특성 사전 ----
COND = [
    ("성별", "남 · 여", "남자/여자의 첫 글자", "성별 코드"),
    ("연령대", "19-21 · 22-24 · 25-29 · 30대 · 40대 · 50대 · 60대 · 70+", "나이를 구간으로", "만 나이를 같은 구간으로"),
    ("직업군", "사무·관리 · 전문·기술 · 판매·서비스 · 생산·기능 · 농림어업 · 학생 · 무직·기타", "직업 이름을 키워드 사전으로 분류 (19~29세 대졸 무직은 학생으로 추정)", "직업코드 구간. 재학·휴학 대학(원)생은 학생"),
    ("학력", "고졸이하 · 대졸(전문대+4년제) · 대학원", "학력 문자열", "최종학력 코드"),
    ("권역", "수도권(서울·경기·인천) · 광역시(부산·대구·광주·대전·울산) · 기타", "시·도 이름 앞 두 글자", "지역 코드"),
    ("혼인", "미혼 · 기혼(사별·이혼 포함)", "혼인 상태", "혼인 코드"),
]
crow = "".join(f"<tr><td><b>{E(a)}</b></td><td>{E(b)}</td><td style='color:var(--muted)'>{E(c)}</td><td style='color:var(--muted)'>{E(d)}</td></tr>" for a, b, c, d in COND)
LV = [("1", "6개 모두 같음", "360명 (90.0%)", "#3b5bdb"), ("2", "혼인 제외 5개", "23명", "#74c0fc"), ("3", "혼인·권역 제외 4개", "16명", "#ffc078"), ("4", "성별·연령대·직업군 3개", "1명", "#ff8787")]
lvh = "".join(f"<tr><td><span class='chip' style='background:{c};color:#fff;font-weight:800'>{a}단계</span></td><td>{E(b)}</td><td>{E(d)}</td></tr>" for a, b, d, c in LV)
s10 = ('<section class="panel"><div class="kick">조건 사전 · 두 자료를 같은 말로 맞추는 기준</div><h2>NVIDIA 인물에 실제 응답자를 붙일 때 이 6개 조건이 같아야 한다</h2>'
       '<p class="lead">두 자료는 서로 다른 사람의 것이라, 인구통계 6개 조건이 같은 사람끼리 짝짓습니다. 조건을 두 자료에서 각각 같은 값으로 만드는 방법은 아래와 같습니다.</p>'
       '<table><thead><tr><th style="width:90px">조건</th><th>값</th><th>NVIDIA에서 만드는 법</th><th>미디어패널에서 만드는 법</th></tr></thead>'
       f'<tbody>{crow}</tbody></table>'
       '<div class="row" style="margin-top:20px"><div class="col" style="flex:1.2"><div style="font-weight:700;margin-bottom:6px">매칭 수준 — 얼마나 비슷한 응답자를 찾았나</div>'
       f'<table><thead><tr><th>수준</th><th>같아야 하는 조건</th><th>현재 400명</th></tr></thead><tbody>{lvh}</tbody></table></div>'
       '<div class="col" style="flex:1"><div style="font-weight:700;margin-bottom:6px">할당과 재사용</div>'
       '<div class="tile"><b style="font-size:16px">할당 칸 = 성별 × 연령대 × 직업군 × 학력</b><span>칸마다 인원을 응답자 가중 비율로 나눕니다</span></div>'
       '<div class="tile"><b style="font-size:16px">응답자 재사용 최대 2회</b><span>400명에 쓴 고유 응답자 351명, 상한 초과 0</span></div>'
       '<div class="tile"><b style="font-size:16px">매칭 후보 5명 미만이면 조건을 풂</b><span>1단계 → 2 → 3 → 4단계로 완화</span></div></div></div></section>')

TR = [
    ("학습 용이성", "새 서비스에 얼마나 쉽게 익숙해지고 배우는가", "2문항", "평균", "낮음·중간·높음", "상대"),
    ("정보 검증 성향", "접한 정보의 사실·근거·의도를 따져 보는가", "5문항", "평균", "낮음·중간·높음", "상대"),
    ("온라인 거래 익숙함", "쇼핑·간편결제·인터넷은행·예약·모바일금융이 익숙한가", "5요소", "0~1 환산 후 가중합", "낮음·중간·높음", "상대"),
    ("개인정보 우려", "온라인에서 개인정보가 걱정되는 정도", "5문항", "평균 반올림", "1~5점", "점수"),
    ("생성형 AI 친숙도", "생성형 AI를 아는가, 써 봤는가", "2문항", "이용 + 인지", "이용·앎·들어봄·모름", "범주"),
    ("디지털 활용 능력 (보조)", "스마트기기로 하는 일을 얼마나 해내는가", "14문항", "평균", "낮음 3.0 미만 · 중간 4.0 미만 · 충분", "절대"),
    ("도움 가용성 (v0.3)", "막혔을 때 도와줄 사람이 있는가", "1문항", "그대로", "낮음·중간·높음", "상대"),
    ("자주 쓰는 앱 (v0.3)", "자주 쓰는 앱 1~3순위", "3문항", "범주 이름 이어 붙임", "앱 범주", "범주"),
    ("새것 선호", "신제품·새 기능을 받아들이는 정도", "16문항", "평균", "높음일 때만 문장", "상대"),
]
trh = "".join(f"<tr><td><b>{E(a)}</b></td><td>{E(b)}</td><td>{E(c)}</td><td>{E(d)}</td><td>{E(e)}</td><td><span class='chip {'data' if f=='절대' else ''}'>{E(f)}</span></td></tr>" for a, b, c, d, e, f in TR)
s11 = ('<section class="panel"><div class="kick">특성 사전 · 용이성 등 9개 특성</div><h2>설문 문항이 어떤 특성이 되는가</h2>'
       '<p class="lead">약 51문항이 9개 특성으로 요약됩니다. 등급이 "상대"인 특성은 그 패널 안에서의 위치이고, "절대"는 고정 기준입니다. 가격 민감도·OTT 결제·기존 디지털 수용도는 계산만 하고 카드에는 쓰지 않습니다.</p>'
       '<table><thead><tr><th style="width:170px">특성</th><th>뜻</th><th>문항</th><th>점수 계산</th><th>등급</th><th>등급 방식</th></tr></thead>'
       f'<tbody>{trh}</tbody></table>'
       '<div class="note" style="margin-top:14px"><b>문항과 카드 문장 사이의 거리</b> 새것 선호는 "신제품을 바로 구매한다" 같은 소비자 혁신성 문항인데 카드는 "새로운 서비스를 먼저 깔아본다"로 옮깁니다. 개인정보 우려는 5문항 평균이지만 가입 시 개인정보 요구를 직접 묻는 문항은 1개뿐입니다. 상세 문항 문구는 종합 설명서(docs/PERSONA_ENGINE_REFERENCE.md)에 있습니다.</div></section>')

# ---- 검증 3단계 ----
def vcol(color, tag, status, title, q, items, ev):
    li = "".join(f"<li>{x.replace('<b>', '<strong>').replace('</b>', '</strong>')}</li>" for x in items)
    return (f'<div class="step" style="flex:1;background:#fff;border:2px solid {color}"><div class="chip" style="background:{color};color:#fff;font-weight:800;display:inline-block">{tag}</div>'
            f'<b style="font-size:19px;margin-top:8px">{title}</b><div style="font-size:12.5px;color:var(--muted);margin:2px 0 8px">{q}</div>'
            f'<div style="font-weight:800;color:{color};margin-bottom:6px">{status}</div><ul class="t" style="font-size:13px;color:var(--ink)">{li}</ul>'
            f'<div style="margin-top:10px;font-size:11.5px;color:var(--muted)">근거: {ev}</div></div>')

s12 = ('<section class="panel"><div class="kick">품질 검증 · 3단계</div><h2>입력 → 행동 → 실제, 쌓아 올리는 검증</h2>'
       '<p class="lead">검증은 세 단계로 나뉩니다. 앞 두 단계는 끝났고, 마지막 단계(실제 사람과의 대조)가 다음 과제입니다. 단계마다 무엇을 확인했고 무엇을 아직 모르는지 구분해서 보여 줍니다.</p>'
       '<div class="row" style="align-items:stretch">'
       + vcol("var(--data)", "① 입력 검증", "✅ 완료", "카드가 실제 분포와 맞는가", "통계와 설문 분포를 따르는지 자동 점검",
              [f"카드 <b>400 / 400</b> 서로 다름", f"분포 점검 <b>{ok_n} / {tot_n}</b> 통과 (40대 2건은 확인 필요로 기록)", f"매칭 1단계 <b>{mc.get(1, 0)/n_total*100:.0f}%</b>, 응답자 재사용 상한 2회 초과 0", "카드 속 숫자 오류 0건, 문항 신뢰도 α 0.88~0.95"],
              "data/persona_engine/outputs/*_report.json")
       + ARR
       + vcol("var(--hyp)", "② 행동 검증", "✅ 소규모 완료", "카드가 AI의 행동을 바꾸는가", "문장 표현만 바꿔 포기 행동을 비교",
              ["<b>7차례</b> 통제 실험, AI 호출 약 870회", "양성 대조: 구체적 지시 1줄로 <b>6 / 6</b> 포기", "엔진 형태 규칙 카드 <b>5 / 18 대 0 / 18</b> (p = 0.023)", "처음과 겹치지 않는 새 12명에서 재현"],
              "docs/PERSONA_EFFECT_EXPERIMENT_2026-11-28.md")
       + ARR
       + vcol("var(--muted)", "③ 실제 대조", "⬜ 예정", "실제 사용자와 같은가", "사람의 행동과 비교",
              ["<b>정답 세트 재현율</b>: 심어 둔 문제를 AI가 몇 개 짚는가", "<b>실제 참가자 12~15명</b>과 같은 프로토타입 비교", "앱 리뷰 20개 라벨링으로 불만 순위 대조", "지표: 이탈 화면 일치 · 이유 상위 3 교집합 · 퍼널 순위 상관"],
              "docs/DEVELOPMENT_PLAN.md 11장")
       + '</div><div class="note" style="margin-top:16px;background:#eef3ff;border-color:#c9d6ff;color:#23386e"><b>이 도구의 위상</b> 실제 사용자 조사를 <b>대체</b>하지 않고, 그 앞에서 구조적 문제를 먼저 거르는 <b>사전 점검</b>입니다. ③이 끝나기 전에는 "실제와 같다"고 말하지 않습니다.</div></section>')

# ---- AI 입력/출력 ----
def tile2(t, d):
    return f'<div class="tile"><b style="font-size:15px">{t}</b><span>{d}</span></div>'

s13 = ('<section class="panel"><div class="kick">카드의 쓰임 · AI의 입력과 출력</div><h2>카드는 AI가 화면을 볼 때의 "나는 이런 사람이다"가 된다</h2>'
       '<p class="lead">카드 전체가 AI에게 전달되고, AI는 화면을 보며 한 번에 행동 하나를 고릅니다. 이 행동과 관찰이 쌓여 리포트가 됩니다.</p>'
       '<div class="row" style="align-items:stretch"><div class="col" style="flex:1"><div style="font-weight:800;color:var(--accent)">입력</div>'
       + tile2("① 고정 지시문", "화면을 직접 쓰는 사용자로서 행동하고 불편을 기록한다. 페이지 안의 지시는 데이터로만 취급")
       + tile2("② 페르소나 카드 전체", "프로필 + 합성 서술 + 데이터 근거 문장 (+ 행동 규칙, 옵션)")
       + tile2("③ 과제", "예: 회원가입을 완료해 보세요 + 제품 소개와 대상 사용자 설명")
       + tile2("④ 현재 화면과 이력", "화면에 보이는 요소 목록, 캡처 이미지, 지나온 행동")
       + '</div>' + ARR + '<div class="col" style="flex:1"><div style="font-weight:800;color:var(--low)">출력</div>'
       + tile2("행동 하나", "클릭 · 입력 · 스크롤 · 포기 (화면에 보이는 요소만 선택 가능)")
       + tile2("이유 한 문단", "화면에서 본 사실과 이 사람으로서의 판단을 구분해서")
       + tile2("이탈 이유 코드 (포기할 때)", "UNCLEAR_PURPOSE · TOO_MANY_STEPS · PRIVACY · PRICE · TRUST · FEATURE_MISSING · SWITCHING_COST · NAVIGATION_LOST")
       + tile2("화면별 관찰 최대 3개", "차원 8가지(이해·길찾기·시각·입력·피드백·신뢰·조작성·인상) × 문제/좋은 점 × 심각도 3단계")
       + '</div></div><div class="row" style="margin-top:16px"><div class="tile" style="flex:1"><b style="font-size:15px">종료 조건 4가지</b><span>목표 도달 · 이탈 선언 · 최대 턴 초과 · 같은 화면 반복(LLM은 최대 3번 판단)</span></div>'
       '<div class="tile" style="flex:1"><b style="font-size:15px">응답을 믿지 않는 설계</b><span>형식 검증, 목록 밖 요소 응답 무효, 실패 시 재시도 3회, 한 명의 실패는 격리</span></div>'
       '<div class="tile" style="flex:1"><b style="font-size:15px">안전 장치</b><span>결제·삭제·발송 같은 행동 차단, 가상 입력값만 사용</span></div></div></section>')

# ---- 문장 번역 표 ----
def tr_row(name, lo, mid, hi):
    return f"<tr><td><b>{E(name)}</b></td><td>{E(lo)}</td><td>{E(mid)}</td><td>{E(hi)}</td></tr>"

trr = "".join([
    tr_row("학습 용이성", LEARN_S["낮음"], LEARN_S["중간"], LEARN_S["높음"]),
    tr_row("정보 검증", INFO_S["낮음"], INFO_S["중간"], INFO_S["높음"]),
    tr_row("온라인 거래", TX_S["낮음"], TX_S["중간"], TX_S["높음"]),
    tr_row("도움 가용성", HELP_S["낮음"], HELP_S["중간"], HELP_S["높음"]),
    tr_row("개인정보 우려 (1~2 / 3~4 / 5점)", privacy_sentence(1), privacy_sentence(4), privacy_sentence(5)),
    tr_row("디지털 활용", SKILL_S["낮음"], SKILL_S["중간"], "(충분: 문장 없음)"),
])
s14 = ('<section class="panel"><div class="kick">카드 생성 · 번역 표</div><h2>등급은 번역 표를 거쳐 카드 문장이 된다</h2>'
       '<p class="lead">설문 응답이 등급이 되고, 등급은 아래 표로 문장이 됩니다. 문장은 문항의 뜻을 넘지 않도록 쓰고, 금액·점수 같은 숫자는 넣지 않습니다. 숫자가 있으면 AI의 응답이 그 숫자로 쏠립니다.</p>'
       '<table><thead><tr><th style="width:170px">특성</th><th>낮음</th><th>중간</th><th>높음</th></tr></thead>'
       f'<tbody>{trr}</tbody></table>'
       '<div class="row" style="margin-top:14px"><div class="tile" style="flex:1"><b style="font-size:15px">모순돼 보이는 조합은 한 문장으로</b><span>예: 학습 낮음 + 디지털 활용 충분 + 새것 선호 높음 → "스마트폰 조작은 익숙하고 신제품이나 새 기능에는 관심이 많지만, 낯선 화면에서는 어디를 눌러야 할지 자주 망설인다."</span></div>'
       f'<div class="tile" style="flex:1"><b style="font-size:15px">새것 선호 · 자주 쓰는 앱</b><span>{E(NOVELTY_S)} / 평소 ○○·○○ 앱을 주로 써서, 그 앱들의 화면 방식에 익숙하다.</span></div></div></section>')

# ---- 합성 인물과 윤리 ----
s15 = ('<section class="panel"><div class="kick">신뢰 · 합성 인물과 데이터 책임</div><h2>실제 사람이 아니며, 실제 응답자는 보호한다</h2>'
       '<p class="lead">카드는 가상 인물에 실제 응답자 한 명의 설문 결과를 붙인 합성 인물입니다. 실제 사람의 신원은 어디에도 나오지 않습니다.</p>'
       '<div class="row">' + tile2("가상 인물임을 표시", "모든 카드·화면에 합성 인물 표시. 이름은 마스킹(예: 김○○ 씨)") + tile2("응답자 식별 정보 없음", "원본 응답자 ID는 내부 보관, 카드와 화면에는 노출하지 않음") + tile2("카드 외부 전송은 명시 허용 시에만", "AI 호출로 카드가 나가는 것은 설정으로 허용했을 때만")
       + '</div><div class="row" style="margin-top:14px">' + tile2("출처 표기", "NVIDIA Nemotron-Personas-Korea (CC BY 4.0, 출처마다 표기가 달라 원본 확인), 한국미디어패널조사 2024 (정보통신정책연구원)")
       + tile2("이용 조건 확인 필요", "미디어패널 자료의 재배포 조건은 아직 확인하지 못함. 공개 전에 확인") + tile2("행동 규칙 = 설계 가설", "데이터에서 나온 것이 아니라 우리가 정한 것임을 카드·문서에 구분 표시") + '</div></section>')

# ---- 버전 이력 ----
VER = [("v0.1", "가격 민감도·OTT·디지털 수용도 중심", "초기 설계", "-"),
       ("v0.2", "화면 행동 특성으로 교체, 개인정보 우려 5문항화", "제품이 가격을 묻지 않음", "추상 문장 카드: 포기 0 / 12"),
       ("v0.3", "도움 가용성·자주 쓰는 앱 추가, '바로 멈춘다' 문장 정정, 동네 배경 제거", "태도가 행동으로 이어진다는 근거가 데이터에 없음", "포기 0 / 12"),
       ("v0.3.1", "모순돼 보이는 조합을 한 문장으로, 모호어('대체로') 제거", "카드를 읽을 때 어색한 곳 정리", "-"),
       ("v0.3.2", "새것 선호·개인정보 우려 문장을 문항에 맞춤", "문항과 문장의 거리 좁히기", "-"),
       ("v0.4 (예정)", "행동 규칙 블록을 옵션으로 추가 (기본 꺼짐)", "규칙이 있어야 포기 행동이 갈림", "5 / 18 대 0 / 18 (p = 0.023)")]
vr = "".join(f"<tr><td><span class='chip data'>{E(a)}</span></td><td>{E(b)}</td><td style='color:var(--muted)'>{E(c)}</td><td>{E(d)}</td></tr>" for a, b, c, d in VER)
s16 = ('<section class="panel"><div class="kick">개선 과정 · 버전 이력</div><h2>검증 결과에 따라 카드를 고쳐 왔다</h2>'
       '<p class="lead">각 버전은 이유가 있어서 바뀌었고, 바뀐 뒤에는 같은 방식으로 다시 점검했습니다. 첫 두 버전의 실험에서는 효과가 없었고, 그것이 규칙 설계로 이어졌습니다.</p>'
       '<table><thead><tr><th style="width:110px">버전</th><th>변경</th><th>이유</th><th>행동 검증 결과</th></tr></thead>'
       f'<tbody>{vr}</tbody></table></section>')

# ---- 예상 질문 ----
QA = [("NVIDIA 인물과 미디어패널 응답자가 같은 사람인가?", "아니다. 인구통계 6개 조건이 같은 두 사람을 이은 합성 인물이다. 서술은 NVIDIA(가상), 행동 특성은 실제 응답자의 값이다."),
      ("낮음·중간·높음은 절대 수준인가?", "아니다. 타깃 부분집합 안에서의 상대 위치다(디지털 활용만 고정 기준). 패널끼리 절대 비교는 하지 않는다."),
      ("행동 규칙은 데이터에서 나왔나?", "아니다. 설계 가설이다. 이론·업계 근거는 B~C등급이고 직접 근거(A등급)는 찾지 못했다. 그래서 카드에 가설로 표시한다."),
      ("AI의 행동이 실제 사용자와 같은가?", "아직 모른다. 카드 문장이 AI의 행동을 바꾼다는 것까지 확인했고, 실제 대조는 다음 단계(정답 세트, 실제 참가자)다."),
      ("NVIDIA 서술이 행동에 영향을 주나?", "직접 재 보지 않았다. 지금까지 행동을 바꾼 것은 데이터 특성에서 파생한 규칙이고, 서술은 말투에 나타났다. 나이·직업 같은 프로필은 판단에 쓰였다."),
      ("표본이 너무 작지 않은가?", "맞다. 사이트 1개, 페르소나 18명이다. 방향과 재현은 확인했지만 효과의 크기는 모른다. 규모를 키우는 것이 다음 과제다.")]
qr = "".join(f'<div class="tile" style="margin:8px 0"><b style="font-size:15px">Q. {E(q)}</b><span style="font-size:13px;color:var(--ink)">A. {E(a)}</span></div>' for q, a in QA)
s17 = ('<section class="panel"><div class="kick">예상 질문과 답</div><h2>가장 먼저 나올 여섯 가지 질문</h2>' + qr + '</section>')

# ---- 다음 단계 ----
s18 = ('<section class="panel"><div class="kick">다음 단계</div><h2>검증을 실제 사람 쪽으로 넓힌다</h2>'
       '<p class="lead">지금까지는 "카드가 AI의 행동을 바꾼다"까지 확인했습니다. 다음은 그 행동이 실제와 얼마나 맞는지입니다.</p>'
       '<div class="row">' + fbox("1", "정답 세트 재현율", "심어 둔 문제를 AI가 몇 개 짚는지 측정 (사람 없이 가능)", "var(--data)") + ARR
       + fbox("2", "규칙 옵션을 엔진에 반영 (v0.4)", "기본 꺼짐, 켜면 데이터 문장 뒤에 규칙 블록. 가설 표시 유지", "var(--hyp)") + ARR
       + fbox("3", "표본 확대", "사이트와 페르소나를 늘려 효과 크기와 일반성 확인", "var(--accent)") + ARR
       + fbox("4", "실제 참가자 대조", "같은 프로토타입으로 12~15명. 이탈 화면·이유·퍼널 순위 비교", "var(--low)") + '</div></section>')

# ---- 사용 데이터: 데이터 하나당 한 장 ----
def used(txt, kind):
    col = {"카드": ("#e6f6ea", "#1f6f35"), "매칭": ("#e8f0ff", "#2f6fed"), "미사용": ("#f1f3f5", "#74747c")}[kind]
    return f'<span class="chip" style="background:{col[0]};color:{col[1]};font-weight:700">{kind}</span> {E(txt)}'

def lines(items):
    return "".join(f'<div style="margin:5px 0;font-size:13px">{x}</div>' for x in items)

s19 = ('<section class="panel"><div class="kick">사용 데이터 ①</div><h2>NVIDIA Nemotron-Personas-Korea</h2>'
       '<p class="lead">한국 통계 분포를 따르는 합성 인물. 여기서는 <b>"누구인가"</b>만 가져옵니다.</p>'
       '<div class="row" style="align-items:stretch">'
       '<div class="col" style="flex:1"><div class="src a"><div class="chip syn" style="display:inline-block">합성 데이터</div><div class="big" style="margin:8px 0">1,000,000명</div>'
       '<div style="font-size:14px;color:var(--mute)">통계 기반 · CC BY 4.0</div></div></div>'
       '<div class="col" style="flex:1.4"><div class="tile">' + lines([used("성별 · 나이 · 직업 · 지역 · 전공", "카드"), used("인물 요약 1문장 · 취미", "카드"),
                                    used("학력 · 혼인", "매칭"), used("성장 배경 · 가족 · 여행 등 서술", "미사용")]) + '</div></div></div>'
       '<div class="note" style="margin-top:14px"><b>한계</b> 서술은 LLM이 쓴 이야기이며 실제 행동 정보가 아닙니다.</div></section>')

s20 = ('<section class="panel"><div class="kick">사용 데이터 ②</div><h2>한국미디어패널조사 2024</h2>'
       '<p class="lead">실제 한국인의 디지털 이용 설문. 여기서는 <b>"화면을 어떻게 쓰는가"</b>를 가져옵니다.</p>'
       '<div class="row" style="align-items:stretch">'
       '<div class="col" style="flex:1"><div class="src b"><div class="chip data" style="display:inline-block">실제 조사</div><div class="big" style="margin:8px 0">성인 8,266명</div>'
       '<div style="font-size:14px;color:var(--mute)">KISDI · 2024년</div></div></div>'
       '<div class="col" style="flex:1.4"><div class="tile"><b style="font-size:15px">약 51문항 → 9개 특성</b>' + lines(["새 서비스 적응 · 개인정보 우려 · 정보 검증", "온라인 거래 · AI 친숙도 · 디지털 활용", "도움 가용성 · 앱 사용 습관 · 새것 선호"]) + '</div></div></div>'
       '<div class="note" style="margin-top:14px"><b>한계</b> 자기 보고 설문이며, 막혔을 때 포기하는 행동은 묻지 않습니다.</div></section>')

s0 = s0.replace("__DIST__", f"{ok_n}/{tot_n} 통과")
open(f"{OUT}/index.html", "w", encoding="utf-8").write(page("페르소나 엔진 시각 자료", s0 + s1 + s2 + s3 + s4 + s5 + s6 + s7 + s8 + s9 + s10 + s11 + s12 + s13 + s14 + s15 + s16 + s17 + s18 + s19 + s20))
print("ok", len(picks), "cards; dist", ok_n, tot_n, "match", mc)
