"""실제 모델 호출 없이 두 에이전트의 경계와 행동 근거를 검증한다."""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.schemas.report import PersonaResultOut, ReviewFix, RunMetaOut
from app.services import review_guides, review_signals, runner, uiux_rag, ux_improve, ux_review
from app.services.llm import LLMError

SCREENS = {
    "A": {
        "id": "A",
        "url": "/terms",
        "label": "동의",
        "elements": [
            {"type": "checkbox", "required": True, "checked": False, "text": "개인정보"},
            {"text": "다음"},
        ],
    },
    "B": {
        "id": "B",
        "url": "/profile",
        "label": "정보 입력",
        "elements": [{"text": "휴대폰 번호"}],
    },
    "C": {
        "id": "C",
        "url": "/profile",
        "label": "정보 입력",
        "elements": [{"text": "휴대폰 번호"}],
    },
}


def result(pid, events, drop=None):
    return PersonaResultOut.model_validate(
        {
            "id": pid,
            "persona_id": f"AI{pid}",
            "act": {
                "events": [dict(turn=i + 1, **e) for i, e in enumerate(events)],
                "path": [e["screen"] for e in events] + ["C"],
                "end": {
                    "result": "drop" if drop else "complete",
                    "screen": "C",
                    "drop_reason": drop,
                },
            },
        }
    )


def data():
    action = {
        "action": "fill",
        "screen": "B",
        "target": "휴대폰 번호",
        "reason": "수집 목적이 궁금해요",
    }
    return [
        result(
            1, [{"action": "click", "target": "다음", "screen": "A", "to": "B"}, action, action]
        ),
        result(
            2,
            [
                {
                    "action": "abandon",
                    "screen": "C",
                    "drop_reason": "PRIVACY",
                    "reason": "이유가 없어 중단해요",
                }
            ],
            "PRIVACY",
        ),
        result(3, [action], "NAVIGATION_LOST"),
        result(4, [action], "MAX_TURNS"),
        PersonaResultOut(id=5, persona_id="AI5"),
    ]


def diagnosis(**changes):
    draft = {
        "title": "개인정보 수집 목적 불명확",
        "hypothesis": "수집 이유 안내가 부족할 수 있어요",
        "principle": "5.7",
        "element": "휴대폰 번호",
        "kind": "privacy",
        "evidence": ["P1T2", "P1T3", "P2T1"],
    }
    return {"issues": [{**draft, **changes}]}


def test_reactions_are_independent_of_abandonment_and_count_once_per_person():
    event = {
        "action": "fill",
        "screen": "B",
        "target": "휴대폰 번호",
        "observations": [
            {"dimension": "신뢰", "polarity": "issue", "severity": "minor", "note": "왜 묻죠?"},
            {"dimension": "시각", "polarity": "good", "note": "버튼은 잘 보여요."},
        ],
    }
    done = [result(1, [event, event]), result(2, [event])]
    review, signals = review_signals.collect(
        done + [data()[1].model_copy(update={"id": 3})], SCREENS
    )
    m = review.metrics
    assert (m.friction_people, m.positive_people, m.reached_with_friction) == (2, 2, 2)
    assert m.abandoned == 1
    assert review.page_by_screen["B"] == review.page_by_screen["C"]
    draft = diagnosis(evidence=["P1T1", "P1T2", "P2T1"])
    assert ux_review.validate(draft, signals) is None
    ux_review.assemble(review, signals, ux_review.Diagnosis.model_validate(draft).issues)
    issue = review.issues[0]
    assert issue.priority == "개선 권장" and issue.affected == 2
    assert issue.evidence[0].note == "왜 묻죠?"
    assert all(e.action == "fill" for e in issue.evidence)


