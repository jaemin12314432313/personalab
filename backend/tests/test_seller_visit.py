"""실제 선택과 저장 근거를 대조한다. 모델 호출 없이 실행한다."""

from collections import Counter
from types import SimpleNamespace

import pytest

from app.services import browser, report, review_audit, review_views
from app.services.exploration_outcome import VisitProgress
from app.services.seller_visit import SellerVisit
from tests.test_browser_journey import pages
from tests.test_review_audit import fixture


def visit():
    return SellerVisit(
        {
            "audience": {"context": "처음 사용하는 판매자이며, 점포는 양동시장에 있습니다."},
            "priorities": ["상인 홈 사진으로 상품 등록", "상인 홈 등록 상품 확인"],
        }
    )


def observe(v, messages=(), clicked="", **extra):
    return v.observe(
        {"elements": [], **extra},
        list(messages),
        [{"action": "click", "target": clicked}] if clicked else [],
    )


def test_dependent_select_and_map_must_match_scenario():
    v = visit()
    options = [{"value": "a", "text": "부산 자갈치시장"}, {"value": "b", "text": "광주 양동시장"}]
    menu = dict(kind="select", options=options, selected_options=["a"])
    confirm = dict(id="ok", kind="button", text="선택 완료")
    key = "상황과 불일치해 확정할 수 없는 요소"
    assert observe(v, elements=[menu, confirm])[key] == ["ok"]
    menu["selected_options"] = ["b"]
    assert key not in observe(v, elements=[menu, confirm])
    observe(v, ["광주 양동시장"], "선택 완료")
    controls = [{"map_surface": True}, dict(confirm, text="이 위치로 등록하기")]
    assert observe(v, ["부산광역시 중구"], elements=controls)[key] == ["ok"]
    assert key not in observe(v, ["전남광주통합특별시 서구"], elements=controls)
    assert not SellerVisit({"focus": "책 목록과 요금 확인"}).pending


def test_can_finish_on_return_from_verified_detail_without_an_extra_round_trip():
    progress = VisitProgress()
    history = [{"action": "click"}]
    for name in ("home", "profile", "list"):
        progress.observe({"id": name}, history)
    assert not progress.observe(
        {"id": "detail", "dialog_label": "사과 상품 상세"}, history, detail_checked=True
    )
    assert progress.observe({"id": "list"}, history, detail_checked=True)
    assert not progress.observe({"id": "list"}, history, detail_checked=True)


def test_wrong_market_confirmation_is_not_an_available_model_action(monkeypatch):
    def model(system, contents, schema, check, **kwargs):
        assert "ok" not in schema["properties"]["target"]["enum"]
        assert check(dict(action="click", target="ok", observations=[]))
        return dict(action="abandon", drop_reason="NAVIGATION_LOST", observations=[])

    monkeypatch.setattr(browser, "call_llm", model)
    monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
    screen = {
        "elements": [{"id": "ok", "kind": "button", "in_view": True, "text": "선택 완료"}],
        "scenario_progress": {"상황과 불일치해 확정할 수 없는 요소": ["ok"]},
    }
    browser.decide_browser({"card_text": "가상"}, "탐색", screen, "", [])


@pytest.mark.parametrize("toast", [True, False])
def test_only_new_product_and_its_own_dialog_count(toast):
    v = visit()
    observe(v, ["광주 양동시장", "사장님 등록 상품 (1)", "배 상품 상세", "영업시간 미등록"])
    assert v.pending and "영업시간" in v.summary()
    v.observe(
        {"elements": []},
        ["'사과' AI 스캔 완료! 하단의 '상품 등록 완료'를 눌러 등록하세요."],
        [{"action": "click", "target": "사진 불러오기", "test_photo_attached": True}],
    )
    assert not v.saved
    observe(v, ["처리 중", "사장님 등록 상품 (1)", "배 상품 상세"], "상품 등록 완료")
    assert v.submitted and not v.saved
    if toast:
        observe(v, ["'사과' 상품이 등록되었습니다!"])
        assert v.saved and v.pending
    observe(
        v,
        ["사장님 등록 상품 (2)", "사과 상품 상세", "배 상품 상세"],
        elements=[{"text": "사과 상품 상세"}],
    )
    assert v.saved and v.pending
    observe(v, clicked="배 상품 상세", dialog_label="배 상품 상세")
    assert v.pending
    observe(v, clicked="사과 상품 상세", dialog_label="사과 상품 상세")
    assert v.pending
    observe(v, ["청송 사과 1kg", "판매가", "4,000원"], dialog_label="사과 상품 상세")
    assert not v.pending and "동일 상품 상세 확인" in v.summary()
    observe(
        v,
        ["상호명", "영업시간", "08:00 - 18:00"],
        clicked="가게정보",
        dialog_label="사과 상품 상세",
    )
    assert "가게 정보 확인" in v.summary()


