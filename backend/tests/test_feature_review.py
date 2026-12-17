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
                {"name": "상품 등록", "evidence": [0], "paths": [], "prerequisite": ""},
                {"name": "상품 추가", "evidence": [1], "paths": [], "prerequisite": ""},
                {"name": "대량 업로드", "evidence": [], "paths": [], "prerequisite": ""},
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
    with pytest.raises(ValueError, match="계정 정보"):
        await fr.review({}, site, "test@example.org 계정으로 로그인하면 쿠폰이 있어요")


async def test_bad_evidence_falls_back_to_user_supplied_condition(monkeypatch):
    def respond(*args):
        return {"features": [{"name": "할인", "evidence": [999], "paths": [], "prerequisite": ""}]}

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
