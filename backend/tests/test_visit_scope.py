"""개인의 방문 목적과 전체 기능 관찰 범위를 분리해도 보고서 근거는 보존한다."""

import json

import pytest

from app.services import browser, llm
from app.services.feature_plan import Visit, observation_scope


def setup_visit():
    names = ["사진으로 상품 등록", "등록 상품 상세 확인", "상품 삭제", "로그아웃"]
    review = {
        "selected": names,
        "inserted": names.copy(),
        "items": [{"name": "등록 상품 상세 확인", "condition": "저장 후"}],
    }
    source = {"site_map": {"feature_review": review}}
    scope = {"priorities": ["배송비 안내", *names]}
    task = (
        "전반 탐색 우선 확인할 항목: 배송비 안내; 사진으로 상품 등록; "
        "등록 상품 상세 확인 (진입 조건: 저장 후); 상품 삭제; 로그아웃"
        " 사용 상황: 판매할 과일을 올리고 결과를 확인해요."
    )
    return source, scope, task


def test_visit_keeps_selected_scope_and_manual_focus():
    source, scope, original = setup_visit()
    task = observation_scope(source, scope, original)
    assert task.startswith("전반 탐색 우선 확인할 항목: 배송비 안내 참여자 전체의 관찰 범위")
    assert "등록 상품 상세 확인 (진입 조건: 저장 후)" in task
    assert task.endswith("사용 상황: 판매할 과일을 올리고 결과를 확인해요.")
    assert all(name in task for name in scope["priorities"])
    assert observation_scope(source, scope, task) == task
    assert observation_scope({}, scope, original) == original
    assert observation_scope(source, scope, "별도 과제") == "별도 과제"
    visit = Visit(source, scope)
    assert visit.context(observing=True)["직접 지정한 미확인 항목"] == ["배송비 안내"]
    assert set(visit.context()["미확인"]) == set(scope["priorities"])
    observed = visit.observe({}, [], [], {"사진 첨부": True, "상품 저장": True}, 1)
    assert observed["사진으로 상품 등록"]["state"] == "confirmed"
    assert "사진으로 상품 등록" in visit.context(observing=True)["수행 확인"]
    assert "상품 삭제" in visit.context()["미확인"]


@pytest.mark.parametrize("lite", [False, True])
def test_no_personal_checklist_or_forced_completion(monkeypatch, lite):
    source, scope, original = setup_visit()
    visit = Visit(source, scope)
    task = observation_scope(source, scope, original)
    calls = []

    def capture(system, contents, schema, *args, **kwargs):
        calls.append((system, json.loads(contents[0]), schema))
        return {}

    monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(browser, "call_llm", capture)
    for personal in [True, False]:
        screen = {
            "id": "S",
            "elements": [{"id": "x", "text": "저장", "kind": "button", "in_view": True}],
            "feature_progress": visit.context(observing=personal),
            "scenario_progress": {"원래 방문 목적": "등록"},
        }
        with llm.run_usage() as sink:
            sink.sol_lite = lite
            browser.decide_browser({"card_text": "테스트"}, task, screen, "", [])
    (system, body, schema), (followup, check, followup_schema) = calls
    assert "미확인 기능을 우선" not in system
    assert "원래 방문 목적" in system and "포기" in system
    assert "상품 삭제" in body["task"]
    assert "미확인" not in body["feature_progress"]
    assert "상품 삭제" in check["feature_progress"]["미확인"]
    assert "미확인 기능을 우선" in followup
    assert schema == followup_schema
    assert "abandon" in schema["properties"]["action"]["enum"]


def test_test_product_context_requires_sandbox_photo_and_active_seller(monkeypatch):
    prompts = []

    def capture(system, contents, schema, *args, **kwargs):
        prompts.append(system)
        return {}

    monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
    monkeypatch.setattr(browser, "call_llm", capture)
    screen = {
        "id": "S",
        "elements": [{"id": "x", "text": "상품", "kind": "button", "in_view": True}],
        "test_gestures_allowed": True,
        "test_photo_ready": True,
        "scenario_progress": {
            "원래 방문 목적": "판매할 상품 등록",
            "사진 상태": "첨부함",
        },
    }
    for omit in ("test_photo_ready", "test_gestures_allowed", "scenario_progress", None):
        browser.decide_browser(
            {"card_text": "테스트"}, "판매", {k: v for k, v in screen.items() if k != omit}, "", []
        )
    assert ["가상 판매 상품" in system for system in prompts] == [False, False, False, True]
    assert all("삭제, 발송, 게시" in system for system in prompts)
    assert "과제와 앞서 정한 값은 유지" in prompts[-1]


@pytest.mark.parametrize(
    "name,label,text",
    [
        ("레시피 추천 확인", "레시피 추천", ["추천 레시피", "재료 목록"]),
        ("재료 위치 확인", "지도에서 재료 위치 확인", ["출발점 · 점포"]),
        ("가게 정보 확인", "가게정보", ["상호명", "영업시간"]),
    ],
)
def test_confirm_only_new_visible_tab_results(name, label, text):
    review = {"selected": [name], "items": [{"name": name, "label": label}]}
    source = {"site_map": {"feature_review": review}}
    click = [{"action": "click", "target": label}]
    screen = {"elements": [{"map_surface": True, "in_view": True}]}
    visit = Visit(source, {})
    result = visit.observe(screen, text, click, {}, 2)
    assert result[name]["state"] == "confirmed"
    assert not visit.context()["수행 확인"]
    visit = Visit(source, {})
    visit.observe(screen, text, [], {}, 1)
    assert visit.observe(screen, text, click, {}, 2)[name]["state"] == "attempted"
    if name == "재료 위치 확인":
        assert Visit(source, {}).observe({}, text, click, {}, 2)[name]["state"] == "attempted"
