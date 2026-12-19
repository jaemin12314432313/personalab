"""실제 비용 없이 평가·개선·후속 감사에서 동일한 인용 규칙을 검사한다."""

from types import SimpleNamespace

import pytest

from app.schemas.report import ReviewEvidence, ReviewFix
from app.services import guide_scope, review_guides, review_signals, uiux_rag

MISSING = "제출을 눌렀는데 필수 정보를 입력하라는 말만 떠서 무엇이 빠졌는지 알기 어렵다."


def query(note, element="제출", title=""):
    return review_guides.search(title, element, note, 4)


def ref_for(code):
    raw = next(c for c in uiux_rag.get_index().chunks if c["id"] == code)
    return uiux_rag.to_guideline_ref(raw, 600)


def issue_for(note, steps=None):
    evidence = ReviewEvidence(
        persona_id=1,
        turn=3,
        screen="A",
        action="scroll",
        target="위로",
        element="제출",
        note=note,
        next_action="fill 상세 주소",
    )
    return SimpleNamespace(
        title="제출 완료 여부 불명확",
        element="제출",
        evidence=[evidence],
        guideline=None,
        fix=ReviewFix(change="오류 수정", steps=steps or [], retest="재확인"),
    )


def test_all_scopes_have_a_real_source():
    docs, groups = guide_scope.catalogue(uiux_rag.get_index())
    assert len(groups) == len(guide_scope.RULES)
    for name, rows in groups.items():
        assert rows, name
        for row in rows:
            assert row.excerpt in docs[row.id].excerpt
            assert row.excerpt.endswith((".", "!", "?"))


@pytest.mark.parametrize(
    ("target", "note"),
    [
        ("[버튼] 예약 완료", "‘예약 완료’라고 쓰여 있어서 이미 끝난 줄 알았어요."),
        ("클릭하여 스캔 실행", "‘스캔 실행’이라고 해서 파일도 고를 수 있는 건지 헷갈려요."),
    ],
)
def test_misread_action_needs_a_matching_control_and_a_label_change(target, note):
    doc = next(d for d in query(note, target) if d.id == "KRDS-0333")
    assert guide_scope.verified(doc, note, target, ["버튼 문구를 동사형으로 바꿔 주세요."])
    assert not guide_scope.verified(doc, note, target, ["‘예약 완료’ 버튼을 위로 옮겨 주세요."])
    assert not guide_scope.verified(doc, note, "[버튼] 취소")
    assert not guide_scope.verified(doc, note, target.replace("[버튼]", "").replace("클릭하여", ""))


def test_editing_affordance_is_not_automatically_color_or_navigation():
    assert not query("칸이 회색이라 어디서 고치는지 모르겠어요.", "입력란")
    assert "색상 구분" in guide_scope.intents("회색 글씨의 대비가 낮아 읽기 어렵다.")


@pytest.mark.parametrize(
    ("code", "note", "valid", "invalid"),
    [
        (
            "HAX-G09",
            "AI가 틀린 주소를 적었는데 수정이 어렵다.",
            "주소를 편집할 수 있게 한다.",
            "주소의 편집 버튼을 비활성화한다.",
        ),
        (
            "PAIR-TRUST",
            "AI가 어떤 정보로 위치를 정했는지 모르겠다.",
            "위치를 정할 때 사용한 정보의 출처를 표시한다.",
            "주소 입력을 허용한다.",
        ),
        (
            "NNG-H03",
            "실수로 내용을 지웠는데 되돌릴 수 없다.",
            "실행 취소 버튼을 제공한다.",
            "편집 버튼을 추가한다.",
        ),
    ],
)
def test_short_reference_needs_both_the_problem_and_the_change(code, note, valid, invalid):
    doc = next(d for d in query(note) if d.id == code)
    assert guide_scope.verified(doc, note, steps=[valid])
    assert not guide_scope.verified(doc, note, steps=[invalid])
    assert not guide_scope.verified(doc, "주소가 회색으로 보여요.", "AI 결과 편집")


