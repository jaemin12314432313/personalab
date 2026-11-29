"""휴리스틱 평가 에이전트: 기록 재구성, 프롬프트 입력, 응답 검사, 집계. LLM은 호출하지 않는다."""

from types import SimpleNamespace

import pytest

from app.core.config import (
    DROP_REASONS,
    HEURISTIC_CRITERIA,
    HEURISTIC_DROP_REASON_KO,
    HEURISTIC_LABELS,
)
from app.services import heuristic


def log(turn, action, target=None, reason=None, drop_reason=None):
    return SimpleNamespace(
        turn=turn, action=action, target=target, reason=reason, drop_reason=drop_reason
    )


def screen(label, elements=(), description=""):
    return {"label": label, "description": description, "elements": list(elements)}


BUTTON = {"kind": "button", "type": "", "text": "다음"}
FIELD = {"kind": "input", "type": "email", "text": "학교 이메일 *"}


def journey():
    evidence = [
        (0, screen("시작", [BUTTON], "Plani 일정 앱"), {}),
        (1, screen("정보 입력", [FIELD, FIELD, BUTTON], "회원 정보를 입력해 주세요"), {}),
        (2, screen("정보 입력", [FIELD, FIELD, BUTTON], "회원 정보를 입력해 주세요"), {}),
        (3, screen("정보 입력", [FIELD, BUTTON], "회원 정보를 입력해 주세요"), {}),
    ]
    logs = [
        log(0, "click", "다음", "시작하려고 눌렀다"),
        log(1, "fill", "학교 이메일 *", "필수 항목부터 채운다"),
        log(2, "fill", "비밀번호 *", "다음 칸을 채운다"),
        log(3, "stop", None, None, "MAX_TURNS"),  # 시스템 종료 표시: 평가 입력에서 뺀다
    ]
    return heuristic.build_journey(evidence, logs)


def valid_output(screens):
    ids = [s["id"] for s in screens]
    criteria = {
        key: {
            "label": "보통",
            "evidence": f"{ids[0]} 화면에서 확인했다",
            "importance": "중간",
            "importance_reason": "이 사람에게는 보통 중요하다",
        }
        for key in HEURISTIC_CRITERIA
    }
    return {
        "criteria": criteria,
        "complete": "예",
        "complete_reason": "입력이 많아도 끝까지 해 볼 것 같다",
        "drop_screen": "",
        "drop_reason": "",
        "opinions": {
            "screen_comments": [{"screen": ids[0], "comment": "처음 화면이 깔끔했다"}],
            "liked": "설명이 간단했다",
            "disliked": "입력칸이 많았다",
            "suggestion": "필수만 먼저 받으면 좋겠다",
        },
    }


def test_constants_match_the_fixed_eight_drop_reasons():
    assert tuple(HEURISTIC_DROP_REASON_KO) == DROP_REASONS
    assert len(HEURISTIC_CRITERIA) == 8
    assert all(name and desc for name, desc in HEURISTIC_CRITERIA.values())


def test_prompt_lists_every_criterion_and_reason():
    for name, desc in HEURISTIC_CRITERIA.values():
        assert f"{name}: {desc}" in heuristic.SYSTEM
    for code in DROP_REASONS:
        assert code in heuristic.SYSTEM


def test_journey_merges_same_screen_and_drops_system_end_rows():
    screens = journey()
    assert [(s["id"], s["label"]) for s in screens] == [("V1", "시작"), ("V2", "정보 입력")]
    assert [a["action"] for a in screens[1]["actions"]] == ["fill", "fill"]  # stop 행은 없다
    assert all(a["action"] != "stop" for s in screens for a in s["actions"])


def test_render_counts_facts_by_code_and_hides_observations():
    text = heuristic.render_journey("회원가입을 완료한다", journey())
    assert "이 사용자가 지나간 화면: 2개" in text
    assert "입력 요소 합계 2개" in text  # 첫 방문 기준의 화면 요소만 센다(화면 2개)
    assert "[V2] 정보 입력" in text
    assert "시스템 종료" not in text and "MAX_TURNS" not in text
    assert "관찰" not in text  # 탐색 에이전트의 관찰은 평가 입력에 넣지 않는다


def test_check_eval_accepts_a_valid_answer():
    screens = journey()
    assert heuristic.check_eval(valid_output(screens), screens) is None


@pytest.mark.parametrize(
    "mutate,expected",
    [
        (lambda o: o["criteria"].pop("h8"), "기준 누락"),
        (lambda o: o["criteria"]["h1"].update(label="훌륭함"), "정해진 값이 아님"),
        (
            lambda o: o["criteria"]["h1"].update(evidence="근거가 있다"),
            "화면 id나 화면 이름이 없음",
        ),
        (lambda o: o.update(complete_reason="PRIVACY"), "문장이 아님"),
        (
            lambda o: o.update(complete="아니오", drop_screen="V9", drop_reason="PRIVACY"),
            "흐름에 없음",
        ),
        (
            lambda o: o.update(complete="아니오", drop_screen="V2", drop_reason="PRICEY"),
            "8개 카테고리 밖",
        ),
        (lambda o: o.update(drop_reason="PRIVACY"), "채워짐"),
        (lambda o: o["opinions"].update(screen_comments=[]), "한마디가"),
        (lambda o: o["opinions"].update(liked=""), "비어 있는 칸"),
    ],
)
def test_check_eval_rejects_invalid_answers(mutate, expected):
    screens = journey()
    out = valid_output(screens)
    mutate(out)
    assert expected in heuristic.check_eval(out, screens)


