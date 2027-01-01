"""검색 후보 선정과 인용 채택은 별도로 검증한다. 네트워크나 모델은 필요 없다."""

from types import SimpleNamespace

import pytest

from app.services import guide_matching, review_guides, uiux_rag
from app.services.review_signals import component_for


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("전화번호 입력 칸에 왜 내 정보를 수집하는지 모르겠다", "KRDS-0581"),
        ("선택한 탭의 선택 상태가 헷갈림", "KRDS-0276"),
        ("검색 결과가 없어서 다음 단계가 막힘", "KRDS-0760"),
        ("예약 종료시간 입력 전 상태 불명확", "KRDS-0376"),
        ("카메라 사용 불가 대체 방법 없음", "SEED-0085"),
        ("녹음 권한 거부로 사용할 수 없어요", "KRDS-0661"),
        ("배송 주소 필수 입력 표시 부족", "KRDS-0670"),
        ("입력 오류 발생 후 수정 위치 혼동", "KRDS-0662"),
        ("비밀번호 확인칸 재입력 필요", "KRDS-0523"),
        ("저장됐는지 피드백 부족", "SEED-0544"),
        ("신청을 시작하기 전에 무엇을 준비해야 할지 모르겠어요", "TOSS-0282"),
    ],
)
def test_query_intent(title, expected):
    docs = uiux_rag.issue_candidates(title, "", "", 3)
    assert expected in [d.id for d in docs[:2]]
    assert len({d.id for d in docs}) == len(docs) <= 3
    assert [d.id for d in uiux_rag.issue_candidates(title, "", "", 1)] == [docs[0].id]


@pytest.mark.parametrize(
    ("title", "context"),
    [
        ("브레드크럼", "어디서 시작하는지 모르겠음"),
        ("Safe Area", "필수 입력 안내가 부족함"),
        ("로그아웃", "종료 시간 선택"),
        ("토글 스위치", "지역의 선택 상태"),
        ("스피너", "메뉴를 선택하기 어려움"),
        ("비밀번호를 표시할 수 있는 옵션", "비밀번호 확인칸 재입력 필요"),
        ("비활성화 상태의 입력폼 제출", "시작 전 조건이 불명확"),
        ("셀렉트", "[입력 필드] 예약 시간"),
        ("텍스트 입력 필드", "[선택 목록] 카드 선택"),
    ],
)
def test_specialist_guides_require_evidence(title, context):
    assert not guide_matching.compatible(title, context)


def test_component_does_not_guess():
    options = [{"kind": "select", "text": "주소"}]
    other = {"kind": "input", "text": "주소"}
    assert component_for(options + [other], "주소") == ""
    assert component_for(options + [dict(other, in_view=False)], "주소") == "선택 목록"
    assert component_for(options, "주소 검색") == ""
    assert component_for([dict(other, type="radio")], "주소") == "라디오 버튼"


def test_quote_keeps_source_and_rejects_missing_negation():
    doc = uiux_rag.issue_candidates("배송 주소 필수 입력 표시 부족", "", "", 1)[0]
    source = doc.model_copy(update={"excerpt": "필수 항목을\n   선택 항목으로 표시하지 않는다."})
    ref = review_guides.citation(source, "필수 항목을 선택 항목으로 표시하지 않는다.")
    assert ref == source
    assert review_guides.citation(source, "필수 항목을 선택 항목으로 표시") is None
    assert review_guides.citation(source, "필수 항목을 선택 항목으로 표시한다.") is None
    assert review_guides.citation(None, source.excerpt) is None


def test_guide_budget_rotates_pages_and_respects_exclusions(monkeypatch):
    def signal(page, target, flag=""):
        return SimpleNamespace(
            page=page,
            component="버튼",
            flag=flag,
            ref=SimpleNamespace(element=target),
            observation=[dict(dimension="UI", polarity="issue", note="다음 버튼을 찾기 어렵다")],
        )

    signals = {
        "a": signal("예약", "일정"),
        "b": signal("예약", "날짜"),
        "c": signal("결제", "금액"),
        "d": signal("취소", "삭제", "limited"),
        "e": signal("예약", "일정"),
    }
    monkeypatch.setattr(review_guides, "REVIEW_GUIDE_QUERIES", 2)
    monkeypatch.setattr(review_guides, "search", lambda _, t, *args: [SimpleNamespace(id=t)])
    # 이 테스트의 가짜 문서에는 본문이 없으므로 출처 대조도 동일한 가짜 대상으로 한정한다.
    monkeypatch.setattr(
        review_guides.guide_scope, "verified", lambda doc, note, target: doc.id == target
    )
    _, allowed = review_guides.for_evaluation(signals)
    assert allowed == {"a": {"[버튼] 일정"}, "e": {"[버튼] 일정"}, "c": {"[버튼] 금액"}}


def test_component_scope_cannot_be_added_by_proposed_fix():
    issue = SimpleNamespace(
        title="입력란 구분이 어렵다",
        element="",
        evidence=[],
        fix=SimpleNamespace(change="토글 스위치 추가", steps=[]),
    )
    doc = SimpleNamespace(title="토글 스위치", excerpt="토글 스위치로 설정을 변경한다.")
    assert not review_guides.applies(issue, doc, proposal=True)