def test_counts_do_not_infer_abandonment_or_double_count_people():
    review, signals = review_signals.collect(data(), SCREENS)
    profile = review_signals.page_key(SCREENS["B"])
    assert review.page_labels[profile] == "정보 입력"
    assert review.abandoned_by_page[profile] == 1
    assert sum(review.abandoned_by_page.values()) == review.metrics.abandoned
    m = review.metrics
    assert m.friction_people == 0
    assert (m.participants, m.reached, m.abandoned, m.stopped, m.missing) == (4, 1, 1, 2, 1)
    assert (m.fills, m.repeated, m.unchecked_transitions) == (4, 1, 1)
    draft = ux_review.Diagnosis.model_validate(diagnosis()).issues
    ux_review.assemble(review, signals, draft + draft)
    assert len(review.issues) == 2
    unchecked, privacy = sorted(review.issues, key=lambda i: i.kind, reverse=True)
    assert unchecked.kind == "unchecked" and unchecked.evidence[0].turn == 1
    assert (privacy.affected, privacy.exposed, len(privacy.evidence)) == (2, 4, 3)
    assert (
        RunMetaOut.model_validate({"engine": "llm", "review": review.model_dump()}).review == review
    )


@pytest.mark.parametrize(
    "change",
    [
        {"evidence": ["P1T11"]},
        {"evidence": []},
        {"principle": "9"},
        {"evidence": ["P1T1", "P1T2"]},
        {"element": "없는 요소"},
        {"complete": "예"},
    ],
)
def test_bad_diagnosis_is_rejected(change):
    _, signals = review_signals.collect(data(), SCREENS)
    assert ux_review.validate(diagnosis(**change), signals)
    assert ux_review.validate(diagnosis(), signals) is None


def test_indexed_element_must_be_visible_in_every_cited_event(monkeypatch):
    screens = {
        "B": {
            "id": "B",
            "url": "/items",
            "label": "Items",
            "elements": [
                {"text": "C1", "in_view": True},
                {"text": "below", "in_view": False},
                {"text": "upload\nChoose an image", "in_view": True},
            ],
        },
        "C": {"id": "C", "url": "/items", "label": "Items", "elements": []},
    }
    people = [
        result(
            1,
            [
                {"action": "click", "screen": "B", "target": "upload\nChoose an image"},
                {"action": "scroll", "screen": "C", "target": "아래로 스크롤"},
            ],
        )
    ]
    review, signals = review_signals.collect(people, screens)
    monkeypatch.setattr(review_guides, "for_evaluation", lambda _: ({}, {}))

    def respond(system, contents, schema, check, **kwargs):
        payload = json.loads(contents[0])
        names = payload["element_names"]
        assert "below" not in names.values()
        assert not set(names) & set(names.values())
        key = next(k for k, v in names.items() if "upload" in v)
        assert key in schema["$defs"]["Draft"]["properties"]["element"]["enum"]
        assert key in payload["events"][0]["element_ids"]
        assert payload["element_evidence"][key] == ["P1T1"]
        message = check(diagnosis(element=key, evidence=["P1T1", "P1T2"]))
        assert key in message and "P1T2" in message and "P1T1" not in message
        assert "upload" not in message
        valid = diagnosis(element=key, evidence=["P1T1"])
        assert check(valid) is None
        return valid

    monkeypatch.setattr(ux_review, "call_llm", respond)
    (draft,) = ux_review.evaluate("upload", review.metrics, signals, {})
    assert draft.element == "upload\nChoose an image"


@pytest.mark.parametrize("citation", ["valid", "foreign", "invented"])
def test_only_matching_issue_and_exact_source_can_be_quoted(citation, monkeypatch):
    review, signals = review_signals.collect(data(), SCREENS)
    ux_review.assemble(review, signals, ux_review.Diagnosis.model_validate(diagnosis()).issues)
    issue = next(f for f in review.issues if f.kind == "privacy")
    quote = "사용자에게 입력이 필요한 이유를 명확하게 설명하는 것이 좋다."

    def respond(*args, **kwargs):
        return {
            "fixes": [
                {
                    "key": issue.key,
                    "change": "입력 목적을 표시",
                    "steps": ["입력칸 아래에 해당 정보의 사용 목적을 표시해 주세요."],
                    "retest": "입력 전 목적 확인",
                    "quote": quote if citation != "invented" else "이것은 원문에 없는 내용입니다.",
                    "source_id": "KRDS-0581" if citation != "foreign" else "KRDS-9999",
                }
            ]
        }

    monkeypatch.setattr(ux_improve, "call_llm", respond)
    fix = ux_improve.improve([issue], signals)[issue.key]
    assert fix.steps == ["입력칸 아래에 해당 정보의 사용 목적을 표시해 주세요."]
    assert bool(fix.reference) == (citation == "valid")
    if fix.reference:
        assert fix.reference.excerpt == quote and fix.reference.page == 754


