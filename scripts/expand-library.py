"""Prepare extra age cohorts locally. Only --import-prepared writes to the library."""

import argparse
import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "data/persona_engine"
DEST = ROOT / "scratch/library-expansion-v3"
os.environ.setdefault("HF_HOME", str(ROOT / ".localtools/personalab/hf-cache"))
os.environ.setdefault("HF_HUB_OFFLINE", "1")
sys.path[:0] = [str(ENGINE), str(ENGINE / "scripts"), str(ROOT / "backend")]


def generate():
    import pandas as pd
    import make_viewer
    from src import config as cfg, donor, nvidia, engine, cards, checks

    existing = pd.concat([pd.read_parquet(f) for f in cfg.OUT.glob("panel_*.parquet")])
    excluded = set(existing.uuid)
    survey = donor.derive_donor(donor.load_donor())
    nv = nvidia.derive_nvidia(nvidia.load_nvidia_struct())
    nv = nv[~nv.uuid.isin(excluded)]
    jobs = [j for j in cfg.JOB_GROUPS if j != "학생"]
    # The original sets already cover university students and office workers in their 30s.
    groups = [
        (19, 29, 300),
        (30, 39, 300),
        (40, 49, 300),
        (50, 59, 400),
        (60, 120, 300),
    ]
    pending = []
    for low, high, n in groups:
        target = {
            "age": [low, high],
            "job": [j for j in jobs if low != 30 or j != "사무·관리"],
        }
        seed = 20261215 + low
        # Balance the six checked traits without splitting a donor's answers.
        # This is a quota sample. Its distribution checks are descriptive only.
        best = None
        pool = nv[nv.age.between(low, high)]
        for attempt in range(48):
            frame, report = engine.build_panel(
                target, n, seed + 100 * attempt, donor=survey, nv=pool
            )
            if report["shortfall"]:
                raise ValueError(f"후보 부족: {report['shortfall']}")
            if report["over_cap_n"]:
                continue
            differences = []
            for col, shares in report["expected"].items():
                observed = frame[col].astype(str).value_counts(normalize=True)
                for value, share in shares.items():
                    # Small categories need narrower tolerances than the largest ones.
                    tolerance = min(
                        0.05, max(0.015, 1.8 * (share * (1 - share) / n) ** 0.5)
                    )
                    differences.append((abs(observed.get(value, 0) - share), tolerance))
            imbalance = max(diff / tol for diff, tol in differences)
            if best is None or imbalance < best[0]:
                best = (imbalance, max(d[0] for d in differences), frame, report)
            if imbalance <= 1:
                break
        if best is None:
            raise ValueError(f"{low}세 이상 패널 응답자 재사용 상한 초과")
        imbalance, gap, frame, report = best
        report["sampling"] = {
            "max_gap": float(gap),
            "target_gap": 0.05,
            "worst_relative_gap": float(imbalance),
            "trials": attempt + 1,
            "excluded_baseline": len(excluded),
        }
        seed = report["seed"]
        print(
            low,
            len(frame),
            report["shortfall"],
            report["match_level_counts"],
            report["over_cap_n"],
            flush=True,
        )
        if report["shortfall"] or report["over_cap_n"]:
            raise ValueError("패널 인원 또는 응답자 사용 제한 확인 필요")
        pending.append((frame, report, f"panel_extra_{low}_{high}_n{n}_seed{seed}"))
    combined = pd.concat([f for f, _, _ in pending], ignore_index=True)
    if not combined.uuid.is_unique or set(combined.uuid) & excluded:
        raise ValueError("합성 인물 중복")
    # Read the cached text once. Check the cached row order against the UUID index.
    raw = (
        nvidia.nvidia_dataset()
        .take(combined["_row"].to_numpy(), columns=["uuid", *nvidia.TEXT_COLS])
        .to_pandas()
    )
    if raw.uuid.tolist() != combined.uuid.tolist():
        raise ValueError("합성 인물 원본 순서 불일치")
    combined = cards.add_cards(combined.join(raw[nvidia.TEXT_COLS]))
    if not combined.card_text.is_unique or set(combined.card_text) & set(
        existing.card_text
    ):
        raise ValueError("카드 본문 중복")
    DEST.mkdir(exist_ok=True, parents=True)
    offset = 0
    for frame, report, key in pending:
        panel = (
            combined.iloc[offset : offset + len(frame)].copy().reset_index(drop=True)
        )
        panel["persona_id"] = [
            f"E{i:04d}" for i in range(offset + 1, offset + 1 + len(frame))
        ]
        offset += len(frame)
        ck = checks.run_checks(panel, report)
        print(
            key,
            "distribution flags",
            [k for k, v in ck["dist"].items() if not v["ok"]],
            "warnings",
            report.get("grade_warnings"),
            flush=True,
        )
        if not all(v.get("ok", True) for v in ck.values()):
            raise ValueError(f"카드 품질 점검 실패 {key}: {ck}")
        panel.to_parquet(DEST / f"{key}.parquet")
        panel.to_csv(DEST / f"{key}.csv", index=False, encoding="utf-8-sig")
        (DEST / f"{key}_report.json").write_text(
            json.dumps(
                {"report": report, "checks": ck}, ensure_ascii=False, default=str
            ),
            encoding="utf-8",
        )
    cfg.OUT = DEST
    make_viewer.main()


async def validate(save):
    from sqlalchemy import select
    from app.core.db import SessionLocal, engine
    from app.models.persona_library import (
        PersonaLibraryEntry as Entry,
        PersonaLibraryPanel as Panel,
    )
    from app.services.persona.library_import import prepare_directory, import_prepared
    from app.repositories.persona_library import latest_panel_ids

    head = subprocess.check_output(
        ["git", "-c", f"safe.directory={ROOT.as_posix()}", "rev-parse", "HEAD"],
        cwd=ROOT,
        text=True,
    ).strip()
    prepared = prepare_directory(DEST, head, 1600)
    entries = [e["attributes_json"] for p in prepared for e in p["entries"]]
    if any(not a.get("behavior_lines") or not a.get("rule_lines") for a in entries):
        raise ValueError("행동 특성 또는 규칙 누락")
    print(
        "verified",
        len(entries),
        len({a["source"]["donor_pid"] for a in entries}),
        flush=True,
    )
    if not save:
        return
    try:
        async with SessionLocal() as session, session.begin():
            existing = dict(
                (
                    await session.execute(
                        select(Panel.panel_key, Panel.version_hash).where(
                            Panel.id.in_(latest_panel_ids())
                        )
                    )
                ).all()
            )
            for p in prepared:
                if (
                    p["panel_key"] in existing
                    and existing[p["panel_key"]] != p["version_hash"]
                ):
                    raise ValueError("같은 키의 다른 패널이 이미 있습니다.")
            result = await import_prepared(session, prepared)
            pairs = (
                await session.execute(
                    select(
                        Entry.attributes_json["source"]["nvidia_uuid"].astext,
                        Entry.attributes_json["card_text"].astext,
                    ).where(Entry.panel_id.in_(latest_panel_ids()))
                )
            ).all()
            if len({p[0] for p in pairs}) != len(pairs) or len(
                {p[1] for p in pairs}
            ) != len(pairs):
                raise ValueError("보관함 카드 중복. 가져오기를 취소합니다.")
        print(
            "added",
            sum(p["count"] for p in result if p["created"]),
            "total",
            len(pairs),
        )
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--import-prepared", action="store_true")
    args = parser.parse_args()
    if not args.import_prepared:
        generate()
    asyncio.run(validate(args.import_prepared))
