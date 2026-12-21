import json

import pytest

from app.services import feature_review as fr


def enable_model(monkeypatch, response):
    monkeypatch.setattr(fr.c.settings, "allow_persona_transmission", True)
    monkeypatch.setattr(fr.c.settings, "llm_api_key", "test")
    monkeypatch.setattr(fr.rule_agent, "use_rule_engine", lambda: False)
    monkeypatch.setattr(fr.llm, "call_llm", response)


async def test_model_only_gets_short_labels_and_cannot_invent_a_confirmed_screen(monkeypatch):
    def respond(system, content, schema, validate, tokens):
        assert json.loads(content[0]) == {
            "요청": "",
            "관찰": {"0": "상품 등록 방법", "1": "상품 추가"},
        }
        return {
            "features": [
                {
                    "name": "상품 등록",
                    "category": "상품",
                    "description": "사진과 판매 가격을 입력해요.",
                    "evidence": [0],
                    "paths": [],
                    "prerequisite": "",
                },
                {
                    "name": "상품 추가",
                    "category": "상품",
                    "description": "",
                    "evidence": [1],
                    "paths": [],
                    "prerequisite": "",
                },
                {
                    "name": "대량 업로드",
                    "category": "상품",
                    "description": "",
                    "evidence": [],
                    "paths": [],
                    "prerequisite": "",
                },
            ]
        }

    enable_model(monkeypatch, respond)
    site = {
        "pages": [
            {
                "url": "/private",
                "image": "not sent",
                "label": "상품 등록 방법",
                "feature_controls": ["상품 추가", "test@example.org", "010-1234-5678"],
            }
        ]
    }
    await fr.review({}, site)
    result = site["feature_review"]
    assert result["engine"] == "ai"
    assert [i["status"] for i in result["items"]] == ["related", "control"]
    assert result["items"][0]["category"] == "상품"
    assert result["items"][0]["description"] == "사진과 판매 가격을 입력해요."
    assert result["items"][0]["success"] == "새 상품 저장 확인"
    with pytest.raises(ValueError, match="계정 정보"):
        await fr.review({}, site, "test@example.org 계정으로 로그인하면 쿠폰이 있어요")


async def test_bad_evidence_falls_back_to_user_supplied_condition(monkeypatch):
    def respond(*args):
        return {
            "features": [
                {
                    "name": "할인",
                    "category": "혜택",
                    "description": "",
                    "evidence": [999],
                    "paths": [],
                    "prerequisite": "",
                }
            ]
        }

    enable_model(monkeypatch, respond)
    result, mode = await fr.propose([], "상품을 등록하면 재고 관리와 할인 설정도 할 수 있어요.")
    assert mode == "fallback"
    assert [p.name for p in result] == ["재고 관리", "할인 설정"]
    assert all(p.prerequisite == "상품을 등록하면" for p in result)


def test_deselecting_does_not_delete_independent_scope_notes():
    review = {"items": [{"name": "할인"}, {"name": "재고 관리"}]}
    scope = {"priorities": ["할인", "회원 가입"]}
    scope["priorities"] = fr.apply_selection(review, scope, ["할인", "재고 관리"])
    assert scope["priorities"] == ["할인", "회원 가입", "재고 관리"]
    assert fr.apply_selection(review, scope, []) == ["할인", "회원 가입"]


async def test_categories_and_descriptions_come_from_the_app_and_survive_recheck(monkeypatch):
    site = {"pages": [{"url": "/books", "label": "읽은 책", "image": "capture"}]}

    def respond(system, content, schema, validate, tokens):
        payload = json.loads(content[0])
        props = schema["$defs"]["Proposal"]["properties"]
        assert {"category", "description"} <= props.keys()
        feature = {
            "name": "읽은 책",
            "category": "독서 기록",
            "description": "다 읽은 책을 모아 봐요.",
            "paths": [],
            "evidence": [0],
            "prerequisite": "",
        }
        if payload["요청"]:
            assert payload["기존 분류"] == ["독서 기록"]
            feature.update(
                name="독서 메모", category="독서기록", evidence=[], description="메모 저장 완료"
            )
        assert validate({"features": [feature]}) is None
        return {"features": [feature]}

    async def collect(*args, **kwargs):
        return {"pages": []}

    monkeypatch.setattr(fr.snapshots, "collect", collect)
    enable_model(monkeypatch, respond)
    await fr.review({}, site)
    await fr.review({}, site, "독서 메모")
    first, second = site["feature_review"]["items"]
    assert first["category"] == second["category"] == "독서 기록"
    assert first["description"] == "다 읽은 책을 모아 봐요."
    assert second["status"] == "unknown" and not second["description"]


async def test_unsafe_display_fields_use_local_defaults(monkeypatch):
    def respond(*args):
        return {
            "features": [
                {
                    "name": "일정 검색",
                    "category": "test@org",
                    "description": "https://example.org",
                    "paths": [],
                    "evidence": [0],
                    "prerequisite": "",
                }
            ]
        }

    enable_model(monkeypatch, respond)
    site = {"pages": [{"url": "/calendar", "label": "일정 검색", "image": "capture"}]}
    await fr.review({}, site)
    item = site["feature_review"]["items"][0]
    assert item["category"] == "검색" and not item["description"]


