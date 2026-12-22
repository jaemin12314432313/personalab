import csv
import json

from app.services.event_export import RunExport, make_event

SCREEN = {
    "id": "W1",
    "label": "점포 정보 수정",
    "elements": [{"id": "pl-15", "kind": "button", "text": "저장 완료"}],
}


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
    export.record("B", 0, SCREEN, action, None, "2026-01-01T00:00:01.000Z")
    export.record("A", 0, SCREEN, dict(action, stage="policy"), None, "2026-01-01T00:00:00.000Z")
    export.write(tmp_path)
    path = tmp_path / "study-1" / "run-42.json"
    data = path.read_text(encoding="utf-8")
    table = path.with_suffix(".csv").read_text(encoding="utf-8-sig")
    assert "private-input" not in data + table
    events = json.loads(data)
    rows = list(csv.DictReader(table.splitlines()))
    assert [r["페르소나"] for r in rows] == [e["user_id"] for e in events] == ["A", "B"]
    assert [e["event_params"]["action_status"] for e in events] == ["blocked", "failed"]
    assert rows[0]["행동 이유"] == "'=unsafe()"
