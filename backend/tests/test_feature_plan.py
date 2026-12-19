from types import SimpleNamespace

from app.services.feature_plan import Visit, describe
from app.services.feature_review import cross_check


def test_person_scoped_result_and_drop():
    source = {
        "site_map": {
            "feature_review": {
                "selected": ["등록한 상품 상세 확인"],
                "inserted": ["등록한 상품 상세 확인"],
                "items": [],
            }
        }
    }
    scope = {"priorities": ["등록한 상품 상세 확인"]}
    first, second = Visit(source, scope), Visit(source, scope)
    state = first.observe({}, [], [], {"상품 저장": True}, 1)
    assert not state and not first.context()["수행 확인"]
    one = first.observe({}, [], [], {"등록한 상품 상세 확인": True}, 2)
    assert not second.context()["수행 확인"]
    people = [SimpleNamespace(id=i, act=SimpleNamespace(path=[], events=[])) for i in (1, 2)]
    checks = cross_check(
        source,
        scope,
        people,
        {},
        {(1, 1): {"feature_progress": one}, (2, 0): {"feature_progress": {}}},
    )
    assert checks[0].confirmed == 1 and checks[0].acted == 0
    assert checks[0].records[1]["state"] == "unseen"
    assert checks[0].records[0]["turn"] == 2


def test_only_real_success_messages_count():
    tracker = Visit({}, {"priorities": ["회원가입", "점포 정보 수정", "사진으로 상품 등록"]})

    def step(n, text, button, **facts):
        tracker.observe({}, [text], [dict(action="click", target=button)], facts, n)
        return tracker.context()["수행 확인"]

    assert not step(1, "회원가입 완료", "회원가입")
    assert not step(2, "아이디 입력 필요", "회원가입 완료")
    assert step(3, "가입이 완료되었습니다!", "회원가입 완료") == ["회원가입"]
    assert len(step(4, "점포 정보", "점포 상세 정보 수정")) == 1
    assert len(step(5, "개인정보가 성공적으로 수정되었습니다.", "저장 완료")) == 1
    assert len(step(6, "점포 상세 정보가 성공적으로 수정되었습니다.", "저장 완료")) == 2
    assert len(step(7, "", "상품 등록 완료", **{"상품 저장": True})) == 2
    assert len(step(8, "", "상품 등록 완료", **{"상품 저장": True, "사진 첨부": True})) == 3


def test_generic_result_must_follow_action():
    tracker = Visit({}, {"priorities": ["예약 목록", "알림 설정"]})
    first = tracker.observe(
        {"id": "A", "label": "예약 목록"}, ["알림 설정이 완료되었습니다."], [], {}, 1
    )
    assert not first
    tracker.observe(
        {"id": "B", "label": "예약 목록"},
        [],
        [dict(action="click", target="예약 목록", screen_id="A")],
        {},
        2,
    )
    assert tracker.context()["수행 확인"] == ["예약 목록"]
    assert "상품 등록" in describe("등록 상품 확인")["requires"]
    assert tracker.context()["미확인"] == ["알림 설정"]


def test_failed_submit_with_empty_preview_resets_on_edit():
    from app.services.browser import stalled_submission

    screen = {"scenario_progress": {"직전 등록 요청": "입력 오류"}, "can_scroll_up": True}
    error = dict(action="click", target="등록", browser_alerts=["필수 정보가 없어요"])
    preview = dict(action="click", target="등록 상품 (0)\n미리보기")
    visible = [dict(text="등록"), dict(text="등록 상품 (0)"), dict(text="수정")]
    cycle = [error, preview, error]
    assert stalled_submission(screen, cycle, visible)[0] == {"등록", "등록 상품 (0)"}
    assert not stalled_submission({**screen, "can_scroll_up": False}, cycle, visible)
    for row in [dict(action="fill"), dict(action="scroll"), dict(action="click", target="수정")]:
        assert not stalled_submission(screen, [error, row, error], visible)
    assert not stalled_submission(screen, [error, dict(error, browser_alerts=["누락"])], visible)
    assert not stalled_submission(screen, cycle, visible[:1])


def test_report_hours_requires_both_fields_and_a_fresh_shop_save():
    name = "영업시간 설정"
    visit = Visit({}, {"priorities": [name]})

    def check(turn, action, target, message=""):
        return visit.observe(
            {"id": "shop", "elements": [{"text": "영업 시작 시간"}]},
            [message],
            [{"action": action, "target": target}],
            {},
            turn,
        )[name]["state"]

    saved = "점포 상세 정보가 성공적으로 수정되었습니다."
    assert check(1, "", "") == "seen"
    assert check(2, "fill", "영업 시작 시간") == "attempted"
    assert check(3, "click", "저장 완료", saved) == "attempted"
    assert check(4, "fill", "영업 종료 시간") == "attempted"
    assert check(5, "click", "취소") == "attempted"
    assert check(6, "fill", "영업 시작 시간") == "attempted"
    assert check(7, "click", "저장 완료", saved) == "attempted"
    assert check(8, "fill", "영업 시작 시간") == "attempted"
    assert check(9, "fill", "영업 종료 시간") == "attempted"
    assert check(10, "click", "저장 완료", "계정 정보 저장 완료") == "attempted"
    assert check(11, "click", "저장 완료", saved) == "confirmed"
    assert visit.context()["수행 확인"] == []


def test_report_list_requires_a_click_on_an_entry_from_the_last_list():
    name = "등록 상품 목록 확인"
    visit = Visit({}, {"priorities": [name]})
    screen = {"elements": [{"text": "사장님 등록 상품 (1)"}, {"text": "사과 상품 상세"}]}
    assert visit.observe(screen, [], [], {}, 1)[name]["state"] == "seen"
    other = [{"action": "click", "target": "다른 상품 상세"}]
    assert visit.observe(screen, [], other, {}, 2)[name]["state"] == "seen"
    selected = [{"action": "click", "target": "사과 상품 상세"}]
    state = visit.observe({}, [], selected, {}, 3)[name]
    assert state["state"] == "confirmed" and state["turn"] == 2
    assert visit.context()["수행 확인"] == []
