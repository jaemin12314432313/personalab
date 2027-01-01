"""공공·기업 UI·UX 가이드 검색과 리포트 연결 검증."""

from app.schemas.report import (
    ActEndOut,
    ActEventOut,
    ActResultOut,
    ObservationOut,
    PersonaResultOut,
)
from app.services import uiux_rag


def test_rag_corpus_contains_all_four_korean_design_authorities():
    stats = uiux_rag.corpus_stats()
    assert stats["ready"] is True
    assert stats["total_chunks"] >= 2000
    sources = stats["sources"]
    for k in ("krds", "toss", "daangn_seed", "line_lds"):
        assert sources[k]["chunks"] >= 200
    for k in ("microsoft_hax", "google_pair", "nngroup"):
        assert sources[k]["chunks"] >= 1
    assert sum(s["chunks"] for s in sources.values()) == stats["total_chunks"]


def test_retrieval_prioritizes_design_material_and_keeps_citations():
    hits = uiux_rag.retrieve_guidelines(
        "회원가입 입력 폼 필수 항목 과다 휴대폰 주소 개인정보 동의 버튼 문구",
        drop_reasons=["TOO_MANY_STEPS", "PRIVACY"],
        heuristics=["h8", "h2", "h5_9"],
        top_k=4,
        diversify_sources=True,
    )
    assert len(hits) == 4
    assert all(uiux_rag.design_material(h) for h in hits)
    assert not uiux_rag.design_material({"source": "toss", "url": "/documentation/SDK"})
    for h in hits:
        assert h["id"] and h["citation"] and h["content"]
        if h["source"] == "krds":
            assert "p." in h["citation"]


def test_prescriptions_cover_both_dropoffs_and_non_drop_observations():
    results = [
        PersonaResultOut(
            id=1,
            persona_id="P001",
            ask=None,
            act=ActResultOut(
                path=["S01", "S03"],
                events=[
                    ActEventOut(
                        turn=1,
                        screen="S01",
                        action="click",
                        target="자세히 보기",
                        to="S03",
                        reason="버튼 뜻이 모호하다",
                        observations=[
                            ObservationOut(
                                dimension="시각",
                                polarity="issue",
                                severity="moderate",
                                note="자세히 보기 버튼이 여러 개라 구분이 어렵다",
                            )
                        ],
                    ),
                    ActEventOut(
                        turn=2,
                        screen="S03",
                        action="abandon",
                        target=None,
                        drop_reason="PRIVACY",
                        reason="집 주소와 휴대폰 번호를 이유 없이 필수로 요구해서 그만둔다",
                    ),
                ],
                end=ActEndOut(result="drop", screen="S03", drop_reason="PRIVACY"),
            ),
        )
    ]
    screens_meta = [
        {"id": "S01", "label": "첫 화면", "elements": [{"kind": "button", "text": "자세히 보기"}]},
        {
            "id": "S03",
            "label": "회원정보 입력",
            "elements": [
                {"kind": "input", "text": "휴대폰 번호 *"},
                {"kind": "input", "text": "도로명 주소 *"},
                {"kind": "button", "text": "제출"},
            ],
        },
    ]
    prescriptions = uiux_rag.prescriptions_for_results(results, screens_meta)
    assert len(prescriptions) >= 2
    lead = prescriptions[0]
    assert lead.screen == "S03" and lead.code == "PRIVACY"
    assert "회원정보 입력" in lead.summary
    assert len(lead.references) == 3
    assert all(ref.citation and ref.excerpt for ref in lead.references)


def test_format_rag_context_for_journey_includes_citations():
    screens = [
        {
            "id": "V1",
            "label": "정보 입력",
            "description": "회원가입 정보를 입력하세요",
            "elements": [
                {"kind": "input", "type": "tel", "text": "휴대폰 번호"},
                {"kind": "button", "type": "", "text": "확인"},
            ],
            "actions": [
                {
                    "action": "abandon",
                    "target": None,
                    "reason": "휴대폰 번호를 왜 묻는지 모르겠다",
                    "drop_reason": "PRIVACY",
                }
            ],
        }
    ]
    ctx = uiux_rag.format_rag_context_for_journey("회원가입 완료", screens)
    assert "[참조 한국형 UI·UX 표준 가이드라인 (RAG 검색 결과)]" in ctx
    assert any(prefix in ctx for prefix in ("KRDS-", "TOSS-", "SEED-", "LINE-"))
