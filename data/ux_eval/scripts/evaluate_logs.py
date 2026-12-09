"""평가 에이전트: 탐색 에이전트가 남긴 기록(explore_logs.py 결과)을 7개 기준으로 평가한다.

  프롬프트만 보기:  python scripts/evaluate_logs.py --logs outputs/explore_xxx --dry-run
  실제 실행:        python scripts/evaluate_logs.py --logs outputs/explore_xxx

백엔드 가상환경으로 실행한다 (.env 의 키와 ALLOW_PERSONA_TRANSMISSION=true 필요).
탐색 에이전트의 '관찰'은 평가 입력에 넣지 않고, 끝난 뒤 대조표에서만 나란히 놓는다.
"""
import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import config as C                                              # noqa: E402
from src.logs import pseudo_flow, render_log, visited_screens            # noqa: E402
from src.prompt import (PROMPT_VERSION_LOG, PROMPT_VERSION_LOG_NN, SYSTEM_LOG, SYSTEM_LOG_NN,   # noqa: E402
                        build_contents, check_eval, make_schema)


def explore_end(steps: list[dict]) -> tuple[str, str]:
    """탐색 쪽 결과: (끝난 방식, 이탈 코드). 마지막 행 기준."""
    last = next((s["row"] for s in reversed(steps) if s.get("row")), None) or {}
    return last.get("action") or "-", last.get("drop_reason") or ""


def explore_issues(steps: list[dict]) -> list[dict]:
    out = []
    for s in steps:
        for o in (s.get("action") or {}).get("observations") or []:
            if o.get("polarity") == "issue":
                out.append({"screen": s["screen_label"], **o})
    return out