@pytest.mark.parametrize(
    ("note", "expected"),
    [
        ("글씨가 작고 회색이라 잘 안 보여요", "SEED-0081"),
        ("휴대폰 번호 왜 수집하는지 모르겠어요", "KRDS-0581"),
        ("목록에는 자세히 보기만 있어서 일단 눌렀어요.", "KRDS-0318"),
        ("인증번호를 보냈는지 모르겠어요.", "SEED-0544"),
        ("버튼이 작아서 잘못 눌렀어요", "KRDS-0342"),
    ],
)
def test_everyday_language_finds_relevant_sources(note, expected):
    assert expected in {doc.id for doc in review_guides.search("", "", note, 2)}


@pytest.mark.parametrize("mode", ["valid", "other_event", "invented", "unavailable"])
def test_evaluation_guides_stay_with_cited_events_and_survive_improvement(mode, monkeypatch):
    def event(note, dimension):
        return {
            "screen": "B",
            "action": "fill",
            "target": "휴대폰 번호",
            "observations": [{"dimension": dimension, "polarity": "issue", "note": note}],
        }

    people = [
        result(1, [event("휴대폰 번호 왜 수집하는지 모르겠어요", "신뢰")]),
        result(2, [event("연락처가 왜 필요한가요", "신뢰")]),
        result(3, [event("글씨가 작고 회색이라 잘 안 보여요", "시각")]),
    ]
    review, signals = review_signals.collect(people, SCREENS)
    if mode == "unavailable":
        monkeypatch.setattr(
            uiux_rag, "get_index", lambda: (_ for _ in ()).throw(FileNotFoundError())
        )
    quote = "사용자에게 입력이 필요한 이유를 명확하게 설명하는 것이 좋다."

    def evaluate(system, content, schema, check, **kwargs):
        prompt = json.loads(content[0])
        assert schema["$defs"]["Draft"]["properties"]["evidence"]["items"]["enum"] == [
            e["id"] for e in prompt["events"]
        ]
        if mode == "unavailable":
            assert not prompt["guides"]
        else:
            assert "KRDS-0581" in prompt["events"][0]["guide_ids"]
            assert "SEED-0081" in prompt["events"][2]["guide_ids"]
        other = mode == "other_event"
        data = diagnosis(
            evidence=["P1T1", "P2T1"],
            source_id="SEED-0081" if other else "KRDS-0581",
            quote="문서에 없는 완전히 새로운 문장을 만든 경우"
            if mode == "invented"
            else (
                "색상만으로 정보를 전달하지 않고, 텍스트, "
                "아이콘 등 다른 시각적 요소와 함께 제공합니다."
            )
            if other
            else quote,
            application="입력 전 휴대폰 번호 수집 이유를 알기 어려움",
        )
        assert check(data) is None
        return data

    monkeypatch.setattr(ux_review, "call_llm", evaluate)
    drafts = ux_review.evaluate("가입", review.metrics, signals, {})
    ux_review.assemble(review, signals, drafts)
    issue = review.issues[0]
    assert issue.affected == 2
    if mode != "valid":
        assert issue.guideline is None and not issue.guideline_note
        return
    assert issue.guideline.id == "KRDS-0581" and issue.guideline.excerpt == quote
    assert issue.guideline_note and issue.guideline.page == 754
    assert (
        RunMetaOut.model_validate({"engine": "llm", "review": review.model_dump()}).review == review
    )

    def improve(system, content, schema, check, **kwargs):
        item = json.loads(content[0])[0]
        assert len(item["evidence"]) == 2
        assert item["assessment"]["guide"]["id"] == "KRDS-0581"
        return {
            "fixes": [
                {
                    "key": issue.key,
                    "change": "번호 입력칸에 수집 이유 안내",
                    "steps": ["전화번호 입력칸 아래에 수집 이유를 명시해 주세요."],
                    "retest": "입력 전에 수집 목적을 찾는지 확인",
                    "source_id": "KRDS-0581",
                    "quote": quote,
                }
            ]
        }

    monkeypatch.setattr(ux_improve, "call_llm", improve)
    assert ux_improve.improve([issue], signals)[issue.key].reference == issue.guideline