def marketlog():
    return {
        "kind": "web",
        "title": "마켓로그 (MarketLog)",
        "url": "http://localhost:3000/rehearsal.html?role=merchant",
        "observed_screen": {"description": "사장님 등록 상품 (1)"},
    }


def proposal(name, indices):
    return {
        "name": name,
        "description": "",
        "category": "상품",
        "evidence": indices,
        "paths": [],
        "prerequisite": "",
    }


async def test_marketlog_screen_scope_and_product_evidence(monkeypatch):
    source = marketlog()
    register = source["url"] + "&view=register"
    site = {
        "pages": [
            {"url": source["url"], "image": "home", "label": "마켓로그"},
            {
                "url": register,
                "image": "form",
                "label": "상품 관리",
                "feature_controls": ["AI 스캔 실행 사진 촬영으로 빠른 등록"],
            },
            {"url": "/account", "label": "계정 정보 수정", "image": "account"},
            {"url": "/store", "label": "점포 상세 정보 수정", "image": "shop"},
            {
                "url": "/goods",
                "label": "주요 품목 미선택",
                "image": "menu",
                "path": ["내 정보", "점포 상세 정보 수정", "주요 품목 미선택"],
            },
            {"url": "/goods#scroll-1", "via": "scroll", "image": "choices"},
            {
                "url": register + "#list",
                "label": "사장님 등록 상품 (1) 클릭 시 미리보기",
                "image": "folded",
            },
            {"url": register + "#pears", "label": "시연 배 상품 상세", "image": "detail"},
        ],
        "actions": [
            {"parent": "/account", "label": "저장하기"},
            {"parent": "/store", "label": "저장 완료"},
        ],
    }

    def respond(system, content, schema, validate, tokens):
        data = json.loads(content[0])
        assert "localhost" not in content[0]
        ids = {label: int(i) for i, label in data["관찰"].items()}
        assert ids["저장하기"] in data["화면별 관찰 번호"]["계정"]
        assert ids["저장 완료"] in data["화면별 관찰 번호"]["점포 정보"]
        return {
            "features": [
                proposal("상품 저장", [ids["저장하기"], ids["저장 완료"]]),
                proposal("상품 분류 변경", [ids["주요 품목 미선택"]]),
                proposal("상품 상세 보기", [ids["시연 배 상품 상세"]]),
            ]
        }

    enable_model(monkeypatch, respond)
    await fr.review(source, site)
    items = {i["name"]: i for i in site["feature_review"]["items"]}
    assert "상품 저장" not in items and "상품 분류 변경" not in items
    assert "상품 상세 보기" not in items
    assert items["등록 상품 상세 확인"]["url"] == register + "#pears"
    assert items["등록 상품 목록 확인"]["url"] == source["url"]
    assert items["사진으로 상품 등록"]["url"] == register
    assert items["주요 판매 품목 선택"]["url"] == "/goods#scroll-1"
    assert items["주요 판매 품목 선택"]["category"] == "점포"
    assert items["계정 정보 수정"]["url"] == "/account"
    assert "점포 위치 등록" not in items
    assert not site["feature_review"]["selected"]


@pytest.mark.parametrize("title,role", [("다른 앱", "merchant"), ("마켓로그", "customer")])
async def test_marketlog_context_is_seller_only(monkeypatch, title, role):
    def respond(system, content, *args):
        assert "화면별 관찰 번호" not in json.loads(content[0])
        return {"features": [proposal("품목 확인", [0])]}

    enable_model(monkeypatch, respond)
    site = {
        "pages": [
            {
                "url": "/goods",
                "image": "x",
                "label": "주요 품목 미선택",
                "path": ["점포 상세 정보 수정", "주요 품목 미선택"],
            }
        ]
    }
    await fr.review(
        {"kind": "web", "title": title, "url": "https://example.com/?role=" + role}, site
    )
    assert [i["name"] for i in site["feature_review"]["items"]] == ["품목 확인"]


async def test_marketlog_request_cannot_convert_account_save_to_product_save(monkeypatch):
    async def collect(*args, **kwargs):
        return {"pages": []}

    monkeypatch.setattr(fr.snapshots, "collect", collect)
    enable_model(monkeypatch, lambda *args: {"features": [proposal("상품 저장", [1])]})
    site = {
        "pages": [
            {"url": "/p", "label": "계정 정보 수정", "image": "x", "feature_controls": ["저장하기"]}
        ]
    }
    await fr.review(marketlog(), site, "상품 저장")
    (item,) = site["feature_review"]["items"]
    assert item["status"] == "unknown" and not item["url"] and item["added"]


