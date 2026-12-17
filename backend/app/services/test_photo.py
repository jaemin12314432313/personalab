"""Raster images provided by a researcher for use in an authorized test site."""

import base64
import binascii
import re

MAX_BYTES = 2 * 1024 * 1024
MAX_DATA_URL_LENGTH = 4 * ((MAX_BYTES + 2) // 3) + 32
DATA_URL = re.compile(r"^data:(image/(?:jpeg|png|webp));base64,([A-Za-z0-9+/=]+)$")
EXTENSIONS = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}


def decode(data_url: str) -> tuple[dict, bytes]:
    if len(data_url) > MAX_DATA_URL_LENGTH:
        raise ValueError("2MB 이하의 테스트 사진을 선택해 주세요.")
    match = DATA_URL.fullmatch(data_url)
    if not match:
        raise ValueError("JPG, PNG, WebP 사진만 첨부할 수 있어요.")
    mime, encoded = match.groups()
    try:
        data = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        raise ValueError("사진 파일을 읽지 못했어요.") from None
    raster_header = {
        "image/jpeg": data.startswith(b"\xff\xd8\xff"),
        "image/png": data.startswith(b"\x89PNG\r\n\x1a\n"),
        "image/webp": data[:4] == b"RIFF" and data[8:12] == b"WEBP",
    }
    if len(data) > MAX_BYTES or not raster_header[mime]:
        raise ValueError("2MB 이하의 올바른 JPG, PNG, WebP 사진을 선택해 주세요.")
    return {"name": f"test-photo.{EXTENSIONS[mime]}", "mime": mime, "size": len(data)}, data


def accepts(accept: str | None, metadata: dict) -> bool:
    formats = [value.strip().lower() for value in (accept or "").split(",") if value.strip()]
    if not formats:
        return True
    mime = metadata["mime"]
    extension = "." + EXTENSIONS[mime]
    compatible = {mime, extension, "image/*", "*/*"}
    if mime == "image/jpeg":
        compatible.add(".jpeg")
    return any(value in compatible for value in formats)
