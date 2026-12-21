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


def test_market_selection_is_not_location_or_listing_completion():
    v = SellerVisit(
        {
            "audience": {
                "context": "양동시장에서 오늘 팔 사과를 올리고 등록된 상품을 관리하려는 상황입니다."
            },
            "focus": "점포 위치와 상품 등록 후 결과 확인",
            "test_location": {"latitude": 35.155, "longitude": 126.901},
        }
    )
    menu = dict(
        kind="select", options=[{"text": "광주 양동시장", "value": "m"}], selected_options=["m"]
    )
    state = observe(v, elements=[menu])
    assert "일치" in state["시장 선택 상태"] and "지정 시장 미확인" not in state["진행 상황"]
    assert not state["점포 위치 저장 확인"] and not v.checks()["지정 시장 일치"]
    state = observe(v, ["점포 상세 정보"], "선택 완료")
    assert "시장명 확인" in state["진행 상황"]
    assert "상품" in state["원래 방문 목적"]
    save = {"kind": "button", "id": "save", "text": "이 위치로 등록하기"}
    near = observe(v, ["위도 35.155 경도 126.901"], elements=[save])
    assert "가상 위치 주변" in near["위치 확인"]
    assert not near["점포 위치 저장 확인"] and not v.checks()["지정 시장 일치"]
    far = observe(v, ["위도 37.57 경도 126.98"], elements=[save])
    assert "가상 위치 주변" not in far["위치 확인"]
    assert far["상황과 불일치해 확정할 수 없는 요소"] == ["save"]
    assert not visit().listing_intent


def test_specific_market_does_not_inherit_home_city(monkeypatch):
    import json

    def model(system, contents, schema, check, **kwargs):
        assert "부산광역시" not in json.loads(contents[0])["persona"]
        return dict(action="abandon", drop_reason="NAVIGATION_LOST", observations=[])

    monkeypatch.setattr(browser, "call_llm", model)
    monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
    p = {"card_text": "부산광역시 거주", "profile": {"region": "부산광역시"}}
    browser.decide_browser(
        p, "탐색", {"elements": [], "scenario_progress": {"지정 시장": "양동시장"}}, "", []
    )
    assert p["card_text"] == "부산광역시 거주"


def test_typed_custom_market_and_select_use_distinct_targets(monkeypatch):
    import json

    def model(system, contents, schema, check, **kwargs):
        options = json.loads(contents[0])["current_screen"]["elements"][0]["options"]
        assert options[0]["selected"] and "target" not in options[0]
        assert "explored" not in schema["properties"]["action"]["enum"]
        allowed = schema["properties"]["target"]["enum"]
        assert "city" not in allowed and "market" in allowed and options[1]["target"] in allowed
        decision = dict(action="click", target=options[1]["target"], value=None, observations=[])
        assert check(decision) is None
        return decision

    monkeypatch.setattr(browser, "call_llm", model)
    monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
    menu = dict(
        id="city",
        kind="select",
        in_view=True,
        options=[{"value": "a", "text": "서울"}, {"value": "b", "text": "광주"}],
        selected_options=["a"],
    )
    other = dict(id="market", kind="input", in_view=True)
    screen = {
        "elements": [menu, other],
        "can_finish_visit": True,
        "scenario_progress": {"원래 방문 목적": "등록"},
    }
    result = browser.decide_browser({"card_text": "가상"}, "상품 등록", screen, "", [])
    assert (result["action"], result["target"], result["value"]) == ("fill", "city", "b")
    assert menu["options"][1]["value"] == "b"


def test_product_menu_recall_uses_visible_clues_without_revealing_values():
    v = SellerVisit({"scenario": "가게에서 오늘 팔 사과를 올리고 상품 등록 후 결과 확인"})
    key = "상품 등록 화면 기억"
    link = {"kind": "a", "text": "점포 상품 등록"}
    assert key not in observe(v, elements=[dict(link, in_view=False)])
    observe(
        v,
        ["전화번호 또는 영업시간 확인해주세요."],
        elements=[link, {"kind": "button", "text": "홈"}],
    )
    for _ in range(15):
        observe(v, ["새로운 설정 항목"])
    fields = [dict(id="f", type="tel", filled=False), dict(id="g", type="tel", filled=True)]
    info = observe(v, ["전화번호 미등록"], elements=fields)
    assert info[key]["안내에 표시된 대안"] == "전화번호 또는 영업시간"
    assert info[key]["같은 화면에서 본 항목"] == ["홈"]
    assert info["현재 빈 전화번호 입력란"] == ["f"]
    assert key not in observe(visit(), elements=[link])


