"""Read only the seller's Naver keys, never the studio or database credentials."""

import os
from pathlib import Path

from dotenv import dotenv_values

NAMES = ("NAVER_CLIENT_ID", "NAVER_CLIENT_SECRET")


def map_settings(root, market):
    path = root / ".localtools/m17/naver-env-path.txt"
    files = [market / ".env", root / ".env"]
    if path.is_file():
        files.insert(0, Path(path.read_text(encoding="utf-8-sig").strip()))
    for source in [
        os.environ,
        *(
            dotenv_values(f, interpolate=False, encoding="utf-8-sig")
            for f in files
            if f.is_file()
        ),
    ]:
        values = {k: (source.get(k) or "").strip() for k in NAMES}
        if all(values.values()):
            return values
    raise SystemExit(
        "네이버 지도 키가 없습니다. docs/MARKETLOG17.md의 지도 설정을 확인하세요."
    )