def test_form_variants_and_unfounded_password_claim():
    form = dict(
        url="/account",
        id="one",
        label="앱",
        description="계정 정보",
        elements=[{"kind": "textarea"}, {"text": "지도 수정"}, {"text": "영업시간\n미등록"}],
    )
    other = dict(form, elements=[*form["elements"], {"kind": "select"}])
    assert review_views.page_key(form) == review_views.page_key(other)
    review, signals = fixture()
    first, second = review.issues
    first.title = "비밀번호 입력값 표시 옵션 없음"
    for e in first.evidence:
        e.note = "비밀번호 칸이 비어 있어서 입력해야 한다."
        signals[review_audit.signal_id(e)].observation[0]["note"] = e.note
    verdict = dict(keep=[1, 2], earlier="", pending=[], pending_reason="", assessment_ok=False)
    result = review_audit.select(
        {"I1": first, "I2": second}, {"I1": verdict, "I2": verdict}, signals, Counter()
    )
    assert [i.key for i in result] == [second.key]


def test_state_dedup_keeps_distinct_notes_and_recounts_people():
    review, signals = fixture()
    a, b = review.issues
    a.element = "영업시간\n미등록\nexpand_less"
    b.element = "영업시간\n미등록\nexpand_more"
    a.title = "영업시간 미등록 상태 혼란"
    b.title = "영업시간 상태가 모호함"
    b.evidence.append(a.evidence[0])
    verdict = dict(keep=[1, 2], earlier="", pending=[], pending_reason="", assessment_ok=False)
    stats = Counter()
    (merged,) = review_audit.select(
        {"I1": a, "I2": b}, {"I1": verdict, "I2": dict(verdict, keep=[1, 2, 3])}, signals, stats
    )
    assert merged.affected == 2 and len(merged.evidence) == 4 and stats["merged"] == 1


async def test_real_options_and_unfinished_visit(monkeypatch):
    monkeypatch.setattr(browser, "is_authorized_test_source", lambda _: True)
    source = pages(
        '<a href="1.html">다음</a>',
        '<a href="2.html">다음</a>',
        "<select>" + "".join(f"<option>{n}</option>" for n in range(41)) + "</select>",
    )
    logs = []
    notes = {}

    async def save(turn, screen, image, action, row):
        logs.append(SimpleNamespace(**row))
        notes[turn] = action

    async def cancel():
        return False

    def decide(person, task, s, image, h):
        # 전반 탐색을 마칠 수 있어도 미완료된 과제를 완료로 바꾸지 않는다.
        assert bool(s.get("can_finish_visit")) == (len(h) >= 2)
        if len(h) < 2:
            return dict(action="click", target=s["elements"][0]["id"])
        assert len(s["elements"][0]["options"]) == 41
        return dict(action="abandon", drop_reason="NAVIGATION_LOST", reason="등록 경로를 못 찾았다")

    await browser.explore(
        source,
        {"exploration": "site", "focus": "상품 등록 후 결과 확인"},
        {},
        "탐색",
        5,
        save,
        cancel,
        decide=decide,
        allow_revisit=True,
    )
    end = report.build_act(logs, notes).end
    assert end.drop_reason == "NAVIGATION_LOST" and "상품 등록 미확인" in end.task_progress
