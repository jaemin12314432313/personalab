from copy import deepcopy
from uuid import uuid4

from sqlalchemy import func, select

from app.models import LocalDemoStudy, Persona, Product, Prototype, Run, Study, Task, User
from app.models.workflow import BrowserEvidence, RunControl, StudyWorkflow


def copied_source(value, needs_reconnect=False):
    source = deepcopy(value)
    source.pop("saved_sample", None)
    source.pop("run_meta", None)  # 이전 회차의 분석과 사용량은 복사하지 않는다
    # 수정 회차: 고친 화면을 다시 받아야 하므로 '다시 연결 필요' 표시를 달아 둔다(연결하면 사라진다)
    if needs_reconnect and source.get("kind") in ("web", "html"):
        source["needs_reconnect"] = True
    if source.get("exploration"):
        job = source["exploration"]
        job["id"] = uuid4().hex
        job.pop("worker_token", None)
        if job["status"] in ("queued", "running", "pausing"):
            job.update(status="paused", reason="copied")
    return source


async def get(session, study_id):
    return await session.get(StudyWorkflow, study_id)


async def run_meta(session, study_id, run_id):
    row = await get(session, study_id)
    return ((row.source_json or {}).get("run_meta") or {}).get(str(run_id)) if row else None


async def save_run_meta(session, study_id, run_id, meta):
    """실행 조건·사용량을 워크플로 source_json의 run_meta에 남긴다(DB 구조 변경 없이)."""
    row = await ensure(session, study_id)
    source = dict(row.source_json or {})
    metas = dict(source.get("run_meta") or {})
    metas[str(run_id)] = meta
    source["run_meta"] = metas
    row.source_json = source
    await session.commit()


async def ensure(session, study_id):
    row = await get(session, study_id)
    if row is None:
        row = StudyWorkflow(
            study_id=study_id, root_study_id=study_id, revision=1, source_json={}, scope_json={}
        )
        session.add(row)
        await session.flush()
    return row


async def save(session, study_id, source=None, scope=None):
    row = await ensure(session, study_id)
    if source is not None:
        row.source_json = deepcopy(source)
    if scope is not None:
        row.scope_json = deepcopy(scope)
    await session.commit()
    return row


async def revisions(session, study_id):
    current = await get(session, study_id)
    root = current.root_study_id if current else study_id
    rows = list(
        (
            await session.execute(
                select(Study, StudyWorkflow)
                .join(StudyWorkflow, StudyWorkflow.study_id == Study.id)
                .where(StudyWorkflow.root_study_id == root)
                .order_by(StudyWorkflow.revision.desc())
            )
        ).all()
    )
    if not rows:
        return [(await session.get(Study, study_id), None)]
    return rows


BLANK_KEEP = ("product_kind", "viewport", "product_id", "test_title")


def blank_scope(scope, note):
    """대상 사용자·참여 구성·탐색 범위는 비우고, 같은 앱·웹임을 나타내는 값만 남긴다."""
    from app.schemas.workflow import ScopeIn

    fresh = ScopeIn().model_dump(mode="json")
    fresh.update({k: scope[k] for k in BLANK_KEEP if k in scope})
    fresh["round_note"] = note
    return fresh


async def marketlog_panel(session):
    """Resolve the archive's public persona codes against this installation's library."""
    from app.models.persona_library import PersonaLibraryEntry
    from app.repositories.persona_library import latest_panel_ids

    codes = ("E0083", "E0021", "E0832", "P042", "E1476", "P018", "E0030", "P001", "ML23", "E1444")
    rows = await session.execute(
        select(PersonaLibraryEntry.source_persona_id, PersonaLibraryEntry.id)
        .where(
            PersonaLibraryEntry.panel_id.in_(latest_panel_ids()),
            PersonaLibraryEntry.source_persona_id.in_(codes),
        )
        .order_by(PersonaLibraryEntry.id)
    )
    by_code = dict(rows.all())
    # Never silently substitute a partial panel, or replay the archive's database IDs.
    return [by_code[code] for code in codes] if all(code in by_code for code in codes) else []


async def register_marketlog(session, user_id):
    """The immutable evidence stays in the bundled archive. Never reuse its run IDs."""
    from app.models.workspace import WorkspacePreference
    from app.schemas.workflow import ScopeIn

    # Serialize concurrent first clicks even when the user has no studies yet.
    await session.scalar(select(User.id).where(User.id == user_id).with_for_update())
    existing = await session.scalar(
        select(Study)
        .join(StudyWorkflow, StudyWorkflow.study_id == Study.id)
        .outerjoin(WorkspacePreference, WorkspacePreference.root_study_id == Study.id)
        .where(
            Study.user_id == user_id,
            StudyWorkflow.revision == 1,
            StudyWorkflow.source_json["saved_sample"].as_string() == "marketlog",
            WorkspacePreference.trashed.is_not(True),
            WorkspacePreference.archived.is_not(True),
        )
        .order_by(Study.id.desc())
    )
    if existing:
        return existing

    study = Study(user_id=user_id, name="마켓로그", status="done")
    session.add(study)
    await session.flush()
    workflow = await ensure(session, study.id)
    workflow.source_json = {"kind": "manual", "saved_sample": "marketlog"}
    workflow.scope_json = ScopeIn(
        product_id=uuid4().hex, test_title="전반 탐색", viewport="mobile", exploration="site"
    ).model_dump(mode="json")
    session.add(
        Product(
            study_id=study.id,
            description=(
                "마켓로그\n전통시장 상인이 점포를 등록하고 상품을 판매하는 모바일 웹이에요."
            ),
            features_json=["점포 위치 등록", "사진으로 상품 등록", "등록 상품 상세 확인"],
            price="",
        )
    )
    await session.commit()
    return study