def test_reconfirming_same_market_keeps_verified_pin():
    v = visit()
    v.location = {"latitude": 35.155, "longitude": 126.901}
    menu = dict(
        kind="select", options=[{"value": "a", "text": "광주 양동시장"}], selected_options=["a"]
    )
    observe(v, elements=[menu])
    observe(v, ["광주 양동시장"], "선택 완료")
    observe(v, ["위도 35.155, 경도 126.901"], elements=[{"map_surface": True}])
    observe(v, ["점포 위치가 등록되었습니다."], "이 위치로 등록하기")
    assert v.market_ok
    observe(v, elements=[menu])
    observe(v, ["광주 양동시장"], "변경 완료")
    assert v.market_ok
    menu["options"][0]["text"] = "타지역 양동시장"
    observe(v, elements=[menu])
    observe(v, [], "변경 완료")
    assert not v.market_ok


def test_home_notice_does_not_imply_approval_or_alternative_requirements():
    v = SellerVisit({"scenario": "가게에서 오늘 팔 사과를 올리고 상품 등록 후 결과 확인"})
    key = "상품 등록 화면 기억"
    state = observe(
        v,
        ["전화번호, 영업시간 항목을 등록해 주세요."],
        elements=[dict(kind="a", text="점포 상품 등록")],
    )
    assert state[key]["그때 안내에 나온 항목"] == ["전화번호", "영업시간"]
    assert "안내에 표시된 대안" not in state[key]
    state = observe(
        v,
        elements=[
            dict(kind="select", text="영업 시작 시간", filled=True),
            dict(kind="select", text="영업 종료 시간", filled=False),
        ],
    )
    assert state["현재 선택 전인 시간 항목"] == ["영업 종료 시간"]
    assert not v.saved


def test_rejected_submission_needs_a_new_attempt():
    v = visit()
    info = v.observe(
        {"elements": []},
        [],
        [dict(action="click", target="상품 등록 완료", browser_alerts=["원산지를 입력해 주세요."])],
    )
    assert "직전 등록 요청" in info
    assert "직전 등록 요청" in observe(v, ["상품 등록이 완료되었습니다."])
    assert v.submitted and not v.saved
    assert "직전 등록 요청" not in observe(v, clicked="상품 등록 완료")
    assert not v.saved


@pytest.mark.parametrize("include_video", [True, False])
def test_only_skip_optional_playback_after_the_seller_goal(include_video):
    scope = {
        "scenario": "판매할 상품을 등록하고 등록한 상품 상세 확인",
        "focus": "레시피 영상 보기" if include_video else "상품 등록",
    }
    v = SellerVisit(scope)
    controls = [dict(id="video", text="이 영상 보기"), dict(id="details", text="가게 정보")]
    key = "과제 밖 영상 재생 요소"
    assert key not in observe(v, elements=controls)
    v.saved = v.detail = True
    state = observe(v, elements=controls)
    assert state.get("완료한 방문 목적")
    assert state.get(key, []) == ([] if include_video else ["video"])


@pytest.mark.parametrize(
    "choice,expected",
    [
        ("click@change", ("click", "change", None)),
        ("fill@name", ("fill", "name", "점포")),
        ("click@menu:o1", ("fill", "menu", "b")),
        ("scroll", ("scroll", None, None)),
    ],
)
def test_registered_form_pairs_only_valid_fields(monkeypatch, choice, expected):
    def model(system, contents, schema, check, **kwargs):
        fields = schema["properties"]
        options = fields["action"]["enum"]
        assert "target" not in fields and "fill" not in options
        assert "fill@change" not in options and "fill@check" not in options
        assert "click@check" in options and "click@menu:o0" not in options
        assert choice in options and check(dict(action="fill@change"))
        out = dict(action=choice, value="점포" if choice == "fill@name" else None, observations=[])
        assert check(out) is None
        return out

    monkeypatch.setattr(browser, "call_llm", model)
    monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
    screen = {
        "account_state": "registered",
        "scenario_progress": {"원래 방문 목적": "상품 등록"},
        "elements": [
            dict(id="change", text="변경", kind="button", in_view=True),
            dict(id="name", text="점포 이름", kind="input", in_view=True),
            dict(id="check", text="매일 동일", kind="input", type="checkbox", in_view=True),
            dict(
                id="menu",
                text="지역",
                kind="select",
                in_view=True,
                selected_options=["a"],
                options=[dict(value="a", text="서울"), dict(value="b", text="광주")],
            ),
        ],
    }
    out = browser.decide_browser({"card_text": "가상"}, "상품 등록", screen, "", [])
    assert (out["action"], out["target"], out["value"]) == expected


def test_completed_account_does_not_reenter_signup_from_login():
    screen = {
        "elements": [
            dict(id="pw", type="password", kind="input"),
            dict(id="login", kind="button", text="로그인"),
            dict(id="role", kind="button", text="판매자 (상인)"),
            dict(id="join", kind="button", text="회원가입"),
            dict(id="find", kind="button", text="아이디 찾기"),
        ]
    }
    before = browser.signup_view(screen, "submitted")
    after = browser.signup_view(screen, "registered")
    assert [e["id"] for e in before["elements"]] == ["role", "join", "find"]
    assert [e["id"] for e in after["elements"]] == ["pw", "login", "role", "find"]
    assert len(screen["elements"]) == 5