async def test_seller_uses_every_path_not_only_the_first_or_first_hundred(monkeypatch):
    monkeypatch.setattr(fr.c.settings, "allow_persona_transmission", False)
    src = marketlog()
    pages = [
        {
            "url": src["url"],
            "image": "home",
            "feature_controls": ["사장님 등록 상품 (2)", "내 정보"],
        },
        {"url": "/other", "label": "삭제", "image": "other", "path": ["계정 정보 수정", "삭제"]},
        *[{"url": f"/list/{n}", "label": f"품목 {n}", "image": "image"} for n in range(110)],
        {
            "url": src["url"] + "#delete",
            "label": "삭제",
            "path": ["삭제"],
            "outcome": "confirmation",
            "image": "confirm",
        },
        {"url": "/me", "label": "내 정보", "image": "me", "feature_controls": ["로그아웃"]},
        {"url": "/shop", "label": "점포 상세 정보 수정", "image": "store"},
    ]
    results = []
    for order in [pages, list(reversed(pages))]:
        site = {"pages": order}
        await fr.review(src, site)
        results.append({i["name"]: i["url"] for i in site["feature_review"]["items"]})
    assert results[0] == results[1]
    assert results[0]["상품 삭제"] == src["url"] + "#delete"
    assert results[0]["로그아웃"] == "/me"
    assert results[0]["점포 상세 정보 수정"] == "/shop"
    assert "계정 정보 수정" not in results[0]
    assert "사진으로 상품 등록" not in results[0]


async def test_seller_keeps_new_evidenced_action_and_ignores_unvisited_account(monkeypatch):
    def respond(system, content, *args):
        ids = {s: int(n) for n, s in json.loads(content[0])["관찰"].items()}
        return {
            "features": [
                proposal("쿠폰 관리", [ids["쿠폰 관리"]]),
                proposal("계정 정보 수정", [ids["내 정보"]]),
            ]
        }

    enable_model(monkeypatch, respond)
    src = marketlog()
    site = {
        "pages": [
            {
                "url": src["url"],
                "image": "home",
                "feature_controls": ["사장님 등록 상품 (2)", "내 정보", "쿠폰 관리"],
            }
        ]
    }
    await fr.review(src, site)
    names = {i["name"] for i in site["feature_review"]["items"]}
    assert names == {"등록 상품 목록 확인", "쿠폰 관리"}


async def test_seller_edit_previews_follow_the_control(monkeypatch):
    monkeypatch.setattr(fr.c.settings, "allow_persona_transmission", False)
    src = marketlog()
    site = {
        "pages": [
            {"url": "/edit", "label": "수정하기", "image": "with-photo"},
            {"url": "/edit#scroll-1", "via": "scroll", "image": "fields"},
            {
                "url": "/empty",
                "label": "사진 삭제",
                "image": "no-photo",
                "path": ["수정하기", "사진 삭제"],
            },
        ],
        "actions": [
            {"label": text, "parent": "/edit"}
            for text in ("사진 삭제", "#신선한", "추천 1 시연용 홍보 문구")
        ],
    }
    await fr.review(src, site)
    links = {it["name"]: it["url"] for it in site["feature_review"]["items"]}
    assert links["상품 사진 삭제"] == "/edit"
    assert links["상품 정보 수정"] == "/edit#scroll-1"
    assert "상품 태그 관리" not in links and "상품 홍보 문구 선택" not in links
    edit = next(i for i in site["feature_review"]["items"] if i["name"] == "상품 정보 수정")
    assert edit["fields"] == ["태그", "홍보 문구"]
    assert "상품 삭제" not in links


async def test_local_review_uses_new_evidence_and_scoped_permission(monkeypatch):
    calls = []

    def classify(system, content, *args):
        calls.append(json.loads(content[0]))
        return {"features": [dict(proposal("상품 정보 수정", [0]), description="가격을 바꿔요.")]}

    enable_model(monkeypatch, classify)
    monkeypatch.setattr(fr.c.settings, "allow_persona_transmission", False)
    src = dict(marketlog(), team_setup=True)
    site = {
        "pages": [{"url": "/edit", "image": "fresh", "label": "수정하기"}],
        "feature_review": {
            "engine": "reference",
            "items": [{"name": "과거 기능"}],
            "selected": ["과거 기능"],
        },
    }
    await fr.review(src, site, local_consent=True)
    assert len(calls) == 1 and calls[0]["관찰"] == {"0": "수정하기"}
    result = site["feature_review"]
    assert result["engine"] == "ai" and not result["selected"]
    (edit,) = result["items"]
    assert edit["name"] == "상품 정보 수정" and edit["description"] == "가격을 바꿔요."
    assert not fr.c.settings.allow_persona_transmission
    site["pages"][0]["feature_controls"] = ["#추천", "추천 1 상품 문구"]
    await fr.review(src, site, local_consent=False)
    assert len(calls) == 1
    (edit,) = site["feature_review"]["items"]
    assert edit["fields"] == ["태그", "홍보 문구"]
    site["pages"] = []
    await fr.review(src, site, local_consent=True)
    assert not site["feature_review"]["items"] and len(calls) == 1