def test_validation_and_success_have_different_evidence():
    docs = query(MISSING, title="제출 완료 여부 불명확")
    assert [d.id for d in docs[:2]] == ["KRDS-0662", "SEED-0085"]
    assert "KRDS-0670" in {d.id for d in docs}
    assert all("성공" not in d.excerpt for d in docs)
    assert not guide_scope.verified(ref_for("LINE-0671"), MISSING)
    assert "SEED-0544" in {d.id for d in query("저장이 됐는지 결과를 모르겠어요")}


@pytest.mark.parametrize(
    ("note", "bad"),
    [
        ("등록 상품 옆의 0이 아직 등록이 안 된 건지 헷갈린다.", "TOSS-0022"),
        ("확인 칸이 비어 있어 비밀번호 재입력이 필요한 것 같다.", "KRDS-0673"),
        ("선택한 지역이 지정한 지역과 달라 보여서 다시 골라야 한다.", "KRDS-0375"),
        ("종료 시간이 비어 있어서 무엇부터 맞춰야 하는지 잠깐 멈칫했다.", "KRDS-0662"),
        ("주소가 비어 있어 아직 작성을 끝내지 않았다.", "KRDS-0663"),
        ("전화번호 칸이 비어 있어서 채워야 할 것 같다.", "KRDS-0592"),
        ("아래에 입력 항목이 또 있는지 모르겠다.", "KRDS-0333"),
        ("로그인 후 비밀번호 확인을 다시 요구한다.", "KRDS-0810"),
    ],
)
def test_no_source_from_action_or_title_alone(note, bad):
    d = ref_for(bad)
    assert bad not in {c.id for c in query(note, d.title, d.title)}
    assert not guide_scope.verified(d, note, d.title)


def test_tooling_never_offered_as_design_advice():
    idx = uiux_rag.get_index()
    ids = {c["id"] for c in idx.search("피그마 Publish 라이브러리 디자인 도구", top_k=80)}
    assert "TOSS-0022" not in ids
    assert not uiux_rag.design_material(next(x for x in idx.chunks if x["id"] == "TOSS-0022"))
    assert not query("등록 건수 0이 등록 전인지 헷갈린다.")


def test_document_and_proposed_change_are_checked_independently():
    doc = query(MISSING)[0]
    issue = issue_for(MISSING, ["누락된 입력칸으로 초점을 이동해 주세요."])
    assert review_guides.applies(issue, doc, proposal=True)
    for key, value in [
        ("url", "https://invalid.example"),
        ("id", "KRDS-0663"),
        ("page", 1),
        ("excerpt", "오류가 발생한 요소로 초점이 자동으로 이동하지 않아야 한다."),
    ]:
        assert not review_guides.applies(issue, doc.model_copy(update={key: value}), proposal=True)
    for step in ["완료 문구의 색상을 바꿔 주세요.", "초점을 이동하지 마세요."]:
        issue.fix.steps = [step]
        assert not review_guides.applies(issue, doc, proposal=True)
    assert review_guides.applies(issue, doc)


def test_previous_validation_suppresses_completion_candidate():
    issue = issue_for("설명만으로는 등록이 끝난 건지 바로 알기 어려웠다.")
    signal = SimpleNamespace(controls=[], previous_validation="필수 정보를 입력해 주세요.")
    row = issue.evidence[0]
    s = {review_guides.signal_id(row): signal}
    assert review_guides.for_improvement(issue, s)[1] == []
    signal.previous_validation = ""
    assert review_guides.for_improvement(issue, s)[1]
    assert not review_signals.validation_message("필수라는 단어를 봤다.")
    assert review_signals.validation_message("눌렀다. 화면 알림 “필수 정보를 입력해 주세요.”")


