"""탐색 에이전트(실제 브라우저)를 정적 HTML에서 돌려 사람별 탐색 기록을 저장한다.

평가 에이전트(evaluate_logs.py)가 읽을 입력을 만드는 단계다. 실제 LLM을 호출한다.
(.env 의 LLM_API_KEY 와 ALLOW_PERSONA_TRANSMISSION=true 가 필요하다)

  호출 수만 확인:  python scripts/explore_logs.py --dry-run
  실제 실행:       python scripts/explore_logs.py --n 6 --max-turns 6

백엔드 가상환경으로 실행한다:  backend/.venv/Scripts/python.exe data/ux_eval/scripts/explore_logs.py
"""
import argparse
import asyncio
import base64
import csv
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]                    # data/ux_eval
REPO = ROOT.parents[1]
sys.path.insert(0, str(REPO / "backend"))
# 크로미움 설치 위치 (백엔드 기본 경로에 없으면 사용자 playwright 폴더를 쓴다)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"))

PANEL_DIR = REPO / "data" / "persona_engine" / "outputs"
DEFAULT_MIX = "univ:2,30s_office:1,40s_all:1,60plus:2"       # 연령·직업이 다른 사람을 섞어 카드 차이를 본다
DEFAULT_TASK = "Plani에 회원가입을 완료한다"
DEFAULT_INTRO = "Plani — 시간표와 과제 마감을 한곳에서 관리하는 대학생 일정 앱"


def pick_personas(mix: str) -> list[dict]:
    """패널마다 앞에서 n명씩 고른다. 같은 입력이면 같은 사람이 뽑힌다."""
    out = []
    for part in mix.split(","):
        name, count = part.split(":")
        path = PANEL_DIR / f"panel_{name}_n100_seed42.csv"
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))[: int(count)]
        for r in rows:
            out.append({"panel": name, **{k: r[k] for k in ("persona_id", "age", "sex", "job_group", "ps_grade", "da_grade", "card_text")}})
    return out


def load_source(folder: Path, entry: str) -> dict:
    files = [{"path": p.name, "data": base64.b64encode(p.read_bytes()).decode()}
             for p in sorted(folder.iterdir()) if p.is_file()]
    return {"kind": "html", "files": files, "entry": entry}


async def run_one(browser, source, scope, persona, task, max_turns) -> dict:
    steps = []

    async def save(turn, screen, image, action, row):
        steps.append({
            "turn": turn,
            "screen_id": screen["id"],
            "screen_label": screen["label"],
            "description": " ".join(screen["description"].split())[:800],
            "elements": [{"kind": e["kind"], "type": e.get("type", ""), "text": e["text"]} for e in screen["elements"]],
            "action": action,
            "row": row,
        })

    async def cancelled():
        return False

    result = {"persona": {k: v for k, v in persona.items() if k != "card_text"}, "card_text": persona["card_text"],
              "status": "ok", "error": None}
    try:
        await browser.explore(source, scope, persona, task, max_turns, save, cancelled)
    except (browser.BrowserError, Exception) as exc:           # 한 명이 실패해도 나머지는 계속
        result["status"], result["error"] = "fail", f"{type(exc).__name__}: {exc}"
    result["steps"] = steps
    return result


async def main():
    ap = argparse.ArgumentParser(description="탐색 에이전트를 샘플 HTML에서 돌려 사람별 탐색 기록을 저장한다.")
    ap.add_argument("--html", default=str(ROOT / "samples" / "signup_html"))
    ap.add_argument("--entry", default="S01.html")
    ap.add_argument("--goal", default="/S05.html", help="목표 화면 주소(/로 시작하면 같은 사이트 안 경로)")
    ap.add_argument("--task", default=DEFAULT_TASK)
    ap.add_argument("--intro", default=DEFAULT_INTRO)
    ap.add_argument("--mix", default=DEFAULT_MIX, help="패널:인원,패널:인원 (예: univ:2,60plus:2)")
    ap.add_argument("--n", type=int, default=None, help="앞에서 n명만 사용 (미지정이면 mix 전체)")
    ap.add_argument("--max-turns", type=int, default=6)
    ap.add_argument("--dry-run", action="store_true", help="호출 없이 인원·최대 호출 수만 출력")
    a = ap.parse_args()

    personas = pick_personas(a.mix)[: a.n]
    print(f"페르소나 {len(personas)}명 · 최대 {a.max_turns}턴 → LLM 호출 최대 {len(personas) * a.max_turns}회(재시도 제외)")
    for p in personas:
        print(f"  {p['panel']:>10} {p['persona_id']} {p['age']}세 {p['sex']} {p['job_group']}")
    if a.dry_run:
        return

    from app.core.config import settings
    from app.services import browser
    from app.services.llm import require_persona_transmission, start_usage
    require_persona_transmission()                             # 카드를 외부 모델로 보내도 되는지(.env) 확인
    sink = start_usage()
    source = load_source(Path(a.html), a.entry)
    scope = {"viewport": "desktop", "goal_url": a.goal}
    task = f"{a.task}\n제품 소개: {a.intro}"

    results, t0 = [], time.time()
    async with browser.shared_browser():
        for i, p in enumerate(personas, 1):
            r = await run_one(browser, source, scope, p, task, a.max_turns)
            results.append(r)
            end = r["steps"][-1]["row"] if r["steps"] else None
            print(f"{i}/{len(personas)} {p['persona_id']} {r['status']} 턴 {len(r['steps'])} "
                  f"끝: {(end or {}).get('action')} {(end or {}).get('drop_reason') or ''} {r['error'] or ''}", flush=True)
            if r["status"] == "fail" and i >= 3 and all(x["status"] == "fail" for x in results[-3:]):
                print("연속 3명 실패로 중단합니다 (크레딧 보호).")
                break

    model = settings.llm_model
    out_dir = ROOT / "outputs" / f"explore_{Path(a.html).name}_n{len(results)}_{model}"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "logs.jsonl", "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    run = {"html": Path(a.html).name, "entry": a.entry, "goal": a.goal, "task": a.task, "model": model,
           "max_turns": a.max_turns, "n": len(results), "usage": sink.snapshot(),
           "seconds": round(time.time() - t0)}
    (out_dir / "run.json").write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"사용량: {sink.snapshot()} · {run['seconds']}초\n-> {out_dir.relative_to(REPO)}/")


if __name__ == "__main__":
    asyncio.run(main())
