# -*- coding: utf-8 -*-
"""11월 활동 보고서 PDF 생성. 정보입력.json과 capture/ 폴더를 채우고 다시 실행하면 반영된다."""
import base64, html, json, os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / ".localtools/personalab/browsers"))
from playwright.sync_api import sync_playwright

INFO = json.loads((HERE / "정보입력.json").read_text(encoding="utf-8-sig"))
SLIDES = ROOT / "frontend/public/concepts/persona-ppt/final"
CAP = HERE / "capture"; CAP.mkdir(exist_ok=True)
RUN = ROOT / "frontend/public/concepts/persona-ppt/src/example_run_p004.json"
E = html.escape


def src(p: Path) -> str:
    kind = "jpeg" if p.suffix.lower() in (".jpg", ".jpeg") else "png"
    return f"data:image/{kind};base64," + base64.b64encode(p.read_bytes()).decode()


def img(p: Path, caption="", style="") -> str:
    if not p.exists():
        return f'<div class="slot">이미지 없음: {E(p.name)}</div>'
    cap = f"<figcaption>{caption}</figcaption>" if caption else ""
    return f'<figure><img src="{src(p)}" style="{style}">{cap}</figure>'


def capture(stem, title, how, height=62) -> str:
    for ext in ("png", "jpg", "jpeg"):
        p = CAP / f"{stem}.{ext}"
        if p.exists():
            return img(p, title, f"max-height:{height * 1.5}mm")
    return f'<div class="slot" style="height:{height}mm"><b>{E(title)}</b><span>{E(how)}</span><em>capture/{stem}.png 로 저장 후 다시 생성</em></div>'


def val(key):
    v = str(INFO.get(key, "")).strip()
    return E(v) if v else '<span class="blank">입력 필요</span>'


