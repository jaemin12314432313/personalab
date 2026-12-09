"""탐색 기록(explore_logs.py 결과) -> 평가 프롬프트 입력.

한 사람의 기록에서 '그 사람이 실제로 본 화면'만 모아 가짜 흐름(V1, V2, ...)을 만들고,
check_eval 이 근거의 화면 id 를 검사할 수 있게 한다. 탐색 에이전트가 남긴 '관찰(문제/좋은 점)'은
평가 입력에 넣지 않는다. 평가가 탐색의 의견을 따라 쓰지 않아야 둘을 서로 대조할 수 있다.
"""
import re

from . import config as C

INPUT_KINDS = ("input", "textarea", "select")
PROGRESS = re.compile(C.PROGRESS_PATTERN)


def _has(words, texts) -> bool:
    return any(w.lower() in t.lower() for w in words for t in texts)


def visited_screens(steps: list[dict]) -> list[dict]:
    """같은 화면을 여러 번 본 경우 하나로 묶고, 화면마다 그 화면에서 한 행동을 순서대로 단다.

    탐색의 화면 id 는 입력 여부까지 해시하므로, 같은 화면에 입력만 해도 id 가 바뀐다. 평가에서는
    화면 제목으로 묶는다. (같은 제목의 서로 다른 페이지가 있는 사이트에는 맞지 않는다)"""
    screens, index = [], {}
    for s in steps:
        row = s.get("row") or {}
        key = s["screen_label"]
        if key not in index:
            index[key] = len(screens)
            screens.append({"id": f"V{len(screens) + 1}", "label": s["screen_label"], "description": s["description"],
                            "elements": s["elements"], "actions": []})
        if row.get("action"):
            screens[index[key]]["actions"].append(row)
    return screens


def pseudo_flow(screens: list[dict]) -> dict:
    """check_eval 용: 화면 id 와 이름만 있으면 된다."""
    return {"screens": [{"id": s["id"], "label": s["label"]} for s in screens]}


def render_log(task: str, screens: list[dict]) -> str:
    elements = [e for s in screens for e in s["elements"]]
    texts = [e["text"] for e in elements] + [s["description"] for s in screens]
    inputs = sum(e["kind"] in INPUT_KINDS for s in screens for e in s["elements"])
    yn = lambda b: "있음" if b else "없음"
    buttons = [e["text"] for e in elements if e["kind"] in ("a", "button")]
    L = [f"과제: {task}",
         f"이 사용자가 지나간 화면: {len(screens)}개",
         f"[자동 집계] 지나간 화면의 입력 요소 합계 {inputs}개(화면마다 다시 센 값) · "
         f"뒤로/이전/취소 버튼 {yn(_has(C.EXIT_WORDS, buttons))} · 건너뛰기 버튼 {yn(_has(C.SKIP_WORDS, buttons))} · "
         f"소셜/간편 로그인 {yn(_has(C.SOCIAL_WORDS, texts))} · 도움말/문의 {yn(_has(C.HELP_WORDS, texts))} · "
         f"진행 단계 표시(예: 2/4) {yn(any(PROGRESS.search(t) for t in texts))}",
         ""]
    for s in screens:
        L.append(f"[{s['id']}] {s['label']}")
        if s["description"]:
            L.append(f"  - 화면 문구: {s['description'][:300]}")
        for e in s["elements"]:
            if e["kind"] in INPUT_KINDS:
                L.append(f"  - 입력 요소: {e['text']} ({e.get('type') or e['kind']})")
            else:
                L.append(f"  - 클릭 가능: [{e['text']}]")
        for a in s["actions"]:
            who = {"click": "클릭", "fill": "입력", "scroll": "스크롤", "abandon": "그만둠", "stop": "시스템 종료(사용자가 그만둔 것이 아님)",
                   "complete": "목표 도달"}.get(a["action"], a["action"])
            target = f" [{a['target']}]" if a.get("target") else ""
            why = f" — 이 사용자의 이유: {a['reason']}" if a.get("reason") else ""
            L.append(f"  - 이 사용자의 행동: {who}{target}{why}")
        L.append("")
    return "\n".join(L).rstrip()