def test_not_judged_and_absence_evidence_need_no_screen_id():
    screens = journey()
    out = valid_output(screens)
    out["criteria"]["h1"].update(label="판단불가", evidence="입력에 정보가 없어 알 수 없다")
    out["criteria"]["h3"].update(label="나쁨", evidence="모든 화면에 뒤로가기가 없다")
    assert heuristic.check_eval(out, screens) is None


def test_summary_fills_every_criterion_and_label():
    screens = journey()
    good = valid_output(screens)
    good["criteria"]["h2"]["label"] = "좋음"
    records = [
        heuristic.record_of(1, screens, good),
        heuristic.record_of(2, screens, valid_output(screens)),
    ]
    summary = heuristic.summarize(records)
    assert set(summary) == set(HEURISTIC_CRITERIA)
    assert all(set(v) == set(HEURISTIC_LABELS) for v in summary.values())
    assert summary["h2"]["좋음"] == 1 and summary["h2"]["보통"] == 1
    assert summary["h1"]["보통"] == 2
    assert heuristic.summarize([])["h1"]["좋음"] == 0


def test_record_keeps_screen_labels_so_ids_can_be_resolved():
    screens = journey()
    record = heuristic.record_of(7, screens, valid_output(screens))
    assert record["persona_id"] == 7
    assert record["screens"] == [{"id": "V1", "label": "시작"}, {"id": "V2", "label": "정보 입력"}]


# ── 러너 연결과 저장·응답 (DB·LLM 없이 모의 객체로) ─────────────────────────────


def test_evaluate_heuristic_builds_record_from_stored_rows(monkeypatch):
    import asyncio

    from app.services import runner

    async def fake_evidence(session, run_id, persona_id):
        assert (run_id, persona_id) == (3, 5)
        return [
            (0, screen("시작", [BUTTON], "Plani"), {}),
            (1, screen("정보 입력", [FIELD], ""), {}),
        ]

    async def fake_logs(session, run_id, persona_id):
        return [log(0, "click", "다음", "시작한다"), log(1, "stop", None, None, "MAX_TURNS")]

    seen = {}

    def fake_evaluate(card_text, task, screens):
        seen.update(card=card_text, task=task, ids=[s["id"] for s in screens])
        return valid_output(screens)

    monkeypatch.setattr(runner.workflow_repo, "evidence_rows", fake_evidence)
    monkeypatch.setattr(runner.run_repo, "list_ai_act_logs", fake_logs)
    monkeypatch.setattr(runner.heuristic, "evaluate", fake_evaluate)
    record = asyncio.run(
        runner.evaluate_heuristic(None, 3, SimpleNamespace(id=5), "21세 대학생", "회원가입")
    )
    assert seen == {"card": "21세 대학생", "task": "회원가입", "ids": ["V1", "V2"]}
    assert record["persona_id"] == 5
    assert record["screens"][1] == {"id": "V2", "label": "정보 입력"}
    assert record["complete"] == "예"


def test_evaluate_heuristic_skips_a_person_with_no_recorded_screens(monkeypatch):
    import asyncio

    from app.services import runner

    async def none(*_args):
        return []

    def must_not_call(*_args):
        raise AssertionError("기록이 없으면 LLM을 호출하지 않는다")

    monkeypatch.setattr(runner.workflow_repo, "evidence_rows", none)
    monkeypatch.setattr(runner.run_repo, "list_ai_act_logs", none)
    monkeypatch.setattr(runner.heuristic, "evaluate", must_not_call)
    assert asyncio.run(runner.evaluate_heuristic(None, 1, SimpleNamespace(id=1), "", "")) is None


def _persist(monkeypatch, heuristic_data):
    import asyncio

    from app.services import runner

    saved = {}

    async def fake_save(session, study_id, run_id, data):
        saved.update(data)

    monkeypatch.setattr(runner.workflow_repo, "save_run_meta", fake_save)
    sink = SimpleNamespace(snapshot=lambda: {"calls": 3})
    run = SimpleNamespace(mode="act", study_id=1, id=2)
    meta = {"engine": "llm", "model": "m", "prompt_rev": "r"}
    asyncio.run(runner.persist_run_meta(None, run, meta, sink, 0, heuristic_data))
    return saved


def test_persist_run_meta_keeps_heuristic_inside_existing_json(monkeypatch):
    data = {"rev": "x", "results": [], "failed_personas": 0}
    assert _persist(monkeypatch, data)["heuristic"] == data
    assert "heuristic" not in _persist(monkeypatch, None)  # 평가하지 않은 실행은 키 자체가 없다


def test_from_run_meta_returns_none_when_never_evaluated():
    assert heuristic.from_run_meta(None) is None
    assert heuristic.from_run_meta({"engine": "rule"}) is None


def test_from_run_meta_builds_api_shape_with_full_summary():
    screens = journey()
    record = heuristic.record_of(9, screens, valid_output(screens))
    out = heuristic.from_run_meta(
        {"heuristic": {"rev": "log-nn-v0.3", "results": [record], "failed_personas": 2}}
    )
    assert out.rev == "log-nn-v0.3" and out.failed_personas == 2
    assert [c.key for c in out.criteria] == list(HEURISTIC_CRITERIA)
    assert out.results[0].persona_id == 9
    assert out.summary["h1"]["보통"] == 1 and out.summary["h1"]["좋음"] == 0
    assert out.results[0].criteria["h8"].label == "보통"


def test_response_model_rejects_values_outside_the_fixed_sets():
    screens = journey()
    bad = valid_output(screens)
    bad["criteria"]["h1"]["label"] = "훌륭함"
    record = heuristic.record_of(1, screens, bad)
    with pytest.raises(ValueError):
        heuristic.from_run_meta({"heuristic": {"rev": "x", "results": [record]}})
