import csv
import json
from types import SimpleNamespace

from app.services.event_export import RunExport, action_profiles, make_event

SCREEN = {
    "id": "W1",
    "label": "점포 정보 수정",
    "elements": [{"id": "pl-15", "kind": "button", "text": "저장 완료"}],
}


def test_action_profiles_exclude_private_fields_and_non_synthetic():
    source = {"panel_key": "students", "synthetic": True, "donor_pid": "private-donor"}
    attrs = {
        "source": source,
        "card_text": "private-name",
        "profile": {"age": 21},
        "traits": {"novelty": "높음"},
        "behavior_lines": ["확인", "비교"],
    }
    one = SimpleNamespace(id=34, attributes_json=attrs)
    other = SimpleNamespace(id=35, attributes_json={"card_text": "private-other"})
    batch = action_profiles(19, 12, [one, other])
    assert "private" not in json.dumps(batch)
    assert list(batch) == ["s19-r12-34"]
    assert batch["s19-r12-34"]["age"] == 21
    assert batch["s19-r12-34"]["behavior_traits"] == "확인\n비교"
    assert "높음" in batch["s19-r12-34"]["personality_traits"]
    assert action_profiles(19, 12, [other]) == {}


def test_saved_sample_preserves_missing_metadata_and_review_group():
    event = make_event(
        3549,
        "E0083",
        24,
        SCREEN,
        {"action": "click", "target": "pl-15"},
        None,
        page_id="store_edit",
    )
    assert event["event_timestamp"] is None
    assert event["event_params"] == {
        "run_id": 3549,
        "page_id": "store_edit",
        "screen_id": "W1",
        "screen_name": "점포 정보 수정",
        "element_id": "pl-15",
        "element_name": "저장 완료",
        "element_type": "button",
        "action_sequence": 24,
        "action_status": None,
    }


def test_partial_run_has_failed_and_blocked_events_without_input_values(tmp_path):
    export = RunExport(1, 42)
    action = {
        "action": "click",
        "target": "pl-15",
        "status": "failed",
        "value": "private-input",
        "reason": "=unsafe()",
    }
    b = SimpleNamespace(id=35, attributes_json={"source": {"panel_key": "office"}})
    a = SimpleNamespace(id=34, attributes_json={"source": {"panel_key": "univ"}})
    export.record("P001", 0, SCREEN, action, None, "2026-01-01T00:00:01.000Z", participant=b)
    export.record(
        "P001",
        0,
        SCREEN,
        dict(action, stage="policy"),
        None,
        "2026-01-01T00:00:00.000Z",
        participant=a,
    )
    export.write(tmp_path)
    path = tmp_path / "study-1" / "run-42.json"
    data = path.read_text(encoding="utf-8")
    table = path.with_suffix(".csv").read_text(encoding="utf-8-sig")
    assert "private-input" not in data + table
    events = json.loads(data)
    rows = list(csv.DictReader(table.splitlines()))
    assert [r["페르소나"] for r in rows] == [e["persona_id"] for e in events] == ["P001", "P001"]
    assert (
        [r["참여자 ID"] for r in rows]
        == [e["user_id"] for e in events]
        == ["s1-r42-34", "s1-r42-35"]
    )
    assert (
        [r["페르소나 키"] for r in rows]
        == [e["persona_key"] for e in events]
        == ["univ:P001", "office:P001"]
    )
    assert [e["event_params"]["action_status"] for e in events] == ["blocked", "failed"]
    assert rows[0]["행동 이유"] == "'=unsafe()"
