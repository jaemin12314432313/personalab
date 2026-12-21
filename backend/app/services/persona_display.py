"""고객 응답용 최소 프로필. 원문과 엔진 속성은 DB에서만 사용한다."""

import json
import os
from copy import deepcopy

from app.core.config import AUDIENCE_TRAIT_OPTIONS, settings
from app.core.regions import region_name

_TRAIT_ALIASES: dict[str, tuple[str, ...]] = {
    "learning_ease": ("learning_ease", "learn"),
    "information_verification": ("information_verification", "info_check"),
    "online_transaction_familiarity": ("online_transaction_familiarity", "online_tx"),
    "privacy_concern": ("privacy_concern", "privacy"),
    "generative_ai_familiarity": ("generative_ai_familiarity", "ai"),
    "digital_skills": ("digital_skills", "digital_skill"),
    "help_availability": ("help_availability", "help"),
    "novelty": ("novelty",),
}

_ORIGINAL_ROW_ALIASES: dict[str, str] = {
    "learning_ease": "le_grade",
    "information_verification": "ic_grade",
    "online_transaction_familiarity": "ot_grade",
    "privacy_concern": "privacy_concern",
    "generative_ai_familiarity": "ai_familiarity",
    "digital_skills": "ds_level",
    "help_availability": "help_grade",
    "novelty": "ns_grade",
}


def _resolve_trait_value(key: str, traits: dict, existing: dict, original_row: dict):
    if key in existing and existing[key] is not None:
        return existing[key]
    for alias in _TRAIT_ALIASES.get(key, (key,)):
        if alias in traits and traits[alias] is not None:
            return traits[alias]
    raw_col = _ORIGINAL_ROW_ALIASES.get(key)
    if raw_col and raw_col in original_row and original_row[raw_col] is not None:
        return original_row[raw_col]
    return None


def grade(value):
    if isinstance(value, int | float):
        return "높음" if value >= 4 else "중간" if value >= 2 else "낮음"
    return str(value) if value in ("낮음", "중간", "높음", "미등록") else "미등록"


def display_alias(entry_id, fallback):
    from app.services.marketlog_fixture import alias

    if entry_id and alias(entry_id):
        return alias(entry_id)
    # Only the team launcher supplies aliases for the ten published synthetic cards.
    # Never derive a visible alias from a raw provider ID.
    if settings.local_tools_enabled and entry_id:
        aliases = json.loads(os.getenv("MARKETLOG_TEAM_ALIASES", "{}"))
        return aliases.get(str(entry_id), fallback)
    return fallback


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
    origin = {k: source[k] for k in ("library_entry_id", "library_panel_id", "stub") if k in source}
    if source.get("local_demo") is True:
        origin["local_demo"] = True
    if display_id:
        origin["persona_id"] = display_alias(source.get("library_entry_id"), display_id)
    origin["synthetic"] = True
    existing_audience = attributes.get("audience_traits") or {}
    original_row = attributes.get("original_row") or {}
    audience_traits = {
        key: value
        for key, values in AUDIENCE_TRAIT_OPTIONS.items()
        if type(value := _resolve_trait_value(key, traits, existing_audience, original_row))
        in (str, int)
        and value in values
    }
    return {
        "profile": visible,
        "traits": behaviors,
        "audience_traits": audience_traits,
        "card_text": summary,
        "source": origin,
    }