def main():
    ap = argparse.ArgumentParser(description="탐색 기록을 7개 기준으로 평가한다.")
    ap.add_argument("--logs", required=True, help="explore_logs.py 출력 폴더(logs.jsonl 이 있는 곳)")
    ap.add_argument("--criteria", choices=("nn", "v7"), default="nn", help="nn: 닐슨 10대 휴리스틱(기본) / v7: 기존 7개")
    ap.add_argument("--dry-run", action="store_true", help="첫 사람의 프롬프트만 출력, 호출 안 함")
    a = ap.parse_args()

    criteria, system, version = ((C.CRITERIA_NN, SYSTEM_LOG_NN, PROMPT_VERSION_LOG_NN) if a.criteria == "nn"
                                 else (C.CRITERIA, SYSTEM_LOG, PROMPT_VERSION_LOG))
    schema = make_schema(criteria)
    logs_dir = Path(a.logs)
    run = json.loads((logs_dir / "run.json").read_text(encoding="utf-8"))
    people = [json.loads(line) for line in (logs_dir / "logs.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    people = [p for p in people if p["status"] == "ok" and p["steps"]]
    task = run["task"]
    if not people:
        sys.exit("평가할 탐색 기록이 없습니다.")

    if a.dry_run:
        p = people[0]
        scr = visited_screens(p["steps"])
        print("=== system ===\n" + SYSTEM_LOG + "\n\n=== contents ===\n" + "\n\n".join(build_contents(p["card_text"], render_log(task, scr))))
        print(f"\n(평가 대상 {len(people)}명이면 호출 {len(people)}회)")
        return

    from app.core.config import settings
    from app.services.llm import LLMError, call_llm, require_persona_transmission, start_usage
    require_persona_transmission()
    sink = start_usage()

    rows, t0 = [], time.time()
    for i, p in enumerate(people, 1):
        scr = visited_screens(p["steps"])
        flow = pseudo_flow(scr)
        row = {"persona": p["persona"], "screens": [s["label"] for s in scr],
               "explore_end": explore_end(p["steps"]), "explore_issues": explore_issues(p["steps"])}
        try:
            row["eval"] = call_llm(system, build_contents(p["card_text"], render_log(task, scr)), schema,
                                   lambda out, f=flow: check_eval(out, f, criteria))
            row["status"] = "ok"
        except LLMError as exc:                                          # 한 명 실패해도 나머지는 계속
            row["eval"], row["status"] = None, f"fail: {exc}"
        rows.append(row)
        print(f"{i}/{len(people)} {p['persona']['persona_id']} {row['status']}", flush=True)
        if len(rows) >= 3 and all(r["status"] != "ok" for r in rows[-3:]):
            print("연속 3명 실패로 중단합니다 (크레딧 보호).")
            break

    out_dir = logs_dir / f"eval_{version}"
    out_dir.mkdir(exist_ok=True)
    with open(out_dir / "results.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    meta = {"model": settings.llm_model, "prompt_version": version, "criteria": a.criteria, "n": len(rows),
            "usage": sink.snapshot(), "seconds": round(time.time() - t0)}
    (out_dir / "run.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "summary.md").write_text(summarize(rows, run, meta, criteria), encoding="utf-8")
    print(f"사용량: {meta['usage']} · {meta['seconds']}초\n-> {out_dir}/summary.md")


def summarize(rows, run, meta, criteria) -> str:
    ok = [r for r in rows if r["status"] == "ok"]
    L = [f"# 평가 에이전트 결과 (탐색 기록 입력): {run['html']}", "",
         f"- 과제: {run['task']} (목표 {run['goal']})",
         f"- 탐색: {run['model']} · 최대 {run['max_turns']}턴 · {run['n']}명 · 호출 {run['usage'].get('calls')}회",
         f"- 평가: {meta['model']} · 프롬프트 {meta['prompt_version']} · {len(ok)}/{len(rows)}명 성공 · 사용량 {meta['usage']}",
         "- 이 문서의 평가는 AI 페르소나의 응답이다 (Synthetic User Response). 실제 사용자 결과와 섞지 않는다.", "",
         "## 사람별 대조: 탐색의 결과·관찰 vs 평가의 판단", "",
         "| 사람 | 탐색이 끝난 방식 | 탐색이 남긴 문제 관찰 | 평가의 완주 판단 | 평가의 그만둘 화면·이유 | 평가 '나쁨' 기준 |",
         "|---|---|---|---|---|---|"]
    for r in ok:
        e, p = r["eval"], r["persona"]
        end = " ".join(x for x in r["explore_end"] if x)
        bad = ", ".join(criteria[k][0] for k, v in e["criteria"].items() if v["label"] == "나쁨") or "-"
        drop = f"{e['drop_screen']} / {e['drop_reason']}" if e["complete"] == "아니오" else "-"
        L.append(f"| {p['persona_id']} {p['age']}세 {p['job_group']} | {end} | {len(r['explore_issues'])}건 | "
                 f"{e['complete']} | {drop} | {bad} |")
    L += ["", "## 기준별 라벨 (사람 수)", "", "| 기준 | 좋음 | 보통 | 나쁨 | 판단불가 |", "|---|---|---|---|---|"]
    for k, (name, _) in criteria.items():
        c = Counter(r["eval"]["criteria"][k]["label"] for r in ok)
        L.append(f"| {name} | {c['좋음']} | {c['보통']} | {c['나쁨']} | {c['판단불가']} |")
    L += ["", "## 사람별 상세", ""]
    for r in ok:
        e, p = r["eval"], r["persona"]
        L += [f"### {p['persona_id']} · {p['age']}세 {p['sex']} {p['job_group']}",
              f"- 지나간 화면: {' → '.join(r['screens'])}",
              f"- 탐색이 남긴 문제 관찰: " + (" / ".join(f"{o['screen']}·{o['dimension']}·{o['severity']}: {o['note']}"
                                                  for o in r["explore_issues"][:4]) or "없음"),
              f"- 평가의 완주 판단: {e['complete']} — {e['complete_reason']}",
              "- 평가의 기준별 근거:"]
        for k, (name, _) in criteria.items():
            c = e["criteria"][k]
            L.append(f"  - {name} [{c['label']}] {c['evidence']}")
        o = e["opinions"]
        L += [f"- 의견: 좋았던 점 {o['liked']} / 불편했던 점 {o['disliked']} / 바꿨으면 {o['suggestion']}", ""]
    return "\n".join(L)


if __name__ == "__main__":
    main()
