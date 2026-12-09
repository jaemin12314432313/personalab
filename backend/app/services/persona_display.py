"""고객 응답용 최소 프로필. 원문과 엔진 속성은 DB에서만 사용한다."""

from copy import deepcopy

from app.core.config import AUDIENCE_TRAIT_OPTIONS
from app.core.regions import region_name


def grade(value):
    if isinstance(value, int | float):
        return "높음" if value >= 4 else "중간" if value >= 2 else "낮음"
    return str(value) if value in ("낮음", "중간", "높음", "미등록") else "미등록"


def public_attributes(attributes, display_id=""):
    profile = attributes.get("profile") or {}
    traits = attributes.get("traits") or {}
    source = attributes.get("source") or {}
    visible = {
        k: deepcopy(profile[k]) for k in ("age", "sex", "region", "job_group") if k in profile
    }
    if "region" in visible:
        visible["region"] = region_name(visible["region"])
    # 점수 v0.2부터 카드에는 기존 디지털 수용도 대신 학습 용이성을 쓴다. 있으면 그것을 보여 준다
    digital = grade(traits.get("learn") or traits.get("digital"))
    novelty = grade(traits.get("novelty"))
    privacy = grade(traits.get("privacy"))
    behaviors = {"digital": digital, "novelty": novelty, "privacy": privacy}
    if traits.get("help") in ("낮음", "중간", "높음"):
        behaviors["help"] = traits["help"]
    summary = (
        f"{visible.get('age', '')}세 · {visible.get('job_group', '사용자')} · "
        f"{visible.get('region', '지역 미등록')}. 새 서비스 적응 {digital}, 새로운 기능 친숙도 "
        f"{novelty}, 개인정보 우려 {privacy}."
    )
    # 실제 카드에서 화면 행동 문장만 따로 내려 준다(이름·성격 서술은 제외).
    # 이 밖에 나이·직업·성격 설명도 AI에게 전달된다
    lines = [x for x in attributes.get("behavior_lines") or [] if isinstance(x, str) and x.strip()]
    origin = {k: source[k] for k in ("library_entry_id", "library_panel_id", "stub") if k in source}
    if source.get("local_demo") is True:
        origin["local_demo"] = True
    if display_id:
        origin["persona_id"] = display_id
    origin["synthetic"] = True
    audience_traits = {
        key: value
        for key, values in AUDIENCE_TRAIT_OPTIONS.items()
        if type(value := traits.get(key)) in (str, int) and value in values
    }
    out = {
        "profile": visible,
        "traits": behaviors,
        "audience_traits": audience_traits,
        "card_text": summary,
        "source": origin,
    }
    if lines:
        out["behavior_lines"] = lines
    return out
