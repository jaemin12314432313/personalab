"""평가 프롬프트, 응답 JSON 스키마, 응답 검증."""
import re

from . import config as C

_criteria = "\n".join(f"{i}. {name}: {desc}" for i, (name, desc) in enumerate(C.CRITERIA.values(), start=1))
_reasons = "\n".join(f"- {code}: {ko}" for code, ko in C.DROP_REASON_KO.items())

SYSTEM = f"""너는 아래 페르소나의 사용자로서, 과제를 수행하는 화면 흐름을 평가한다. 입력은 화면 전체의 구조 요약(화면 이름, 문구, 입력 필드, 클릭 가능 요소, 화면 연결)이다.
아래 기준마다 좋음/보통/나쁨/판단불가 중 하나의 라벨을 입력에서 확인되는 사실로만 판단하여 고르고, 근거 문장을 쓴다. 근거에는 해당 화면의 id(예: S02)를 적는다.
흐름 전체에 관한 근거는 '전체 흐름'이라고 적고, 관련 화면 id가 있으면 함께 적는다. 어느 화면에도 없는 요소를 근거로 들 때는 '모든 화면에 ○○이 없다'처럼 '모든 화면'이라고 쓴다.
[자동 집계] 줄은 코드로 센 사실이다. 버튼 유무, 입력 필드 수, 단계 수는 이 줄을 그대로 따르고 다르게 말하지 않는다.
있어야 할 요소가 입력에 분명히 없다면 '나쁨', 입력에 정보 자체가 없어서 알 수 없는 것(속도, 색, 글자 크기, 배치)은 추측하지 말고 '판단불가'로 쓴다.
라벨과 별개로, 이 페르소나에게 그 기준이 얼마나 중요한지(높음/중간/낮음)와 이유를 페르소나의 특성에 근거해 쓴다.
마지막으로 이 페르소나 입장에서 과제를 끝까지 할 것인지 여부(예/아니오)와 그 이유를 페르소나의 말투로 한두 문장 쓴다(코드만 쓰지 않는다). 완주 여부는 평가 라벨과 따로 판단한다. 불편한 점이 있다는 것과 그만둔다는 것은 다르다. 이 페르소나는 과제를 하려고 이 흐름을 시작했다. 카드에 적힌 성향(새 앱 적응, 개인정보에 대한 태도, 돈을 쓰는 태도)으로 볼 때 정말 그만둘 정도인지 판단한다.
'아니오'면 그만둘 화면의 id와 이탈 이유를 아래 8개 중 하나로 고른다. '예'면 두 칸을 빈 문자열로 둔다.

끝으로 이 페르소나의 말투로 의견을 쓴다. 기억에 남는 화면 1~3개에 대한 한마디(화면 id 포함), 좋았던 점, 불편했던 점, 바꿨으면 하는 점이다. 화면에 있는 사실에 근거하고, 입력에 없는 기능이나 화면을 지어내지 않는다. 좋았던 점이 없으면 없다고 쓴다.

평가 기준
{_criteria}

이탈 이유
{_reasons}

반드시 지정된 JSON 형식으로만 답한다."""

_criterion = {
    "type": "object",
    "properties": {
        "label": {"type": "string", "enum": C.LABELS},
        "evidence": {"type": "string"},
        "importance": {"type": "string", "enum": C.IMPORTANCE},
        "importance_reason": {"type": "string"},
    },
    "required": ["label", "evidence", "importance", "importance_reason"],
}
SCHEMA = {
    "type": "object",
    "properties": {
        "criteria": {"type": "object", "properties": {k: _criterion for k in C.CRITERIA},
                     "required": list(C.CRITERIA)},
        "complete": {"type": "string", "enum": C.COMPLETE},
        "complete_reason": {"type": "string"},
        "drop_screen": {"type": "string"},
        "drop_reason": {"type": "string", "enum": ["", *C.DROP_REASONS]},
        "opinions": {
            "type": "object",
            "properties": {
                "screen_comments": {"type": "array", "items": {
                    "type": "object",
                    "properties": {"screen": {"type": "string"}, "comment": {"type": "string"}},
                    "required": ["screen", "comment"]}},
                "liked": {"type": "string"},
                "disliked": {"type": "string"},
                "suggestion": {"type": "string"},
            },
            "required": ["screen_comments", "liked", "disliked", "suggestion"],
        },
    },
    "required": ["criteria", "complete", "complete_reason", "drop_screen", "drop_reason", "opinions"],
}


def build_contents(card_text: str, flow_text: str) -> list[str]:
    return [f"[페르소나]\n{card_text}", f"[화면 흐름]\n{flow_text}"]