def test_same_component_does_not_authorize_another_observation():
    def state(note):
        return SimpleNamespace(
            page="A",
            flag="",
            component="버튼",
            ref=SimpleNamespace(element="제출"),
            observation=[dict(note=note, polarity="issue", dimension="이해")],
        )

    _, allowed = review_guides.for_evaluation(
        {"one": state(MISSING), "two": state("저장이 됐는지 모르겠어요")}
    )
    assert "KRDS-0662" in allowed["one"]
    assert "SEED-0544" in allowed["two"]
    assert not allowed["one"] & allowed["two"]


def test_specific_control_and_property_can_match_beyond_the_seed_rules():
    note = "라디오 버튼에 키보드 초점이 보이지 않아요."
    doc = query(note, "라디오 버튼")[0]
    assert "라디오 버튼" in doc.title and "키보드 초점" in doc.excerpt
    assert guide_scope.verified(doc, note)
    assert not guide_scope.verified(doc, "체크박스에 키보드 초점이 보이지 않아요.")


@pytest.mark.parametrize(
    ("step", "accepted"),
    [
        ("첫 번째 누락된 입력칸으로 초점을 이동해 주세요.", True),
        ("저장 결과를 상단 배너로 보여 주세요.", False),
        ("오류가 발생한 칸으로 초점을 이동하지 마세요.", False),
    ],
)
def test_improvement_uses_actual_step_not_summary(monkeypatch, step, accepted):
    import json

    from app.schemas.report import ReviewIssue
    from app.services import ux_improve

    issue = ReviewIssue(
        key="sample",
        page="order",
        label="주문",
        title="제출 여부가 불명확",
        principle="5.6",
        kind="error",
        hypothesis="입력 위치를 찾기 어려움",
        priority="개선 권장",
        basis="관찰",
        affected=1,
        exposed=1,
        evidence=issue_for(MISSING).evidence,
    )
    signal = SimpleNamespace(
        controls=[], context=lambda: {}, previous_validation="필수 정보를 입력해 주세요."
    )

    def respond(system, content, *args, **kwargs):
        record = json.loads(content[0])[0]
        assert record["evidence"][0]["next_action"] == "fill 상세 주소"
        assert "LINE-0671" not in {r["id"] for r in record["candidates"]}
        doc = next(d for d in record["candidates"] if d["id"] == "KRDS-0662")
        return {
            "fixes": [
                dict(
                    key=record["key"],
                    change="누락된 칸으로 초점 이동",
                    steps=[step],
                    retest="제출 후 다음 행동 확인",
                    source_id=doc["id"],
                    quote=doc["excerpt"],
                )
            ]
        }

    monkeypatch.setattr(ux_improve, "call_llm", respond)
    fix = ux_improve.improve([issue], {"P1T3": signal})["sample"]
    assert bool(fix.reference) == accepted
    assert fix.steps == [step]


def test_missing_corpus_does_not_reuse_previous_cache(monkeypatch):
    assert query(MISSING)
    monkeypatch.setattr(uiux_rag, "get_index", lambda: uiux_rag._RagIndex({}))
    assert not query(MISSING)


def test_alert_does_not_carry_across_people_or_pages():
    from app.schemas.report import PersonaResultOut

    base = {
        "action": "click",
        "target": "완료",
        "screen": "form",
        "turn": 1,
        "reason": "저장. 화면 알림 “필수 정보를 입력해 주세요.”",
    }

    def person(pid, to):
        return PersonaResultOut.model_validate(
            {
                "id": pid,
                "persona_id": str(pid),
                "act": {
                    "events": [
                        dict(base, to=to),
                        dict(turn=2, screen="form", action="scroll", reason="더 살펴본다"),
                    ],
                    "end": dict(result="explored", screen="form"),
                    "path": ["form", "form"],
                },
            }
        )

    _, signals = review_signals.collect(
        [person(1, "form"), person(2, "elsewhere")], {"form": {"id": "form", "label": "양식"}}
    )
    assert signals["P1T1"].validation_after
    assert signals["P1T2"].previous_validation == "필수 정보를 입력해 주세요."
    assert not signals["P2T2"].previous_validation
