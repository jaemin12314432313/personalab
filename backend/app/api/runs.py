from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user_id
from app.core.db import get_session
from app.repositories import run as run_repo
from app.repositories import study as study_repo
from app.repositories import workflow as workflow_repo
from app.schemas.report import HeuristicOut, PersonaResultOut, ReportOut, RunMetaOut
from app.schemas.run import RunOut
from app.services import heuristic, uiux_rag
from app.services.report import build_results, detect_engine

router = APIRouter(prefix="/runs", tags=["runs"])


async def _meta(session, run):
    """이 실행의 조건·사용량. 기록이 없는 예전 실행은 None(추측해서 채우지 않는다)."""
    if run.mode != "act":
        return None
    data = await workflow_repo.run_meta(session, run.study_id, run.id)
    return RunMetaOut.model_validate(data) if data else None


async def _heuristic(session, run) -> HeuristicOut | None:
    """휴리스틱 평가. 평가하지 않은 실행(규칙 기반·예전 실행·기능을 끈 경우)은 None."""
    if run.mode != "act":
        return None
    return heuristic.from_run_meta(await workflow_repo.run_meta(session, run.study_id, run.id))


@router.get("/{run_id}/status", response_model=RunOut)
async def run_status(
    run_id: int,
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(current_user_id),
):
    run = await run_repo.get_run(session, run_id, user_id)
    if run is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "실행이 없습니다")
    return run


@router.get("/{run_id}/report", response_model=ReportOut)
async def run_report(
    run_id: int,
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(current_user_id),
):
    """실행 중 저장된 결과도 제공한다. 다른 사용자의 실행에는 접근할 수 없다."""
    run = await run_repo.get_run(session, run_id, user_id)
    if run is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "실행이 없습니다")
    # Act 보고서에 다른 회차의 Ask(기획 응답)를 섞지 않는다. Ask 는 자기 실행의 보고서에만 나온다.
    ask = run if run.mode == "ask" else None
    act = run if run.mode == "act" else None
    meta = await _meta(session, run)
    legacy = act and run.status == "done" and not (meta and (meta.review or meta.review_error))
    proto = await study_repo.get_prototype(session, run.study_id) if legacy else None
    screens_meta = list(proto.screens_json or []) if proto else []
    if legacy:
        screens_meta.extend(await workflow_repo.observed_screens_meta(session, run.id))
    snapshot = await run_repo.get_run_report(session, run.id) if act else None
    if snapshot is not None:
        snap_results = [PersonaResultOut.model_validate(r) for r in snapshot.results_json]
        return ReportOut(
            study_id=run.study_id,
            source=await study_repo.study_source(session, run.study_id),
            ask_run_id=None,
            act_run_id=run.id,
            results=snap_results,
            engine=detect_engine(snap_results),
            outcome=snapshot.outcome,
            saved_at=snapshot.built_at,
            meta=meta,
            heuristic=await _heuristic(session, run),
            prescriptions=uiux_rag.prescriptions_for_results(snap_results, screens_meta)
            if legacy
            else [],
        )
    personas = await study_repo.list_personas(session, run.study_id)
    asks = await run_repo.list_ask_responses(session, ask.id) if ask else []
    acts = await run_repo.list_act_logs(session, act.id) if act else []
    live = build_results(
        personas,
        asks,
        acts,
        await workflow_repo.annotations(session, act.id) if act else None,
    )
    return ReportOut(
        study_id=run.study_id,
        source=await study_repo.study_source(session, run.study_id),
        ask_run_id=ask.id if ask else None,
        act_run_id=act.id if act else None,
        results=live,
        engine=detect_engine(live),
        meta=meta,
        heuristic=await _heuristic(session, run),
        prescriptions=uiux_rag.prescriptions_for_results(live, screens_meta) if legacy else [],
    )
