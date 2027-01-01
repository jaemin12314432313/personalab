import json
from types import SimpleNamespace

from app.services import screen_names as names


def screen(*labels):
    return dict(
        url="https://private",
        elements=[
            *[dict(kind="button", text=x) for x in labels],
            dict(kind="input", text="private", value="password"),
        ],
    )


async def test_titles_never_change_grouping_or_copy_inputs(monkeypatch):
    review = SimpleNamespace(
        page_by_screen={"a": "one", "b": "two"}, page_labels={"one": "title", "two": "title"}
    )
    screens = {
        "a": screen("내 정보", "사장님 등록 상품 (3)", "수정하기"),
        "b": screen("배송 조회", "주문 취소", "010-1111-2222"),
    }

    def respond(system, content, *args, **kwargs):
        assert kwargs["last_attempt"]
        assert "private" not in content[0] and "010" not in content[0]
        assert len(json.loads(content[0])["캡처별 관찰 번호"]) == 2
        return {
            "screens": [
                {"index": 0, "name": "상품 수정 화면"},
                {"index": 1, "name": "주문 관리"},
                {"index": 2, "name": "없는 화면"},
            ]
        }

    monkeypatch.setattr(names.llm, "call_llm", respond)
    await names.apply(review, screens, {}, True)
    assert review.page_labels == {"one": "상인 홈", "two": "주문 관리"}
    assert review.page_by_screen == {"a": "one", "b": "two"}


async def test_reuse_captured_title_without_new_call(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("unexpected call")

    monkeypatch.setattr(names.llm, "call_llm", fail)
    review = SimpleNamespace(page_by_screen={"a": "one"}, page_labels={"one": "title"})
    site = {
        "pages": [{"feature_controls": ["배송 조회", "주문 취소"]}],
        "feature_review": {"screen_names": {"0": "주문 관리"}},
    }
    await names.apply(review, {"a": screen("배송 조회", "주문 취소")}, site, True)
    assert review.page_labels["one"] == "주문 관리"


async def test_mixed_form_and_contact_tab_offline():
    review = SimpleNamespace(page_by_screen={"a": "one", "b": "one", "c": "two"}, page_labels={})
    screens = {
        "a": screen("상품 등록 완료"),
        "b": screen("상품 정보 수정 완료"),
        "c": screen("가게정보", "레시피 추천", "상품설명"),
    }
    screens["c"]["elements"].append(dict(kind="a", href="tel:1234"))
    await names.apply(review, screens, {}, False)
    assert review.page_labels == {"one": "상품 등록·수정", "two": "가게 정보"}


def test_invalid_and_ambiguous_titles():
    assert not names.valid(
        {"screens": [{"index": 0, "name": "abc@abc.com"}, {"index": True, "name": "주문 관리"}]},
        [0, 1],
    )
    assert not names.match(
        {"배송 조회", "주문 취소"},
        {
            "pages": [{"feature_controls": ["배송 조회", "주문 취소"]}] * 2,
            "feature_review": {"screen_names": {"0": "배송 관리", "1": "주문 관리"}},
        },
    )
