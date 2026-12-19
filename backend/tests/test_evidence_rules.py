from types import SimpleNamespace as Row

import pytest

from app.schemas.report import ReviewFix
from app.services import browser, evidence_rules, feature_review, interview, review_audit
from app.services.seller_visit import SellerVisit
from tests.test_review_audit import fixture


def test_market_name_is_provisional_until_a_matching_pin_is_saved():
    seller = SellerVisit(
        {
            "scenario": "광주 양동시장에서 점포 상품 등록",
            "test_location": {"latitude": 35.155, "longitude": 126.901},
        }
    )

    def select(label):
        return dict(kind="select", options=[dict(text=label, value="x")], selected_options=["x"])

    confirm = dict(id="ok", text="선택 완료")
    guard = "상황과 불일치해 확정할 수 없는 요소"
    for region in ("부산광역시", "전남광주통합특별시"):
        screen = {"elements": [select(region), select("시장 직접 입력"), confirm]}
        state = seller.observe(screen, [], [], manual_match=True)
        assert (guard in state) == (region == "부산광역시")
    seller.observe({"elements": []}, [], [dict(action="click", target="선택 완료")])
    assert not seller.market_ok
    button = "이 위치로 등록하기"
    for coords in ("0.000002, 경도 0", "37.5, 경도 127.1", "35.155, 경도 126.901"):
        state = seller.observe({"elements": [dict(id="save", text=button)]}, ["위도 " + coords], [])
        assert (guard in state) == (not coords.startswith("35"))
    assert not seller.market_ok
    seller.observe(
        {"elements": []},
        [],
        [dict(action="click", target=button, browser_alerts=["점포 위치가 등록되었습니다."])],
    )
    assert seller.market_ok and not seller.saved


def test_repeat_only_same_warning_on_the_same_button():
    first = dict(
        screen_id="A", target="등록", action="click", browser_alerts=["전화번호가 필요합니다"]
    )
    assert browser.repeated_alert({"id": "A"}, [first, first]) == "등록"
    assert not browser.repeated_alert({"id": "B"}, [first, first])
    assert not browser.repeated_alert({"id": "A"}, [first, dict(first, action="fill")])
    assert not browser.repeated_alert(
        {"id": "A"}, [first, dict(first, browser_alerts=["등록 완료"])]
    )
    assert not browser.repeated_alert({"id": "A"}, [first])


def test_failed_submit_in_report_and_interview_has_actual_evidence():
    review, _ = fixture()
    rows = [
        Row(
            id=t + 1,
            screen_id="A",
            screen="A",
            turn=t,
            action="click",
            target="check\n등록",
            reason="등록하려고 눌렀다. 화면 알림 “먼저 위치를 등록해주세요.”",
            drop_reason=None,
        )
        for t in range(3)
    ]
    review_audit.record_warnings(review, [Row(id=7, act=Row(events=rows))])
    check = review.pending_checks[-1]
    assert check.title == "등록 · 같은 경고 3회"
    assert all(e.note == "먼저 위치를 등록해주세요." for e in check.evidence)
    rows.append(
        Row(
            id=4,
            screen_id="A",
            turn=3,
            action="stop",
            target=None,
            reason=None,
            drop_reason="NAVIGATION_LOST",
        )
    )
    answer, refs = interview.records_answer({"logs": rows, "screens": []}, "왜 끝났나요?")
    assert "3번 연속" in answer and "먼저 위치" in answer
    assert [r["log_id"] for r in refs] == [1, 2, 3, 4]


@pytest.mark.parametrize(
    "title,note",
    [
        ("시장 목록에 대상 없음", "목록에서 못 찾겠다"),
        ("휴대폰 형식 안내 부족", "휴대폰 칸이 비어 있다"),
        ("선택 완료 후 반영이 불분명", "선택 버튼을 찾기 어렵다"),
        ("안내가 반복 노출", "버튼이 보이지 않는다"),
    ],
)
def test_mismatched_claims_require_review(title, note):
    assert evidence_rules.evidence_gap(Row(title=title), Row(selected=("서울",)), note)


def test_observations_and_suggestions_must_add_information():
    assert evidence_rules.positive_only("지금 상태를 먼저 알 수 있었습니다.")
    assert not evidence_rules.positive_only("순서가 분명하지만 입력이 어렵다.")
    assert not evidence_rules.positive_only("바로 알 수 없었다.")
    fix = ReviewFix(change="‘AI 추천 설명’ 라벨을 붙여 주세요.", retest="설명 확인")
    assert evidence_rules.copy_only(fix, ["AI 추천 설명 (클릭 시 자동 입력)"])
    fix.steps = ["기존 라벨을 제목 옆으로 옮기세요."]
    assert not evidence_rules.copy_only(fix, ["AI 추천 설명"])


