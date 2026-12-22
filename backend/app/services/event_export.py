"""실행별로 입력값과 캡처를 제외한 행동 기록을 로컬에 저장한다."""

import csv
import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from app.core.config import TURN_NUMBER_OFFSET
from app.services.review_views import page_key, view_shape

log = logging.getLogger(__name__)

EVENTS = {
    "click": "ui_click",
    "fill": "ui_input",
    "scroll": "ui_scroll",
    "hover": "ui_hover",
    "drag": "ui_drag",
    "long_press": "ui_long_press",
    "abandon": "task_abandon",
    "complete": "task_complete",
    "explored": "task_explored",
    "limited": "task_limited",
    "stop": "task_stop",
}


def now_utc() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def make_event(run_id, user_id, sequence, screen, action, timestamp, *, page_id=None, row=None):
    """브라우저의 target은 요소 ID, 수동 프로토타입의 target은 표시 문구다."""
    kind = action.get("action")
    target = action.get("target")
    elements = screen.get("elements") or []
    element = next((e for e in elements if target and e.get("id") == target), {})
    if not element and row and row.get("target"):
        matches = [e for e in elements if e.get("text") == row["target"]]
        if len(matches) == 1:
            element = matches[0]
    name = view_shape(screen)[0] or screen.get("label") or screen["id"]
    status = action.get("status")
    if action.get("stage") == "policy":
        status = "blocked"
    elif (
        status is None
        and row
        and kind in ("click", "fill", "scroll", "hover", "drag", "long_press")
    ):
        status = "success"
    return {
        "user_id": str(user_id),
        "event_name": EVENTS.get(kind, "ui_error"),
        "event_timestamp": timestamp,
        "event_params": {
            "run_id": run_id,
            "page_id": page_id or page_key(screen),
            "screen_id": screen["id"],
            "screen_name": name,
            "element_id": element.get("id") or target,
            "element_name": element.get("text") or (row or {}).get("target")
            if kind != "scroll"
            else None,
            "element_type": element.get("kind") or element.get("type"),
            "action_sequence": sequence,
            "action_status": status,
        },
    }


def _cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


class RunExport:
    def __init__(self, study_id: int, run_id: int):
        self.study_id = study_id
        self.run_id = run_id
        self.records = []

    def record(self, user_id, turn, screen, action, row, timestamp):
        try:
            event = make_event(
                self.run_id, user_id, turn + TURN_NUMBER_OFFSET, screen, action, timestamp, row=row
            )
            params = event["event_params"]
            detail = row or action
            self.records.append(
                (
                    event,
                    (
                        user_id,
                        params["action_sequence"],
                        params["screen_name"],
                        action.get("action"),
                        detail.get("target") if row else params["element_name"],
                        detail.get("reason"),
                        detail.get("drop_reason"),
                        timestamp,
                        params["screen_id"],
                        params["action_status"],
                    ),
                )
            )
        except Exception:
            log.exception("행동 내보내기 변환 실패 run_id=%s turn=%s", self.run_id, turn)

    def write(self, root: Path):
        """같은 순서로 두 파일을 완성한 후 공개한다. 저장 오류는 실행 결과에 영향이 없다."""
        try:
            directory = root / f"study-{self.study_id}"
            directory.mkdir(parents=True, exist_ok=True)
            records = sorted(self.records, key=lambda item: item[1][:2])
            with TemporaryDirectory(dir=directory) as tmp:
                stem = f"run-{self.run_id}"
                data = Path(tmp) / f"{stem}.json"
                table = Path(tmp) / f"{stem}.csv"
                data.write_text(
                    json.dumps([event for event, _ in records], ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                with table.open("w", encoding="utf-8-sig", newline="") as file:
                    writer = csv.writer(file)
                    writer.writerow(
                        [
                            "페르소나",
                            "행동 순서",
                            "화면",
                            "행동",
                            "대상",
                            "행동 이유",
                            "이탈 사유 코드",
                            "기록 시각(UTC)",
                            "화면 ID",
                            "조작 상태",
                        ]
                    )
                    for _, values in records:
                        writer.writerow(map(_cell, values))
                for path in (data, table):
                    path.replace(directory / path.name)
            return directory / data.name
        except Exception:
            log.exception("행동 파일 저장 실패 run_id=%s", self.run_id)