async def create_revision(session, study, note="", carry=True):
    current = await get(session, study.id)
    root = current.root_study_id if current else study.id
    await session.scalar(select(Study).where(Study.id == root).with_for_update())
    current = await ensure(session, study.id)
    n = (
        await session.scalar(
            select(func.max(StudyWorkflow.revision)).where(StudyWorkflow.root_study_id == root)
        )
    ) + 1
    new = Study(user_id=study.user_id, name=study.name, status="draft")
    session.add(new)
    await session.flush()
    browser = (current.source_json or {}).get("kind") in ("web", "html")
    # 비우고 시작하는 웹·HTML 회차의 탐색 과제는 탐색 범위를 저장할 때 다시 만들어진다
    copied = [
        (Product, ["description", "features_json", "price"]),
        (Prototype, ["figma_url", "screens_json", "links_json"]),
    ]
    if carry or not browser:
        copied.append((Task, ["description", "goal_screen_id"]))
    for cls, fields in copied:
        old = await session.scalar(select(cls).where(cls.study_id == study.id))
        if old:
            session.add(cls(study_id=new.id, **{f: deepcopy(getattr(old, f)) for f in fields}))
    if carry:
        for old in await session.scalars(select(Persona).where(Persona.study_id == study.id)):
            session.add(Persona(study_id=new.id, attributes_json=deepcopy(old.attributes_json)))
    scope = (
        {**deepcopy(current.scope_json), "round_note": note.strip()}
        if carry
        else blank_scope(current.scope_json or {}, note.strip())
    )
    session.add(
        StudyWorkflow(
            study_id=new.id,
            root_study_id=root,
            revision=n,
            source_json=copied_source(current.source_json, True),
            scope_json=scope,
        )
    )
    if await session.get(LocalDemoStudy, study.id):
        session.add(LocalDemoStudy(study_id=new.id))
    await session.commit()
    return new


async def runs(session, study_id):
    return list(
        await session.scalars(select(Run).where(Run.study_id == study_id).order_by(Run.id.desc()))
    )


async def evidence(session, run_id, persona_id=None):
    q = select(BrowserEvidence).where(BrowserEvidence.run_id == run_id)
    if persona_id is not None:
        q = q.where(BrowserEvidence.persona_id == persona_id)
    return list(await session.scalars(q.order_by(BrowserEvidence.id)))


async def evidence_index(session, run_id, after):
    result = await session.execute(
        select(
            BrowserEvidence.id,
            BrowserEvidence.persona_id,
            BrowserEvidence.turn,
            BrowserEvidence.screen_json,
            BrowserEvidence.action_json,
        )
        .where(BrowserEvidence.run_id == run_id, BrowserEvidence.id > after)
        .order_by(BrowserEvidence.id)
    )
    return result.all()


async def evidence_image(session, run_id, evidence_id):
    return await session.scalar(
        select(BrowserEvidence.image_data).where(
            BrowserEvidence.run_id == run_id, BrowserEvidence.id == evidence_id
        )
    )


async def evidence_rows(session, run_id, persona_id):
    """
    한 사람이 본 화면과 행동 판단: (turn, screen_json, action_json) 목록, turn 순.
    새로 등장한 화면 라벨의 첫 관찰에는 시각 UI 평가를 위해 image_data 를 screen 사전에 함께 담는다.
    """
    rows = await session.execute(
        select(
            BrowserEvidence.turn,
            BrowserEvidence.screen_json,
            BrowserEvidence.action_json,
            BrowserEvidence.image_data,
        )
        .where(BrowserEvidence.run_id == run_id, BrowserEvidence.persona_id == persona_id)
        .order_by(BrowserEvidence.turn)
    )
    out = []
    seen_labels: set[str] = set()
    for turn, screen, action, image_data in rows:
        s = dict(screen or {})
        label = str(s.get("label") or "")
        if image_data and label not in seen_labels:
            s["image"] = image_data
            seen_labels.add(label)
        out.append((turn, s, action or {}))
    return out