def test_legacy_fix_and_new_proposal_contract():
    legacy = {"change": "주소 검색 안내", "retest": "도움 없이 주소를 찾아 선택한다."}
    assert ReviewFix.model_validate(legacy).steps == []
    fix = dict(legacy, key="A", source_id="", quote="")
    candidates = {"A": {}}
    for steps in ([], ["  "], ["주소 검색 안내."], ["구체적인 안내"] * 2, ["a", "b", "c", "d"]):
        assert ux_improve.validate({"fixes": [dict(fix, steps=steps)]}, candidates)
    fix["steps"] = ["지도 위에 검색창을 고정해 주세요.", "검색창 안에 주소 예시를 표시해 주세요."]
    assert ux_improve.validate({"fixes": [fix]}, candidates) is None
    for summary in ("두 줄\n요약", "가" * 46):
        assert ux_improve.validate({"fixes": [dict(fix, change=summary)]}, candidates)


def test_empty_search_never_matches_on_tags_alone():
    assert not uiux_rag.retrieve_guidelines(
        "qwertyuiopz", heuristics=["h8"], drop_reasons=["PRICE"]
    )
    assert not uiux_rag.issue_candidates("", "", "", 4)
    assert ux_improve.validate({"fixes": []}, {"A": {}})


async def test_partial_review_preserves_only_verified_issues_after_retries(monkeypatch):
    for obj, name in [
        (runner.run_repo, "list_act_logs"),
        (runner.workflow_repo, "annotations"),
        (runner.workflow_repo, "observed_screens_meta"),
    ]:
        monkeypatch.setattr(obj, name, AsyncMock(return_value=[]))
    monkeypatch.setattr(runner, "build_results", lambda *args: data())
    monkeypatch.setattr(review_guides, "for_evaluation", lambda _: ({}, {}))

    def mixed(system, content, schema, check, **kwargs):
        answer = diagnosis(evidence=["P1T3", "P2T1"])
        answer["issues"].extend(diagnosis(element="없는 입력란")["issues"])
        assert check(answer)
        assert check(diagnosis(evidence=["P999T1"]))
        raise LLMError("재시도 소진")

    monkeypatch.setattr(ux_review, "call_llm", mixed)

    def improve(issues, signals):
        return {i.key: ReviewFix(change="안내 추가", retest="안내 확인") for i in issues}

    monkeypatch.setattr(ux_improve, "improve", improve)
    report = await runner.review_run(
        None, SimpleNamespace(id=1), [], SCREENS, "가입", True, AsyncMock(return_value=False)
    )
    assert report.evaluation == "partial"
    assert report.improvement == "ready"
    assert [i.title for i in report.issues if i.kind != "unchecked"] == [
        "개인정보 수집 목적 불명확"
    ]


async def test_improvement_failure_preserves_diagnosis(monkeypatch):
    for obj, name in [
        (runner.run_repo, "list_act_logs"),
        (runner.workflow_repo, "annotations"),
        (runner.workflow_repo, "observed_screens_meta"),
    ]:
        monkeypatch.setattr(obj, name, AsyncMock(return_value=[]))
    monkeypatch.setattr(runner, "build_results", lambda *args: data())
    monkeypatch.setattr(
        ux_review, "evaluate", lambda *args: ux_review.Diagnosis.model_validate(diagnosis()).issues
    )

    def fail(*args):
        raise LLMError("호출 실패")

    monkeypatch.setattr(ux_improve, "improve", fail)
    run = SimpleNamespace(id=1)
    report = await runner.review_run(
        None, run, [], SCREENS, "가입", True, AsyncMock(return_value=False)
    )
    assert report.evaluation == "ready" and report.improvement == "failed"
    assert len(report.issues) == 2 and all(not issue.fix for issue in report.issues)
    with pytest.raises(runner.browser.BrowserCancelled):
        await runner.review_run(
            None, run, [], SCREENS, "가입", True, AsyncMock(side_effect=[False, True])
        )