@pytest.mark.parametrize(
    "step",
    [
        "추천을 처음 표시할 때 ‘오늘 특별 할인’을 넣지 말아 주세요.",
        "‘오늘 특별 할인’은 확인된 뒤에만 표시해 주세요.",
        "‘오늘 특별 할인’을 ‘할인 확인하기’로 바꿔 표시해 주세요.",
    ],
)
def test_removal_replacement_and_conditional_display_are_not_copy(step):
    existing = ["오늘 특별 할인"]
    issue = Row(evidence=[Row(visible_notices=existing)])
    fix = ReviewFix(change="추천 조건 조정", steps=[step], retest="다시 확인")
    assert not evidence_rules.copy_only(fix, existing)
    assert not review_audit.repeats_existing_notice(issue, fix)
    fix.steps.append("‘오늘 특별 할인’을 표시해 주세요.")
    assert evidence_rules.copy_only(fix, existing)


def test_feature_requires_visible_control_at_action_time():
    screens = {
        "A": {"elements": [dict(text="photo_library\n사진 불러오기")]},
        "B": {"elements": [dict(text="등록")]},
    }
    event = Row(action="click", screen="B", target="사진 불러오기")
    act = Row(path=["A", "B"], events=[event])
    checks = feature_review.cross_check(
        {},
        {"priorities": ["상인 홈 사진으로 상품 등록", "상품 등록"]},
        [Row(id=1, act=act)],
        screens,
    )
    assert checks[0].preflight == "unknown" and checks[0].seen == 1 and checks[0].acted == 0
    assert not checks[1].seen


def test_valid_finish_does_not_fail_for_extra_observations(monkeypatch):
    def model(system, contents, schema, check, **kwargs):
        result = dict(
            action="explored",
            reason="목록을 확인하고 마쳤다.",
            observations=[
                dict(
                    dimension=next(iter(browser.OBS_DIMENSIONS)), polarity="good", note="찾기 쉽다"
                )
            ],
        )
        assert check(result) is None
        assert check(dict(result, reason=""))
        return result

    monkeypatch.setattr(browser, "call_llm", model)
    monkeypatch.setattr(browser, "require_persona_transmission", lambda: None)
    result = browser.decide_browser(
        {"card_text": "가상"}, "탐색", {"elements": [], "can_finish_visit": True}, "", []
    )
    assert result["action"] == "explored" and result["observations"] == []


def test_reading_state_is_not_a_defect_and_duplicate_safeguards_are_preserved():
    assert evidence_rules.positive_only(
        "영업시간이 미등록으로 보여서 먼저 이 항목을 눌러야 할지 알 수 있었다."
    )
    assert not evidence_rules.positive_only("미등록인 걸 알 수 있었지만 어디서 바꿀지 헷갈렸다.")
    issue = Row(title="비밀번호 확인 미입력 상태만 보임")
    assert evidence_rules.evidence_gap(
        issue, Row(), "확인 칸이 비어 있어서 아직 가입이 끝난 상태가 아니라고 보였다."
    )
    assert not evidence_rules.evidence_gap(issue, Row(), "비어 있는 칸이 어떤 항목인지 헷갈렸다.")
    assert evidence_rules.risky_suggestion(Row(change="중복 안내 숨기기", steps=[]), [])
    assert evidence_rules.risky_suggestion(
        Row(change="시장명에 지역명을 함께 표시", steps=[]), ["광주 양동시장으로 보였다."]
    )


def test_neutral_state_is_not_equivalent_to_missing_guidance():
    assert evidence_rules.neutral_state(
        "영업시간이 미등록으로 남아 있어 채워야 할 항목을 확인했다."
    )
    assert not evidence_rules.neutral_state(
        "영업시간이 미등록으로 보여 어디에서 채워야 할지 모르겠다."
    )
    assert not evidence_rules.neutral_state("입력했는데도 계속 미등록으로 보였다.")


def test_no_claim_of_failed_registration_before_first_attempt():
    claim = Row(title="등록 상품 0개로 저장 결과 불명확")
    note = "방금 등록한 과일이 들어갔는지 헷갈렸다."
    assert evidence_rules.evidence_gap(claim, Row(submitted_before=False), note)
    assert not evidence_rules.evidence_gap(claim, Row(submitted_before=True), note)
    assert not evidence_rules.evidence_gap(claim, Row(), note)
    failed = Row(submitted_before=True, saved_before=False)
    assert evidence_rules.evidence_gap(claim, failed, note)
    assert evidence_rules.evidence_gap(
        Row(title="등록 완료와 0개 목록 혼동"),
        failed,
        "상품 등록 완료를 눌렀는데 상세 원산지 입력을 다시 요구했다.",
    )
    assert not evidence_rules.evidence_gap(claim, Row(saved_before=True), note)
    assert not evidence_rules.evidence_gap(
        Row(title="원산지 오류 안내 부족"), failed, "안내가 헷갈렸다."
    )
    assert evidence_rules.evidence_gap(
        Row(title="등록 버튼 비활성"), Row(validation_after=True), "버튼이 안 눌린다."
    )