def table(head, rows, widths):
    cols = "".join(f'<col style="width:{w}%">' for w in widths)
    th = "".join(f"<th>{h}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table class='t'><colgroup>{cols}</colgroup><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>"


def tag(text, kind):
    return f'<span class="tag {kind}">{text}</span>'


def h(n, text):
    return f"<h2>{n}. {text}</h2>"


pages = []

USE = [("11.07", 35, 464), ("11.08", 31, 506), ("11.09", 20, 365), ("11.10", 56, 581), ("11.11", 18, 61), ("11.16", 7, 24),
       ("11.17", 2, 7), ("11.19", 1, 3), ("11.20", 5, 50), ("11.28", 51, 321), ("11.29", 104, 548)]
use_chart = "".join(f'<div class="col"><em>{t}</em><i style="height:{max(t / 581 * 30, .8):.1f}mm"></i><span>{d}</span><small>요청 {r}</small></div>' for d, r, t in USE)

# ───────── 1쪽: 표지 정보 + 요약 + 활용한 곳과 방식
form = f"""<h1>활동 보고서</h1>
<table class="form">
<tr><th>프로그램명</th><td>{val('프로그램명')}</td></tr>
<tr><th>동아리</th><td>{val('동아리')}</td></tr>
<tr><th>일시</th><td>{val('일시')}</td></tr>
<tr><th>금액</th><td>{val('금액')}</td></tr>
<tr><th>동아리/활동<br>참여명단</th><td>{val('참여명단')}</td></tr>
<tr><th colspan="2" class="band">주요 내용</th></tr>
</table>"""
kpi = "".join(f'<div class="k c{i}"><b>{a}</b><span>{b}</span></div>' for i, (a, b) in enumerate([
    ("400장", "페르소나 카드<br>(4개 패널 × 100명)"),
    ("866회", "페르소나 효과 실험<br>OpenAI API 호출 (7차)"),
    ("9/18 : 0/18", "구체적 행동 규칙 카드에서<br>서툰·능숙 집단의 포기 차이"),
    ("7개", "AI 흐름 평가 기준<br>(사용성 휴리스틱)")]))
page1 = form + f"""<div class="box">
<div class="title">AI 구독·API 활용 내역 — 2026년 11월</div>
<div class="sub">PersonaLab · AI 페르소나가 앱·웹 화면을 먼저 써 보고 막히는 지점을 알려 주는 UI·UX 점검 서비스</div>
<div class="kpi">{kpi}</div>
{h(1, "AI를 활용한 곳과 방식")}
{table(["도구", "활용한 곳", "활용 방식", "사람이 한 일"], [
    [tag("Claude Code<br>(구독)", "a"), "서비스 화면·서버 개발, 페르소나 엔진, 실험 스크립트, 기획·발표 문서",
     "요청 → 코드 작성·수정 → 테스트 실행 → 화면 캡처 확인 → 다시 요청", "만들 기능과 화면 방향 결정, 결과 확인·반려"],
    [tag("Codex<br>(AI 코딩)", "b"), "데스크톱 테스트 흐름의 화면 가독성", "화면 문제를 지정해 수정안 반영 (11.28 커밋 2건)", "수정 범위 지정, 반영 여부 판단"],
    [tag("OpenAI API<br>(gpt-5.4-mini)", "c"), "탐색 에이전트, 평가 에이전트, 1대1 인터뷰, 효과 실험",
     "페르소나 카드와 화면을 입력 → 행동 1개와 불편 기록 → 흐름 평가", "실험 질문·비교 조건 설계, 결과 해석"],
], [16, 27, 35, 22])}
<div class="flow"><span>페르소나 카드</span><i>→</i><span class="g">탐색 에이전트</span><i>→</i><span>탐색 기록</span><i>→</i><span class="b">평가 에이전트</span><i>→</i><span>리포트·인터뷰</span></div>
<p class="note">API 키는 저장소에 올리지 않고 로컬 설정 파일에만 둔다. AI 실행 전에는 외부 전송 안내와 확인을 거친다.</p>
<h2>Claude Code 날짜별 사용량 — 11일간 요청 330건 · 도구 실행 2,930회</h2>
<div class="use">{use_chart}</div>
<p class="note">막대는 AI가 파일 읽기·수정, 테스트, 명령을 실행한 횟수다. 작업용 PC 1대의 대화 기록을 한국 시간으로 센 값이며, 다른 팀원의 사용량은 포함하지 않는다.</p>
</div>"""
pages.append(page1)

# ───────── 2쪽: 날짜별
D, P, Q, M = tag("개발", "a"), tag("기획", "b"), tag("실험", "c"), tag("데이터", "d")
dates = [
    ["11.02", M, "기존 페르소나 패널을 서비스 DB로 가져오는 구조 추가, 원본 데이터·산출물 정리", "문서·커밋"],
    ["11.03", D, "리포트 화면 통합, 외부 공유용 데모, 로컬 백엔드 전체 연결", "작업 문서"],
    ["11.05", D, "워크스페이스 디자인 비교 후 적용, 화면 연결·대상 사용자 흐름 개편", "작업 문서"],
    ["11.06", D, "로그인·회원가입, 실제 AI 에이전트 연결, 3D 실행 화면", "작업 문서"],
    ["11.07", P, "제품 방향(한 앱의 반복 테스트)·화면별 요구사항 정리", "문서·AI 대화 기록"],
    ["11.08~09", D, "개요·실행·인터뷰 화면 개선, 시안 비교, 탐색 기록 저장 문제 점검", "AI 대화 기록"],
    ["11.10", D, "실패 격리·재방문 허용, 외부 전송 고지, 불편을 차원·방향·심각도로 기록, 관찰 프롬프트 개정", "커밋 20건"],
    ["11.11", P, "팀원이 각자 컴퓨터에서 실행할 수 있는 빠른 시작 문서", "커밋"],
    ["11.16~20", P, "워크스페이스 시안 추가 제작, 발표 자료 개요 설계(문제 정의·시장성·검증)", "AI 대화 기록"],
    ["11.20~24", D, "UX 평가 결과 리포트 새 디자인, 워크스페이스·리포트 화면 개선", "팀원 커밋"],
    ["11.28", Q, "특성 v0.2~v0.3.2, 페르소나 효과 실험 1~5차, 흐름 평가(7개 기준) 추가, 행동 규칙 근거 점검", "커밋·실험 문서"],
    ["11.29", Q, "효과 실험 6~7차, 페르소나 엔진 v0.4(카드 400장 재생성), 리포트 지표 확정·연결", "커밋·실험 문서"],
    ["11.29~30", D, "휴리스틱 평가 API·리포트 카드, 인터뷰 프로필 특성 표시, 테스트 기록 저장 안정화", "팀원 커밋"],
]
pages.append(f"""<div class="box">
{h(2, "날짜별 AI 활용 내용")}
{table(["날짜", "분야", "한 일", "확인 근거"], dates, [12, 9, 62, 17])}
<p class="note">근거는 저장소 커밋 기록, 작업 문서, AI 대화 기록이다. ‘팀원 커밋’과 ‘작업 문서’ 항목은 어떤 AI 도구를 썼는지까지는 기록으로 확인하지 않았다.</p>
{h(3, "AI에게 요청한 일과 결과 (Claude Code 대화 기록 요지)")}
{table(["날짜", "요청 요지", "AI가 한 일", "남은 결과물"], [
    ["11.09", "탐색 기록이 저장되지 않는 문제 확인", "저장 흐름을 추적해 원인 점검·수정", "화면·서버 코드"],
    ["11.10", "총체 검토안에서 동의하는 항목 반영", "실패 격리, 전송 고지, 불편 기록 구조 구현", "커밋 20건·테스트"],
    ["11.11", "팀원용 실행 설명서 작성", "설치부터 실행까지 순서 정리", "TEAM_QUICKSTART.md"],
    ["11.20", "교수 평가용 발표 개요 설계", "시장·문제·검증 자료 조사 후 구성", "PPT_OUTLINE.md"],
    ["11.28", "페르소나가 UI·UX 결과에 실제로 영향을 주는가", "비교 실험 스크립트 작성·실행·통계 정리", "효과 실험 문서"],
    ["11.29", "프론트 담당에게 넘길 기준 정리", "지표 확정, 데이터 형식 문서화", "인수 문서 2종"],
], [9, 30, 38, 23])}
</div>""")

# ───────── 3쪽: 주요 작업 + 도출한 점
bars = "".join(
    f'<div class="br"><span>{n}</span><div><i style="width:{v / 18 * 100:.0f}%"></i></div><b>{v} / 18회</b></div>'
    for n, v in [("일반 카드 (1차)", 0), ("구체 규칙 · 문장 교체", 9), ("강한 규칙 · 데이터 문장 유지", 5), ("완화 규칙 · 데이터 문장 유지", 3)])
cards = "".join(f'<div class="card"><b>{a}</b><p>{b}</p></div>' for a, b in [
    ("설명문만으로는 행동이 안 바뀐다", "특성을 서술한 카드로 돌린 1차 실험은 18회 모두 같은 화면을 방문했고 포기가 0회였다. 달라진 것은 문장 표현뿐이었다."),
    ("막힌 곳은 프롬프트가 아니었다", "명시적 포기 지시를 넣으면 6회 중 6회 포기했다. 원인은 카드의 행동 지시가 약한 데 있었다."),
    ("상황 → 행동으로 써야 반영된다", "규칙을 구체적으로 쓰자 서툰 집단 9/18, 능숙 집단 0/18로 갈렸다. 단, 실제 사람 행동을 예측한다는 증거는 아니다."),
    ("지시를 바꾸면 관찰이 달라진다", "개정 전에는 관찰 36개 중 35개가 ‘잘 된 점’이었고, 개정 후 문제 28·잘 된 점 29가 되었다."),
    ("AI의 말과 행동은 다를 수 있다", "평가 에이전트는 ‘완주 못 함’이라 했지만 탐색 에이전트는 계속 진행한 사례가 있었다. 이탈 집계는 행동 기록만 쓰기로 했다."),
    ("수치는 명수로, 점수는 만들지 않는다", "AI 기록은 실제 사용자 비율이 아니므로 n / N명으로 표시하고 체류 시간·만족도는 쓰지 않는다."),
])
pages.append(f"""<div class="box">
{h(4, "주요 작업 내용")}
{table(["작업", "AI를 쓴 목적", "한 일", "결과·결정"], [
    ["<b>페르소나 엔진</b>", "설문 응답을 AI가 따를 수 있는 카드로", "합성 인물 + 미디어패널조사 매칭, 특성 점수화", "v0.4 · 9개 특성 + 행동 규칙(설계 가설)"],
    ["<b>탐색 에이전트</b>", "화면을 직접 써 보게", "요소 관찰 → 행동 선택 → 불편 기록, 종료 조건", "클릭·입력·스크롤·포기, 이탈 코드 8개"],
    ["<b>평가 에이전트</b>", "지나온 흐름을 기준으로 점검", "7개 기준 라벨·근거·중요도", "‘완주 판단’은 리포트에서 제외"],
    ["<b>리포트·인터뷰</b>", "어디서 왜 막혔는지 전달", "화면별·속성별 결과, 같은 페르소나와 대화", "명수 표기, 근거 문장 연결"],
    ["<b>효과 실험</b>", "페르소나가 결과를 바꾸는지 확인", "같은 화면에서 카드 조건만 바꿔 7차 비교", "과장하면 안 되는 표현까지 문서화"],
], [17, 22, 33, 28])}
{h(5, "실험 결과 — 서툰 사용자 집단의 중도 포기 횟수")}
<div class="bars">{bars}</div>
<p class="note">회원가입 5화면 샘플 사이트 1개, 조건당 18회. 능숙한 사용자 집단은 모든 조건에서 포기 0회. 행동 규칙은 설계자가 쓴 가설이며 실제 사람과 비교하지 않았다.</p>
{h(6, "AI 활용으로 도출한 점")}
<div class="cards">{cards}</div>
</div>""")

# ───────── 4쪽: API 사용량 + 다음 단계
pages.append(f"""<div class="box">
{h(7, "OpenAI API 사용 기록 (실험 파일 기준)")}
{table(["실험", "내용", "호출", "입력 토큰", "출력 토큰"], [
    ["1차", "대조 페르소나 6명 + 카드 없음", "108", "446,573", "28,636"],
    ["2차", "카드 v0.3 재실험", "109", "448,943", "30,201"],
    ["3차", "명시적 지시 대조", "28", "103,264", "6,039"],
    ["4차", "구체적 행동 규칙", "66", "273,711", "17,273"],
    ["5차", "새 페르소나 12명 재현", "135", "562,864", "35,915"],
    ["6차", "완화 규칙 + 데이터 문장", "212", "922,071", "58,914"],
    ["7차", "강한 규칙 + 데이터 문장", "208", "897,849", "57,955"],
    ["예시", "탐색 + 평가 2명", "12", "49,039", "4,827"],
    ["<b>합계</b>", "", "<b>878</b>", "<b>3,704,314</b>", "<b>239,760</b>"],
], [10, 42, 12, 18, 18])}
<p class="note">모델 gpt-5.4-mini. 프로젝트의 대체 가격표로 추정하면 약 1.4달러이며 청구 금액이 아니다. 실제 결제 금액은 서비스의 사용량·결제 화면을 기준으로 한다. 화면 개발에 쓴 구독 도구의 사용량은 포함하지 않는다.</p>
{h(8, "다음 단계")}
{table(["할 일", "이유"], [
    ["실제 앱에서 평가가 채워진 리포트 확인", "지금은 테스트와 예시 실행으로만 검증"],
    ["같은 페르소나 반복 실행으로 재현성 측정", "AI 판단의 흔들림 크기를 알아야 결과를 해석할 수 있음"],
    ["소수의 실제 사용자와 이탈 화면·이유 비교", "AI 결과가 실제와 맞는지는 아직 확인하지 않음"],
    ["다른 화면(결제·예약 등)에서 실험 반복", "지금 결과는 샘플 사이트 1개 기준"],
], [46, 54])}
{h(9, "실제 생성도구 활용 화면 ① AI 코딩 도구")}
{capture("claude_code", "Claude Code 작업 화면", "VS Code에서 요청과 AI의 코드 수정이 함께 보이게 캡처 (API 키·개인 대화는 가리기)", 54)}
{capture("api_usage", "OpenAI API 사용량·결제 화면", "플랫폼의 11월 Usage 화면 캡처 (키·카드번호 가리기)", 40)}
</div>""")

# ───────── 5쪽: 증빙 — API 실행
run = json.loads(RUN.read_text(encoding="utf-8"))
lines = [f"모델 gpt-5.4-mini · 페르소나 {run['persona']} · 과제: {run['task']}"]
for t in run["trace"]:
    r = t.get("row") or {}
    obs = sum(1 for o in t["action"].get("observations") or [] if o["polarity"] == "issue")
    lines.append(f"[{t['turn'] + 1}] {t['screen_label']:<7} → {r.get('action', ''):<7} {r.get('target') or r.get('drop_reason') or ''}   (불편 {obs}건)")
u = run["usage"]
lines.append(f"호출 {u['calls']}회 · 입력 {u['input_tokens']:,} 토큰 · 출력 {u['output_tokens']:,} 토큰")
pages.append(f"""<div class="box"><div class="band2">증빙 사진</div>
{h(10, "실제 생성도구 활용 화면 ② AI가 화면을 탐색한 결과")}
<div class="log">{E(chr(10).join(lines))}</div>
<p class="note">11월 29일 실행의 저장 파일을 그대로 옮긴 기록이다(화면 캡처 아님).</p>
{img(SLIDES / "062_ex1b_agent_example_p004.png", "AI가 받은 입력과 내놓은 출력 (위 실행을 정리한 발표 자료)", "max-height:82mm")}
{img(SLIDES / "065_ex3_judge_result.png", "평가 에이전트의 7개 기준 판정 (P003)", "max-height:82mm")}
</div>""")

# ───────── 6쪽: 증빙 — 산출물 화면
pages.append(f"""<div class="box"><div class="band2">증빙 사진</div>
{h(11, "AI를 활용해 만든 서비스 화면")}
<div class="two">{img(HERE / "img/app_landing.png", "서비스 첫 화면")}{img(HERE / "img/app_sample.png", "리포트 화면 (저장된 AI 데모 기록)")}</div>
{img(HERE / "img/persona_viewer.png", "생성한 페르소나 카드 뷰어 — 인물 이름과 서술은 합성 데이터", "max-height:60mm")}
<div class="two">{img(SLIDES / "052_ag01_structure.png", "에이전트 구조")}{img(SLIDES / "047_04c_card_final.png", "페르소나 카드 구성")}</div>
{h(12, "팀 활동 사진")}
{capture("team", "참석자 전원이 나온 활동 사진", "회의비를 지출했다면 회의 사진과 회의록도 첨부", 38)}
<div class="sign">{val('제출일')}<br>팀 대표 &nbsp; {val('팀대표')} &nbsp; (인)<br><b>전남대학교 AI융합대학 귀하</b></div>
</div>""")

CSS = """
@page{size:A4;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Malgun Gothic",sans-serif;color:#1d2433;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.page{width:210mm;height:297mm;padding:14mm 15mm 12mm;position:relative;page-break-after:always;display:flex;flex-direction:column;overflow:hidden}
.num{position:absolute;bottom:5mm;left:0;right:0;text-align:center;font-size:9pt}
h1{text-align:center;font-size:23pt;font-weight:900;border:1px solid #bbb;padding:1mm 0;margin-bottom:4mm;letter-spacing:4px}
.form{width:100%;border-collapse:collapse;border:1.6px solid #000;font-size:10pt}
.form th,.form td{border:1px solid #000;padding:1.2mm 3mm;text-align:center}
.form th{background:#e2eaf6;width:31mm;font-weight:800}
.form th.band{width:auto;font-size:11pt}
.blank{background:#fff3b0;color:#8a6d00;font-weight:700;padding:0 8px;border-radius:3px;font-size:9pt}
.box{border:1.6px solid #000;flex:1;padding:4mm 4mm 3mm;overflow:hidden}
.form + .box{border-top:0}
.title{font-size:15.5pt;font-weight:900}
.sub{font-size:8.5pt;color:#667;margin:1mm 0 3mm}
.kpi{display:flex;gap:3mm;margin-bottom:2mm}
.k{flex:1;border-top:3px solid;padding-top:2mm}.k b{display:block;font-size:14.5pt;white-space:nowrap}.k span{font-size:7.8pt;color:#667;line-height:1.5;display:block}
.c0{border-color:#2f4a7a}.c1{border-color:#c89211}.c2{border-color:#5f7a3a}.c3{border-color:#b9544b}
h2{font-size:11.5pt;border-bottom:2.5px solid #2f4a7a;padding-bottom:1.2mm;margin:3.5mm 0 2.2mm}
.box>h2:first-child{margin-top:0}
.t{width:100%;border-collapse:collapse;table-layout:fixed;font-size:8.4pt;line-height:1.5}
.t th{background:#eef2e6;border:1px solid #d5d8cd;padding:1.5mm 2mm;text-align:left;font-size:8.2pt}
.t td{border:1px solid #d9dbe0;padding:1.6mm 2mm;vertical-align:middle;word-break:keep-all}
.tag{display:inline-block;color:#fff;border-radius:9px;padding:.3mm 2.2mm;font-size:7.6pt;font-weight:700;text-align:center;line-height:1.45}
.tag.a{background:#2f4a7a}.tag.b{background:#5f7a3a}.tag.c{background:#c89211}.tag.d{background:#b9544b}
.note{font-size:7.4pt;color:#6b7080;margin-top:1.5mm;line-height:1.6;word-break:keep-all}
.flow{display:flex;align-items:center;gap:1.5mm;margin-top:3mm}
.flow span{flex:1;text-align:center;border:1.5px solid #cfd5e3;border-radius:6px;padding:2.4mm 0;font-size:8.8pt;font-weight:800}
.flow span.g{background:#2f4a7a;border-color:#2f4a7a;color:#fff}.flow span.b{background:#e2eaf6;border-color:#2f4a7a}
.flow i{font-style:normal;color:#8890a3}
.use{display:flex;gap:2mm;align-items:flex-end;height:46mm;padding:0 1mm}.col{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%}.col em{font-style:normal;font-size:7.4pt;font-weight:700;color:#2f4a7a}.col i{display:block;width:100%;background:#2f4a7a;border-radius:2px 2px 0 0;margin:.6mm 0}.col span{font-size:7.6pt;font-weight:700}.col small{font-size:6.8pt;color:#6b7080}
.bars{display:flex;flex-direction:column;gap:1.8mm}
.br{display:flex;align-items:center;gap:3mm;font-size:8.4pt}.br span{width:48mm}.br div{flex:1;height:4.6mm;background:#eef0f4;border-radius:3px}.br i{display:block;height:100%;background:#2f4a7a;border-radius:3px}.br b{width:18mm;text-align:right}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:2.2mm}
.card{border:1px solid #d9dbe0;border-radius:5px;padding:2.2mm 3mm}.card b{color:#2f4a7a;font-size:8.8pt}.card p{font-size:8pt;line-height:1.55;margin-top:.8mm;word-break:keep-all}
.slot{border:1.5px dashed #c9a400;background:#fffbe6;border-radius:6px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1.5mm;text-align:center;padding:3mm;margin-bottom:2.5mm;font-size:8.5pt;color:#6b5600}
.slot b{font-size:10pt}.slot em{font-style:normal;font-size:7.4pt;color:#9a8300}
.log{background:#14171f;color:#d7e3d0;font-family:Consolas,"Malgun Gothic",monospace;font-size:8pt;line-height:1.75;padding:3mm 4mm;border-radius:5px;white-space:pre-wrap}
figure{text-align:center;margin-top:2mm}figure img{max-width:100%;border:1px solid #d9dbe0;border-radius:4px}
figcaption{font-size:7.5pt;color:#6b7080;margin-top:.8mm}
.two{display:flex;gap:3mm}.two figure{flex:1;min-width:0}.two img{max-height:44mm}
.band2{background:#e2eaf6;border-bottom:1px solid #000;margin:-4mm -4mm 3mm;text-align:center;font-weight:900;padding:1mm;font-size:11pt}
.sign{text-align:center;font-size:9.5pt;line-height:2;margin-top:2mm}
"""
doc = "<!doctype html><html lang='ko'><head><meta charset='utf-8'><style>" + CSS + "</style></head><body>" + "".join(
    f"<div class='page'>{p}<div class='num'>- {i} -</div></div>" for i, p in enumerate(pages, 1)) + "</body></html>"
(HERE / "report.html").write_text(doc, encoding="utf-8")

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 794, "height": 1123})
    pg.goto((HERE / "report.html").as_uri())
    pg.wait_for_timeout(800)
    over = pg.evaluate("""() => [...document.querySelectorAll('.box')].map((b,i)=>[i+1, b.scrollHeight-b.clientHeight])""")
    print("넘침(px, 쪽별):", over)
    pg.pdf(path=str(HERE / "11월_활동보고서.pdf"), format="A4", print_background=True)
    shots = HERE / "preview"; shots.mkdir(exist_ok=True)
    for i, el in enumerate(pg.query_selector_all(".page"), 1):
        el.screenshot(path=str(shots / f"p{i}.png"))
    b.close()
print("완료:", HERE / "11월_활동보고서.pdf")
