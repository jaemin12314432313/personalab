"""P003 한 명을 실제 에이전트 + 판정 프롬프트로 한 번 돌려 슬라이드용 예시를 만든다. AI 호출 최대 약 7~10회."""
import asyncio
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path("C:/personalab-main/personalab-main")
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "backend" / "scripts"))
import persona_effect_experiment as ex  # noqa: E402  (site_bundle, TASK, MAX_TURNS 재사용)
from app.services import browser, flow_eval  # noqa: E402
from app.services.llm import start_usage  # noqa: E402

OUT = Path("C:/Users/Gamer/AppData/Local/Temp/claude/23919210cfa8e347/5ca94270-29a1-4287-b323-7057c09cfe94/scratchpad/example_run_p004.json")
MAX_CALLS = 12

card = pd.read_csv(ROOT / "data/persona_engine/outputs/panel_univ_n100_seed42.csv", encoding="utf-8-sig")
card = card[card.persona_id == "P004"].iloc[0].card_text

usage = start_usage()
calls = 0


def decide(persona, task, screen, image, history):
    global calls
    if usage.calls >= MAX_CALLS:
        raise SystemExit("호출 한도 도달")
    return browser.decide_browser(persona, task, screen, image, history)


trace, evidence = [], []


async def save(turn, screen, image, action, row):
    s = {k: v for k, v in screen.items() if k != "image"}
    trace.append({"turn": turn, "screen_label": screen.get("label"), "url": screen.get("url"),
                  "n_elements": len(screen.get("elements") or []), "action": action, "row": row})
    evidence.append({"turn": turn, "screen": s, "action": action})


async def cancelled():
    return False


async def main():
    await browser.explore(ex.site_bundle(), {"viewport": "desktop", "goal_url": "/S05.html"}, {"card_text": card},
                          ex.TASK, ex.MAX_TURNS, save, cancelled, decide=decide, tolerate_blocked=False, allow_revisit=True)
    flow = flow_eval.build_flow(ex.TASK, evidence)
    result = flow_eval.evaluate_flow(card, flow) if flow else None
    OUT.write_text(json.dumps({"persona": "P004", "task": ex.TASK, "trace": trace, "flow_eval": result,
                               "usage": {"calls": usage.calls, "input_tokens": usage.input_tokens, "output_tokens": usage.output_tokens}},
                              ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print("calls", usage.calls, "in", usage.input_tokens, "out", usage.output_tokens, "turns", len(trace))


asyncio.run(main())