async def observed_screens_meta(session, run_id: int) -> list[dict]:
    """평가에 필요한 화면 구조와 조작할 수 없는 입력칸의 상태를 읽는다. 이미지는 제외한다."""
    rows = await session.execute(
        select(BrowserEvidence.screen_json)
        .where(BrowserEvidence.run_id == run_id)
        .order_by(BrowserEvidence.id)
    )
    by_id: dict[str, dict] = {}
    for (screen,) in rows:
        if not isinstance(screen, dict):
            continue
        sid = str(screen.get("id") or "")
        if sid and sid not in by_id:
            by_id[sid] = {
                "id": sid,
                "label": screen.get("label") or sid,
                "url": screen.get("url"),
                "description": screen.get("description"),
                "elements": screen.get("elements") or [],
            }
            if screen.get("locked_fields"):
                by_id[sid]["locked_fields"] = screen["locked_fields"]
    return list(by_id.values())


async def review_images(session, run_id, turns):
    """분석 대상이 된 정확한 페르소나·턴의 캡처만 읽는다."""
    from sqlalchemy import tuple_

    if not turns:
        return {}
    rows = await session.execute(
        select(BrowserEvidence.persona_id, BrowserEvidence.turn, BrowserEvidence.image_data).where(
            BrowserEvidence.run_id == run_id,
            tuple_(BrowserEvidence.persona_id, BrowserEvidence.turn).in_(turns),
        )
    )
    return {(p, t): image for p, t, image in rows if image}


async def audit_frames(session, run_id, turns):
    """같은 화면 ID가 여러 번 등장해도 이미지와 요소 위치는 동일 시점에서 읽는다."""
    from sqlalchemy import tuple_

    if not turns:
        return {}
    rows = await session.execute(
        select(
            BrowserEvidence.persona_id,
            BrowserEvidence.turn,
            BrowserEvidence.screen_json,
            BrowserEvidence.image_data,
        ).where(
            BrowserEvidence.run_id == run_id,
            tuple_(BrowserEvidence.persona_id, BrowserEvidence.turn).in_(turns),
        )
    )
    return {
        (p, t): (screen, image)
        for p, t, screen, image in rows
        if image and isinstance(screen, dict)
    }


async def annotations(session, run_id):
    """
    행동 기록에 같이 남은 걱정(예전 기록)과 UX 관찰(observations)만 가볍게 읽는다. 이미지 열은 읽지
    않는다. 키: (persona_id, turn).
    """
    from app.core.config import OBS_DIMENSIONS, OBS_POLARITIES, OBS_SEVERITIES

    out = {}
    for persona_id, turn, action in await session.execute(
        select(BrowserEvidence.persona_id, BrowserEvidence.turn, BrowserEvidence.action_json).where(
            BrowserEvidence.run_id == run_id
        )
    ):
        a = action or {}
        c = a.get("concern")
        concern = (
            {"code": c["code"], "note": str(c["note"]).strip()}
            if isinstance(c, dict) and c.get("code") and str(c.get("note") or "").strip()
            else None
        )
        obs = []
        for o in a.get("observations") if isinstance(a.get("observations"), list) else []:
            if (
                not isinstance(o, dict)
                or o.get("dimension") not in OBS_DIMENSIONS
                or o.get("polarity") not in OBS_POLARITIES
                or not str(o.get("note") or "").strip()
            ):
                continue
            severity = (
                o.get("severity")
                if o.get("polarity") == "issue" and o.get("severity") in OBS_SEVERITIES
                else None
            )
            obs.append(
                {
                    "dimension": o["dimension"],
                    "polarity": o["polarity"],
                    "severity": severity,
                    "note": str(o["note"]).strip(),
                    **({"element": o["element"]} if isinstance(o.get("element"), str) else {}),
                }
            )
        progress = a.get("task_progress")
        context = {
            k: a[k]
            for k in (
                "scenario_guard",
                "visible_notices",
                "task_checks",
                "selected_labels",
                "feature_progress",
            )
            if a.get(k) or (k == "feature_progress" and isinstance(a.get(k), dict))
        }
        if concern or obs or progress or context:
            out[(persona_id, turn)] = {"concern": concern, "observations": obs, **context}
            if isinstance(progress, str) and progress:
                out[(persona_id, turn)]["task_progress"] = progress
    return out


async def add_evidence(session, run_id, persona_id, turn, screen, image, action):
    session.add(
        BrowserEvidence(
            run_id=run_id,
            persona_id=persona_id,
            turn=turn,
            screen_json=screen,
            image_data=image,
            action_json=action,
        )
    )
    await session.commit()


async def control(session, run_id):
    return await session.scalar(
        select(RunControl)
        .where(RunControl.run_id == run_id)
        .execution_options(populate_existing=True)
    )


async def set_control(session, run_id, cancel=None, error=None):
    row = await control(session, run_id)
    if row is None:
        row = RunControl(run_id=run_id)
        session.add(row)
    if cancel is not None:
        row.cancel_requested = cancel
    if error is not None:
        row.error = error
    await session.commit()
    return row