# ── 탐색 기록 입력판 (log-v0.1) ─────────────────────────────────────────
# 위 SYSTEM(화면 흐름 전체 요약을 읽는 v0.6)은 그대로 두고, 첫 문장만 바꿔
# '이 사람이 실제로 지나간 화면과 행동 기록'을 평가하게 한다. 기준·라벨·완주·이탈·의견 규칙은 같다.
_FLOW_INPUT = "입력은 화면 전체의 구조 요약(화면 이름, 문구, 입력 필드, 클릭 가능 요소, 화면 연결)이다."
_LOG_INPUT = ("입력은 이 사용자가 실제로 지나간 화면과 그때 한 행동의 기록이다(화면 이름, 문구, 입력 필드와 클릭 가능 요소, "
              "선택한 행동과 그 이유). 기록에 없는 화면은 이 사용자가 본 적이 없으므로 평가하지 않고, "
              "'있어야 할 요소가 없다'는 판단도 이 사용자가 본 화면 안에서만 한다. 기록에 있는 이 사용자의 행동 이유는 "
              "그 사람이 직접 남긴 말이며, 화면의 사실과 구분해서 참고한다. '시스템 종료'는 탐색 도구가 턴 한도 등으로 "
              "끊은 것이지 사용자가 그만둔 것이 아니므로, 이를 이탈이나 완주 실패의 근거로 쓰지 않는다.")
assert _FLOW_INPUT in SYSTEM, "SYSTEM 문구가 바뀌었다: 탐색 기록 입력판의 치환 문장을 맞추세요"
SYSTEM_LOG = SYSTEM.replace(_FLOW_INPUT, _LOG_INPUT).replace("(예: S02)", "(예: V2)")
PROMPT_VERSION_LOG = "log-v0.1"
_criteria_nn = "\n".join(f"{i}. {name}: {desc}" for i, (name, desc) in enumerate(C.CRITERIA_NN.values(), start=1))
assert _criteria in SYSTEM_LOG, "기준 목록 치환 위치를 찾지 못했다"
SYSTEM_LOG_NN = SYSTEM_LOG.replace(_criteria, _criteria_nn)    # 닐슨 10개 기준판
PROMPT_VERSION_LOG_NN = "log-nn-v0.2"


def make_schema(criteria: dict) -> dict:
    """기준 목록이 다른 응답 스키마 (닐슨 10개 등)."""
    import copy
    s = copy.deepcopy(SCHEMA)
    s["properties"]["criteria"] = {"type": "object", "properties": {k: _criterion for k in criteria},
                                   "required": list(criteria)}
    return s


def check_eval(out: dict, flow: dict, criteria: dict | None = None) -> str | None:
    """응답을 그대로 믿지 않는다 (CLAUDE.md). 문제가 있으면 이유를, 없으면 None -> call_llm이 다시 묻는다."""
    ids = {s["id"] for s in flow["screens"]}
    names = {s["label"] for s in flow["screens"]}
    crit = out.get("criteria") or {}
    for key, (name, _) in (criteria or C.CRITERIA).items():
        c = crit.get(key)
        if not isinstance(c, dict):
            return f"기준 누락: {name}"
        if c.get("label") not in C.LABELS or c.get("importance") not in C.IMPORTANCE:
            return f"{name}: 라벨 또는 중요도가 정해진 값이 아님"
        if not str(c.get("evidence", "")).strip() or not str(c.get("importance_reason", "")).strip():
            return f"{name}: 근거 또는 중요도 이유가 비어 있음"
        absent = c["label"] == "나쁨" and re.search(C.ABSENCE_PATTERN, c["evidence"])   # '○○이 없다'는 화면을 못 짚는다
        if c["label"] != C.NOT_JUDGED and not absent and not any(x in c["evidence"] for x in ids | names | set(C.FLOW_REFS)):
            return f"{name}: 근거에 화면 id나 화면 이름이 없음 (입력에서 확인한 사실인지 알 수 없음)"
    if out.get("complete") not in C.COMPLETE:
        return "완주 여부가 없음"
    reason = str(out.get("complete_reason", "")).strip()
    bare = re.sub("|".join([*C.DROP_REASONS, "이탈 이유", "완주 여부", r"[:：\s]"]), "", reason)   # 코드를 문장인 척 쓴 응답
    if len(bare) < C.MIN_REASON_CHARS or not re.search("[가-힣]", bare):
        return "완주 이유가 문장이 아님 (코드나 한두 단어만 씀)"
    if out["complete"] == "아니오":
        if out.get("drop_screen") not in ids:
            return "그만둘 화면 id가 흐름에 없음"
        if out.get("drop_reason") not in C.DROP_REASONS:
            return "이탈 이유가 8개 카테고리 밖"
    elif out.get("drop_screen") or out.get("drop_reason"):
        return "완주하는데 이탈 화면·이유가 채워짐"
    op = out.get("opinions") or {}
    sc = op.get("screen_comments") or []
    lo, hi = C.SCREEN_COMMENTS
    if not lo <= len(sc) <= hi:
        return f"화면별 한마디가 {lo}~{hi}개가 아님"
    if any(c.get("screen") not in ids or not re.search("[가-힣]", str(c.get("comment", ""))) for c in sc):
        return "화면별 한마디의 화면 id가 흐름에 없거나 내용이 비어 있음"
    if any(not re.search("[가-힣]", str(op.get(k, ""))) for k in ("liked", "disliked", "suggestion")):
        return "좋았던 점·불편했던 점·개선 제안 중 비어 있는 칸이 있음"
    return None
