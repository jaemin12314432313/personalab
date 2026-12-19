"""관찰과 결론의 경계. 실제 브라우저와 저장 기록으로 검증하며 외부 호출은 하지 않는다."""

import json
from types import SimpleNamespace

import pytest

from app.schemas.report import PersonaResultOut, ReviewFix
from app.services import browser, feature_review, report, review_audit, review_signals
from tests.test_browser_journey import click, pages, stop
from tests.test_review_audit import fixture


@pytest.mark.parametrize("market,restricted", [("양동 시장", False), ("다른시장", True)])
async def test_manual_market_compared_in_browser(monkeypatch, market, restricted):
    monkeypatch.setattr(browser, "is_authorized_test_source", lambda _: True)
    source = pages(
        """<select><option>서울 망원시장</option>
        <option selected>목록에 없음 (직접 입력)</option></select>
        <input placeholder="시장 이름을 입력해주세요">
        <button onclick="location.href='1.html'">선택 완료</button>""",
        "<p>등록 전에 점포 위치를 먼저 입력해주세요</p><button>점포 정보</button>",
    )
    rows, annotations, screens = [], {}, {}

    async def save(turn, screen, image, action, row):
        rows.append(SimpleNamespace(**row))
        annotations[turn] = action
        screens[screen["id"]] = screen
        assert "value" not in action
        assert market not in json.dumps([screen, action], ensure_ascii=False)

    async def cancel():
        return False

    def decide(person, task, s, image, h):
        if not h:
            field = next(e for e in s["elements"] if e["kind"] == "input")
            return dict(action="fill", target=field["id"], value=market, reason="이름 입력")
        if len(h) == 1:
            key = "상황과 불일치해 확정할 수 없는 요소"
            assert bool(s["scenario_progress"].get(key)) == restricted
            if not restricted:
                return click(s, "선택 완료")
            return {
                **stop(),
                "observations": [
                    dict(
                        polarity="issue",
                        dimension="길찾기",
                        severity="blocking",
                        note="확정할 수 없어요",
                    )
                ],
            }
        assert s["scenario_progress"]["시장 일치 확인"]
        return stop()

    await browser.explore(
        source,
        {"exploration": "site", "focus": "양동시장에 있는 점포에서 상품 등록"},
        {},
        "탐색",
        5,
        save,
        cancel,
        decide=decide,
        allow_revisit=True,
    )
    person = PersonaResultOut(id=3, persona_id="A", act=report.build_act(rows, annotations))
    review, signals = review_signals.collect(
        [person], screens, {(3, k): v for k, v in annotations.items()}
    )
    assert not review.task_checks["상품 저장"]
    assert review.task_checks["지정 시장 일치"] == int(not restricted)
    if restricted:
        assert review.limitations["SCENARIO_GUARD"] == 1
        assert review.excluded_observations == ["3:2:0"]
        assert not signals["P3T2"].eligible
    else:
        assert signals["P3T1"].ref.next_action == "click 선택 완료"
        assert "점포 위치" in signals["P3T3"].ref.visible_notices[0]


def test_normal_fill_and_mixed_verdict_do_not_inflate_issues(monkeypatch):
    review, signals = fixture()
    for ref in review.issues[0].evidence[:1]:
        ref.note = "확인 칸이 비어 있어서 한 번 더 입력해야 합니다."
        signals[review_audit.signal_id(ref)].observation[0]["note"] = ref.note

    def answer(system, content, schema, check, **kwargs):
        row = dict(keep=[1, 2], pending=[], pending_reason="", earlier="", assessment_ok=False)
        other = dict(row, keep=[], pending=[1, 2], pending_reason="원인 구분 필요")
        assert check({"I1": row, "I2": dict(other, keep=[1])})
        assert check({"I1": row, "I2": dict(other, pending=[3])})
        assert check({"I1": row, "I2": dict(other, pending_reason="")})
        return {"I1": row, "I2": other}

    monkeypatch.setattr(review_audit, "call_llm", answer)
    review_audit.apply(review, signals)
    assert len(review.issues) == 1 and review.issues[0].affected == 1
    assert len(review.pending_checks) == 1
    assert review.pending_checks[0].reason == "원인 구분 필요"
    assert review.audit_counts["confirmed"] == review.audit_counts["pending"] == 1


def test_existing_notice_cannot_be_the_only_fix(monkeypatch):
    review, signals = fixture()
    issue = review.issues[0]
    notice = "점포 정보를 먼저 입력하세요."
    for ref in issue.evidence:
        ref.visible_notices = [notice]
        signals[review_audit.signal_id(ref)].ref.visible_notices = [notice]
    fix = ReviewFix(
        change="선행 조건 안내 추가",
        steps=["‘점포 정보를 먼저 입력하세요’ 문구를 표시해요."],
        retest="등록 전에 안내가 보인다",
    )

    def accept(system, content, *args, **kwargs):
        assert json.loads(content[0])["F1"]["observed"][0]["visible_notices"] == [notice]
        return {"F1": "accept"}

    monkeypatch.setattr(review_audit, "call_llm", accept)
    review_audit.attach_fixes(review, [issue], {issue.key: fix}, True, signals)
    assert issue.fix is None and issue.fix_status == "withheld"
    fix.steps = ["점포 정보 수정 화면으로 이동하는 링크를 추가해요."]
    assert not review_audit.repeats_existing_notice(issue, fix)


def test_preflight_does_not_invent_completed_actions():
    control = {"in_view": True, "text": "상품 등록"}
    source = {
        "site_map": {
            "feature_review": {
                "items": [{"name": "상품 등록", "status": "screen", "label": "상품 등록"}]
            }
        }
    }
    act = SimpleNamespace(
        path=["A"], events=[SimpleNamespace(action="click", target="상품 등록")] * 2
    )
    checks = feature_review.cross_check(
        source,
        {"priorities": ["상품 등록", "결제"]},
        [SimpleNamespace(id=2, act=act)],
        {"A": {"elements": [control, dict(control, text="결제", in_view=False)]}},
    )
    assert checks[0].preflight == "screen" and checks[0].seen == checks[0].acted == 1
    assert checks[1].preflight == "unknown" and checks[1].seen == checks[1].acted == 0
