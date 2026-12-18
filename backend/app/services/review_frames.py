"""문제별 대표 장면을 동일 참여자·행동·화면에 묶어 독립 검토에 전달한다."""

import math
from collections import defaultdict

from app.core.config import REVIEW_AUDIT_IMAGES, REVIEW_FRAME_CHARS, TURN_NUMBER_OFFSET
from app.services.llm import image_part
from app.services.review_signals import signal_id


def moment(ref):
    return ref.persona_id, ref.turn - TURN_NUMBER_OFFSET


def visual(issue):
    return issue.kind in {"readability", "control"} or any(
        ref.dimension == "시각" for ref in issue.evidence
    )


def targets(issues, signals):
    """같은 이슈의 인원수보다 서로 다른 이슈의 확인 범위를 우선한다."""
    chosen = {}
    ordered = sorted(
        (i for i in issues if i.support == "reaction" and i.evidence),
        key=lambda i: (i.priority != "우선 수정", not visual(i), -i.affected),
    )
    for issue in ordered:

        def rank(ref):
            signal = signals[signal_id(ref)]
            return (
                not (signal.previous_validation or signal.validation_after),
                ref.severity != "blocking",
                not ref.element,
                moment(ref) not in chosen,
            )

        refs = [ref for ref in issue.evidence if signals[signal_id(ref)].eligible]
        if refs:
            chosen.setdefault(moment(min(refs, key=rank)), None)
        if len(chosen) >= REVIEW_AUDIT_IMAGES:
            break
    return list(chosen)


def region(screen, element):
    """유일하게 식별되는 요소만 화면에 대한 상대 좌표로 표시한다."""
    if not element:
        return None
    matches = [
        c.get("rect")
        for c in screen.get("elements") or []
        if isinstance(c, dict) and c.get("in_view") and c.get("text") == element
    ]
    if len(matches) != 1 or not isinstance(matches[0], dict):
        return None
    box = matches[0]
    vp = screen.get("viewport") or {}
    try:
        w, h = vp["width"], vp["height"]
        x, y, bw, bh = (box[k] for k in ("x", "y", "width", "height"))
        if not all(math.isfinite(n) for n in (w, h, x, y, bw, bh)) or min(w, h, bw, bh) <= 0:
            return None
        left, top, right, bottom = max(0, x), max(0, y), min(w, x + bw), min(h, y + bh)
        if left < right and top < bottom:
            return [left / w, top / h, right / w, bottom / h]
    except (KeyError, ValueError, TypeError, OverflowError):
        return None
    return None


def attachments(items, frames):
    """한 장면에 여러 반응이 있어도 이미지는 한 번만 전송한다."""
    refs = defaultdict(list)
    for code, issue in items.items():
        for n, ref in enumerate(issue.evidence, 1):
            key = moment(ref)
            if key in frames and frames[key][0].get("id") == ref.screen:
                refs[key].append((code, n, ref))
    links = {}
    parts = []
    size = 0
    for key in frames:
        if len(parts) // 2 >= REVIEW_AUDIT_IMAGES:
            break
        if key not in refs:
            continue
        screen, image = frames[key]
        if not isinstance(image, str) or size + len(image) > REVIEW_FRAME_CHARS:
            continue
        part = image_part(image)
        if part is None:
            continue
        size += len(image)
        ids = []
        for code, n, ref in refs[key]:
            tag = f"{code}/{n}"
            ids.append(tag)
            links[code, n] = {"frame": tag, "element_box": region(screen, ref.element)}
        parts.extend(["행동 직전 화면 " + ", ".join(ids), part])
    return parts, links
