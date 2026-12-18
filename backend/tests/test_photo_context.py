"""판매자가 실제 화면에서 본 단서만 탐색 판단에 넘긴다."""

from app.services.seller_visit import SellerVisit


def seller():
    return SellerVisit({"scenario": "가게에서 오늘 팔 사과를 올리고 상품 등록 후 결과 확인"})


def observe(visit, controls=(), messages=(), **action):
    return visit.observe({"elements": list(controls)}, list(messages), [action] if action else [])


ENTRY = dict(kind="div", text="클릭하여 AI 스캔 실행\n사진 파일 드래그")
MENU = dict(kind="a", text="상품 정보\n상품 정보를 입력하고 관리합니다.")
HOME = dict(kind="button", text="홈")


def test_scan_in_view_and_stale_upload_are_distinct():
    visit = seller()
    assert "사진 시작 영역" not in observe(visit, [dict(ENTRY, in_view=False)])
    assert "상품 등록 화면 기억" not in observe(visit, [MENU])
    first = observe(visit, [ENTRY, HOME, MENU])
    assert first["사진 시작 영역"] == "지금 보임"
    assert not visit.attached
    other = observe(visit, [dict(kind="input", text="사진 첨부")], test_photo_attached=True)
    assert "현재 보이지 않음" in other["사진 시작 영역"]
    assert other["상품 등록 화면 기억"]["같은 화면에서 본 항목"] == ["홈"]
    returned = observe(visit, [ENTRY, MENU])
    assert "미확인" in returned["사진 상태"]
    assert visit.checks()["사진 첨부"] and not visit.checks()["상품 저장"]


def test_setup_notice_without_named_register_menu():
    visit = seller()
    info = observe(visit, [MENU, HOME], ["아직 새 상품을 등록할 수 없어요"])
    assert info["상품 등록 화면 기억"]["이전에 본 메뉴"] == "상품 정보"
    assert "사진 시작 영역" not in info
    blank = dict(kind="select", text="영업 종료 시간", filled=False)
    assert observe(seller(), [blank])["현재 선택 전인 시간 항목"] == ["영업 종료 시간"]


def test_rejected_submit_cannot_be_counted_as_saved_on_later_screens():
    visit = seller()
    observe(
        visit,
        action="click",
        target="상품 등록 완료",
        browser_alerts=["점포 정보를 확인한 후 이용해 주세요."],
    )
    assert visit.validation_pending
    observe(visit, messages=["상품이 등록되었습니다."])
    assert not visit.saved
    observe(
        visit, action="click", target="상품 등록 완료", browser_alerts=["상품이 등록되었습니다."]
    )
    assert visit.saved
