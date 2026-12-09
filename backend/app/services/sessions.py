"""로그인한 브라우저 세션(쿠키·저장값)을 서버 메모리에만 잠시 둔다.

비밀번호는 로그인에 한 번만 쓰고 버린다. 여기에는 로그인된 상태만 남기고 DB·디스크에는 쓰지 않는다.
서버를 다시 켜거나 시간이 지나면 사라지므로 그때는 계정을 다시 입력해야 한다.
"""

import time

from app.core.config import BROWSER_SESSION_TTL_S

_STORE: dict[int, tuple[float, dict]] = {}


def put(study_id: int, state: dict) -> None:
    _STORE[study_id] = (time.monotonic() + BROWSER_SESSION_TTL_S, state)


def get(study_id: int) -> dict | None:
    item = _STORE.get(study_id)
    if item is None:
        return None
    if item[0] < time.monotonic():
        _STORE.pop(study_id, None)
        return None
    return item[1]


def drop(study_id: int) -> None:
    _STORE.pop(study_id, None)
