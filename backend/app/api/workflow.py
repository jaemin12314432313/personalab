import base64
from copy import deepcopy

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user_id
from app.api.studies import editable_study, owned_study
from app.core.config import SITE_DEFAULT_MAX_TURNS, settings
from app.core.db import get_session
from app.models import Study
from app.repositories import exploration as exploration_repo
from app.repositories import run as run_repo
from app.repositories import study as study_repo
from app.repositories import workflow as repo
from app.repositories import workspace as workspace_repo
from app.schemas.study import StudyOut
from app.schemas.workflow import (
    CaptureRefreshIn,
    ControlOut,
    EvidenceOut,
    ExplorationIn,
    ExplorationOut,
    ExplorationReviewIn,
    FeatureReviewIn,
    HtmlSourceIn,
    RevisionIn,
    RevisionOut,
    ScopeIn,
    SourceOut,
    SourceSessionIn,
    TestPhotoIn,
    WebSourceIn,
    WorkflowIn,
    WorkflowOut,
)
from app.services import (
    browser,
    exploration,
    feature_plan,
    feature_review,
    marketlog_fixture,
    marketlog_map,
    rule_agent,
    sessions,
    site_map,
    team_workspace,
    test_photo,
)

router = APIRouter(tags=["workflow"])


def output(row, study_id):
    source = exploration_repo.public_source(row.source_json) if row else {}
    if marketlog_fixture.verified(source):
        source["local_run"] = marketlog_fixture.paid_option(source)
    if source.get("inspection", {}).get("authenticated"):
        source["session_expired"] = not sessions.get(study_id)
    if row and browser.is_authorized_test_source(source):
        source["test_controls_allowed"] = True
        source["test_photo_allowed"] = True
        source["test_location_allowed"] = browser.supports_test_location(source)
        photo = row.source_json.get("_test_photo")
        if photo:
            source["test_photo"] = photo["metadata"]
    return WorkflowOut(
        study_id=study_id,
        root_study_id=row.root_study_id if row else study_id,
        revision=row.revision if row else 1,
        source=source,
        scope=row.scope_json if row else {},
    )


def without_images(out: WorkflowOut) -> WorkflowOut:
    """설정값만 필요한 호출용. 화면 캡처(미리보기·페이지별·상태별 이미지)는 용량이 커서 뺀다."""
    source = dict(out.source)
    source.pop("preview", None)
    source.pop("entry_preview", None)
    if isinstance(source.get("site_map"), dict):
        source["site_map"] = {
            **source["site_map"],
            "pages": [
                {k: v for k, v in p.items() if k != "image"}
                for p in source["site_map"].get("pages", [])
            ],
        }
    if isinstance(source.get("preflight"), dict):
        source["preflight"] = {
            **source["preflight"],
            "states": [{**s, "image": None} for s in source["preflight"].get("states", [])],
        }
    return out.model_copy(update={"source": source})


@router.get("/studies/{study_id}/workflow", response_model=WorkflowOut)
async def get_workflow(
    images: bool = True,
    study: Study = Depends(owned_study),
    session: AsyncSession = Depends(get_session),
):
    out = output(await repo.get(session, study.id), study.id)
    if out.source.get("saved_sample") == "marketlog":
        # Old sample registrations also resolve to the current local library.
        entries = await repo.marketlog_panel(session)
        if entries:
            out.scope.audience.entry_ids = entries
            out.scope.audience.requested_count = len(entries)
    return out if images else without_images(out)


@router.post("/studies/{study_id}/sources/test-photo")
async def set_test_photo(
    body: TestPhotoIn,
    study: Study = Depends(editable_study),
    session: AsyncSession = Depends(get_session),
):
    row = await exploration_repo.locked(session, study.id)
    source = dict(row.source_json) if row else {}
    if not browser.is_authorized_test_source(source):
        raise HTTPException(422, "테스트 사진은 사전에 허용된 웹 주소에서만 사용할 수 있어요.")
    if source["url"] != body.source_url:
        raise HTTPException(409, "연결한 주소가 바뀌었어요. 화면을 확인한 뒤 다시 선택해 주세요.")
    if await repo.runs(session, study.id):
        raise HTTPException(409, "실행한 회차의 테스트 사진은 바꿀 수 없어요.")
    if body.image is None:
        source.pop("_test_photo", None)
        metadata = None
    else:
        image = body.image.get_secret_value()
        try:
            metadata, _ = test_photo.decode(image)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        source["_test_photo"] = {"image": image, "metadata": metadata}
    await repo.save(session, study.id, source=source)
    return {"test_photo": metadata}


@router.post("/studies/{study_id}/workflow", response_model=WorkflowOut)
async def save_workflow(
    body: WorkflowIn,
    study: Study = Depends(editable_study),
    session: AsyncSession = Depends(get_session),
):
    current = await repo.get(session, study.id)
    source = current.source_json if current else {}
    scope = body.scope.model_dump()
    if source.get("kind") in ("web", "html") and scope["max_turns"] is None:
        scope["max_turns"] = current.scope_json.get("max_turns") or SITE_DEFAULT_MAX_TURNS
    if scope["test_location"] is not None and not browser.supports_test_location(source):
        raise HTTPException(
            422, "테스트 위치는 허용된 HTTPS 또는 로컬 웹 주소에서만 사용할 수 있어요."
        )
    scope["test_confirmation_text"] = scope["test_confirmation_text"].strip()
    if scope["test_confirmation_text"] and (
        not browser.is_authorized_test_source(source)
        or browser.is_sensitive_confirmation(scope["test_confirmation_text"])
    ):
        raise HTTPException(422, "허용된 테스트 주소의 동작 확인창만 지정할 수 있어요.")
    scope["exploration"] = "site" if site_map.site_mode(scope) else "journey"
    if scope["product_kind"] != "web":
        scope["viewport"] = "mobile"
    if scope["exploration"] == "journey" and source.get("kind") == "web" and scope["goal_url"]:
        try:
            same_origin = browser.origin(scope["goal_url"]) == browser.origin(source["url"])
        except ValueError:
            raise HTTPException(422, "완료 지점의 웹 주소 형식을 확인하세요.") from None
        if not same_origin:
            raise HTTPException(422, "완료 지점은 연결한 사이트 안에 있어야 합니다.")
        if (
            browser.normalized(scope["goal_url"]) == browser.normalized(source["url"])
            and not scope["goal_text"]
        ):
            raise HTTPException(422, "시작 화면과 다른 완료 지점을 선택하세요.")
    if (
        scope["exploration"] == "journey"
        and source.get("kind") == "html"
        and scope["goal_url"]
        and (not scope["goal_url"].startswith("/") or scope["goal_url"].startswith("//"))
    ):
        raise HTTPException(422, "HTML 완료 지점은 같은 묶음 안의 경로여야 합니다.")
    row = await repo.save(session, study.id, scope=scope)
    await set_browser_task(session, study.id, source, scope)
    return output(row, study.id)


async def set_browser_task(session, study_id, source, scope):
    if source.get("kind") in ("web", "html"):
        task = scope["scenario"] or "화면의 목적과 주요 이동 경로를 살펴보세요."
        if site_map.site_mode(scope):
            task = (
                "사이트 전반의 화면 이해, 메뉴와 이동, 정보 탐색, 입력 안내와 오류 상태를 "
                "자신의 관점에서 살펴보세요. 첫 성공 뒤에도 관련 기능을 살펴보고 "
                "필요한 정보를 충분히 확인했으면 자연스럽게 마치세요."
            )
        if scope["priorities"]:
            previous, current = feature_plan.task_sections(source, scope)
            task += current if site_map.site_mode(scope) else previous
        if scope["focus"]:
            task += " 특히 확인할 부분: " + scope["focus"]
        if scope.get("audience", {}).get("context"):
            task += " 사용 상황: " + scope["audience"]["context"]
        await study_repo.set_task(session, study_id, task, "__browser_goal__")


async def connect(
    source,
    viewport,
    study,
    session,
    product_kind="web",
    login=None,
    reuse_session=False,
    rehearsal_photo=None,
):
    if product_kind != "web":
        viewport = "mobile"
    state = sessions.get(study.id) if reuse_session else None
    entry_capture = {}
    team = product_kind == "web" and viewport == "mobile" and login is None
    if team and state is None:
        login = team_workspace.login_for(source)
        team = login is not None
    if login is not None:
        # 계정은 여기서 한 번 로그인에만 쓰고 버린다. 남는 것은 로그인된 세션(서버 메모리)뿐이다
        try:
            state = await browser.login(
                source["url"],
                login.username,
                login.password.get_secret_value(),
                viewport,
                entry_capture=entry_capture,
                test_code=login.test_code.get_secret_value() if login.test_code else None,
            )
        except browser.BrowserError as e:
            raise HTTPException(422, str(e)) from None
    try:
        with browser.with_session_state(state):
            observed = await browser.inspect(source, viewport)
    except browser.BrowserError as e:
        raise HTTPException(422, str(e)) from None
    observed["inspection"]["authenticated"] = state is not None
    if state is not None:
        entry_preview = entry_capture.get("preview") or source.get("entry_preview")
        if entry_preview:
            observed["entry_preview"] = entry_preview
        observed["restrictions"] = [
            "로그인 상태로 화면 확인",
            "조회 및 화면 전환",
            "서버 데이터 변경 요청 제외",
        ]
    observed["exploration"] = exploration.new_job(status="ready")
    # 관찰 중 실행이 시작되었다면 입력을 덮어쓰지 않는다.
    await study_repo.lock_study(session, study.id)
    if await repo.runs(session, study.id):
        raise HTTPException(409, "실행이 시작된 회차에는 화면을 다시 연결할 수 없습니다.")
    screens = [observed["observed_screen"]]
    await study_repo.set_prototype(session, study.id, None, screens)
    current = await repo.get(session, study.id)
    previous_scope = current.scope_json if current else {}
    previous_source = current.source_json if current else {}
    same_test_source = browser.is_authorized_test_source(observed) and browser.normalized(
        previous_source.get("url", "")
    ) == browser.normalized(observed["url"])
    if previous_source.get("_test_photo") and same_test_source:
        observed["_test_photo"] = previous_source["_test_photo"]
    scope = {
        **previous_scope,
        "max_turns": previous_scope.get("max_turns") or SITE_DEFAULT_MAX_TURNS,
        "product_kind": product_kind,
        "mode": "general",
        "exploration": "site",
        "priorities": [],
        "focus": "",
        "viewport": viewport,
        "goal_url": "",
        "goal_text": "",
        "scenario": "",
        "test_location": previous_scope.get("test_location") if same_test_source else None,
        "test_confirmation_text": previous_scope.get("test_confirmation_text", "")
        if same_test_source
        else "",
        "reviewed_exploration_id": "",
    }
    if rehearsal_photo is not None:
        observed["team_setup"] = True
        if not previous_source.get("local_marketlog"):
            await marketlog_fixture.initialize(session, observed, scope, rehearsal_photo)
        else:
            scope["focus"] = previous_scope.get("focus", "")
            scope["mode"] = previous_scope.get("mode", "general")
    elif team and team_workspace.matches(observed) and state is not None:
        observed["team_setup"] = True
        if not previous_source:
            team_workspace.initialize(observed, scope)
        elif same_test_source:
            scope["focus"] = previous_scope.get("focus", "")
            scope["mode"] = previous_scope.get("mode", "general")
    if current and (current.source_json or {}).get("needs_reconnect"):
        # 수정 회차에서 화면만 다시 받는 경우: 이전 회차에 적어 둔 탐색 범위·핵심 확인 항목은 그대로
        # 이어받는다
        for key in (
            "mode",
            "exploration",
            "priorities",
            "focus",
            "goal_url",
            "goal_text",
            "scenario",
        ):
            if key in previous_scope:
                scope[key] = previous_scope[key]
    row = await repo.save(session, study.id, source=observed, scope=scope)
    await study_repo.set_task(
        session, study.id, scope["scenario"] or "주요 화면을 살펴보세요.", "__browser_goal__"
    )
    if login is not None:
        sessions.put(study.id, state)
    elif not reuse_session:
        sessions.drop(study.id)
    return SourceOut(**output(row, study.id).model_dump(), screens=screens)


def exploration_launcher():
    return exploration.launch


async def local_photo():
    try:
        return await marketlog_fixture.check_server()
    except (httpx.HTTPError, ValueError, AttributeError):
        raise HTTPException(
            422, "마켓로그 판매자 시연본과 API 서버(3000·8100)를 확인해 주세요."
        ) from None


@router.post("/studies/{study_id}/sources/recapture", response_model=SourceOut)
async def recapture_source(
    study: Study = Depends(editable_study),
    session: AsyncSession = Depends(get_session),
):
    """수정 회차에서 이전과 같은 주소·파일로 화면을 다시 캡처한다. 고친 사이트라면 바로 반영된다."""
    saved = await exploration_repo.snapshot(session, study.id)
    if saved.get("kind") not in ("web", "html"):
        raise HTTPException(409, "다시 캡처할 웹 또는 HTML 화면이 없습니다.")
    source = {k: saved[k] for k in ("kind", "url", "entry", "files", "entry_preview") if k in saved}
    photo = None
    if marketlog_fixture.verified(saved):
        photo = await local_photo()
        source["local_marketlog"] = True
    current = await repo.get(session, study.id)
    scope = (current.scope_json if current else {}) or {}
    return await connect(
        source,
        scope.get("viewport") or saved.get("viewport") or "desktop",
        study,
        session,
        scope.get("product_kind") or "web",
        reuse_session=True,
        rehearsal_photo=photo,
    )


@router.post("/studies/{study_id}/sources/web", response_model=SourceOut)
async def web_source(
    body: WebSourceIn,
    request: Request,
    study: Study = Depends(editable_study),
    session: AsyncSession = Depends(get_session),
):
    source = {"kind": "web", "url": body.url}
    photo = None
    if (
        body.viewport == "mobile"
        and body.product_kind == "web"
        and request.client
        and request.client.host in ("127.0.0.1", "::1")
        and marketlog_fixture.local_url(body.url)
        and not team_workspace.matches(source)
    ):
        photo = await local_photo()
        source["local_marketlog"] = True
    with marketlog_fixture.page_scope(source):
        return await connect(
            source,
            body.viewport,
            study,
            session,
            body.product_kind,
            login=body.login,
            rehearsal_photo=photo,
        )


@router.post("/studies/{study_id}/sources/session", status_code=204)
async def restore_source_session(
    body: SourceSessionIn,
    study: Study = Depends(editable_study),
    session: AsyncSession = Depends(get_session),
) -> Response:
    """기존 화면 수집과 탐색 설정을 유지하고 테스트 로그인만 갱신한다."""
    row = await exploration_repo.locked(session, study.id)
    source = row.source_json if row else {}
    if (
        not browser.is_authorized_test_source(source)
        or not source.get("inspection", {}).get("authenticated")
        or source["url"] != body.source_url
        or source.get("exploration", {}).get("id") != body.job_id
    ):
        raise HTTPException(409, "연결한 화면이 바뀌었어요. 화면 연결을 확인해 주세요.")
    if not sessions.get(study.id):
        viewport = source.get("viewport", "desktop")
        try:
            if marketlog_fixture.verified(source):
                await local_photo()
            with marketlog_fixture.page_scope(source):
                state = await browser.login(
                    source["url"],
                    body.login.username,
                    body.login.password.get_secret_value(),
                    viewport,
                    test_code=body.login.test_code.get_secret_value()
                    if body.login.test_code
                    else None,
                )
                with browser.with_session_state(state):
                    await browser.inspect({"kind": "web", "url": source["url"]}, viewport)
        except browser.BrowserError as exc:
            raise HTTPException(422, str(exc)) from None
        sessions.put(study.id, state)
    return Response(status_code=204)


@router.post("/studies/{study_id}/sources/html", response_model=SourceOut)
async def html_source(
    body: HtmlSourceIn,
    study: Study = Depends(editable_study),
    session: AsyncSession = Depends(get_session),
):
    source = {"kind": "html", "entry": body.entry, "files": [f.model_dump() for f in body.files]}
    try:
        browser.decode_files(source["files"], source["entry"])
    except browser.BrowserError as e:
        raise HTTPException(422, str(e)) from None
    return await connect(source, body.viewport, study, session, body.product_kind)


@router.post("/studies/{study_id}/sources/preview", response_model=SourceOut)
async def refresh_preview(
    body: CaptureRefreshIn,
    study: Study = Depends(editable_study),
    session: AsyncSession = Depends(get_session),
):
    source = await exploration_repo.snapshot(session, study.id)
    if source.get("kind") not in ("web", "html"):
        raise HTTPException(409, "웹 또는 HTML 화면을 먼저 연결하세요.")
    if body.job_id and source.get("exploration", {}).get("id") != body.job_id:
        raise HTTPException(409, "연결 정보가 바뀌었어요. 최신 화면을 다시 연결하세요.")
    if body.entry_only:
        if source.get("kind") != "web" or not source.get("inspection", {}).get("authenticated"):
            raise HTTPException(409, "로그인 계정으로 연결된 웹 화면이 없습니다.")
        try:
            with browser.with_session_state(None):
                entry = await browser.inspect(
                    {"kind": "web", "url": source["url"]}, source["viewport"]
                )
        except browser.BrowserError as exc:
            raise HTTPException(422, str(exc)) from None
        await study_repo.lock_study(session, study.id)
        current = await exploration_repo.snapshot(session, study.id)
        if current.get("exploration", {}).get("id") != source.get("exploration", {}).get("id"):
            raise HTTPException(409, "연결 정보가 바뀌었어요. 최신 화면을 다시 연결하세요.")
        current["entry_preview"] = entry["preview"]
        row = await repo.save(session, study.id, source=current)
        return SourceOut(**output(row, study.id).model_dump(), screens=[current["observed_screen"]])
    state = sessions.get(study.id)
    if source.get("inspection", {}).get("authenticated") and state is None:
        raise HTTPException(
            422, "로그인 연결이 만료됐어요. 테스트 계정을 입력하고 다시 연결해 주세요."
        )
    try:
        with browser.with_session_state(state):
            observed = await browser.inspect(source, source.get("viewport", "desktop"))
    except browser.BrowserError as exc:
        raise HTTPException(422, str(exc)) from None
    current = await exploration_repo.snapshot(session, study.id)
    if current.get("exploration", {}).get("id") != source.get("exploration", {}).get("id"):
        raise HTTPException(409, "연결 정보가 바뀌었어요. 최신 화면을 다시 연결하세요.")
    for key in ("preview", "inspection", "observed_screen", "title", "suggestions"):
        current[key] = observed[key]
    current["inspection"]["authenticated"] = state is not None
    screens = [observed["observed_screen"]]
    await study_repo.set_prototype(session, study.id, None, screens)
    row = await repo.save(session, study.id, source=current)
    return SourceOut(**output(row, study.id).model_dump(), screens=screens)


@router.post("/studies/{study_id}/exploration/features", response_model=WorkflowOut)
async def review_features(
    body: FeatureReviewIn,
    request: Request,
    study: Study = Depends(editable_study),
    session: AsyncSession = Depends(get_session),
):
    study_id = study.id
    current = await exploration_repo.locked(session, study_id)
    source = deepcopy(current.source_json) if current else {}
    job = source.get("exploration", {})
    site = source.get("site_map") or {}
    if (
        job.get("id") != body.job_id
        or job.get("version") != body.version
        or job.get("status") not in ("done", "limited", "paused")
        or site.get("mode") != "snapshot"
        or not site.get("pages")
    ):
        raise HTTPException(409, "수집 상태가 바뀌었어요. 최신 화면을 다시 확인해 주세요.")
    scope = ScopeIn.model_validate(current.scope_json).model_dump()
    review = site.get("feature_review", {})
    if body.selected is not None:
        if body.message or not review:
            raise HTTPException(422, "기능을 확인한 후 선택해 주세요.")
        try:
            scope["priorities"] = feature_review.apply_selection(review, scope, body.selected)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        scope["reviewed_exploration_id"] = body.job_id
    else:
        message = body.message.strip()
        if not message and review.get("engine") == "ai":
            return output(current, study_id)
        if (
            message
            and source.get("inspection", {}).get("authenticated")
            and not sessions.get(study_id)
        ):
            raise HTTPException(
                422, "테스트 계정 연결이 만료됐어요. 화면 연결에서 다시 로그인해 주세요."
            )
        local = marketlog_fixture.paid_option(source)
        if body.confirm_local_features and (
            not local or not request.client or request.client.host not in ("127.0.0.1", "::1")
        ):
            raise HTTPException(409, "로컬 마켓로그 기능 확인 설정을 확인해 주세요.")
        # Release study locks during browser and model calls. Recheck identity before saving.
        await session.commit()
        try:
            paid = (
                body.confirm_local_features
                if local
                else (
                    settings.allow_persona_transmission
                    and settings.llm_api_key
                    and not rule_agent.use_rule_engine()
                )
            )
            if paid:
                await marketlog_map.verify_map(source, study_id)
            with browser.session_for(study_id), marketlog_fixture.page_scope(source):
                await feature_review.review(
                    source,
                    site,
                    message,
                    scope.get("test_location"),
                    local_consent=body.confirm_local_features if local else None,
                )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        current = await exploration_repo.locked(session, study_id)
        latest = deepcopy(current.source_json) if current else {}
        latest_job = latest.get("exploration", {})
        if (
            latest_job.get("id") != body.job_id
            or latest_job.get("version") != body.version
            or await repo.runs(session, study_id)
            or await workspace_repo.is_trashed(session, study_id)
        ):
            raise HTTPException(
                409, "실행 또는 화면 수집 상태가 바뀌어 이전 결과를 적용하지 않았어요."
            )
        source, job = latest, latest_job
        source["site_map"] = site
        job.update(
            pages_found=len(site["pages"]),
            pages_checked=sum(p["state"] == "loaded" for p in site["pages"]),
            states=sum(bool(p.get("image")) for p in site["pages"]),
            attempts=site.get("attempts", 0),
            clicks=site.get("clicks", 0),
        )
    job.update(version=body.version + 1, updated_at=exploration_repo.now())
    row = await repo.save(
        session, study_id, source=source, scope=scope if body.selected is not None else None
    )
    if body.selected is not None:
        await set_browser_task(session, study_id, source, scope)
    return output(row, study_id)


@router.post("/studies/{study_id}/exploration/review", response_model=WorkflowOut)
async def review_exploration(
    body: ExplorationReviewIn,
    study: Study = Depends(editable_study),
    session: AsyncSession = Depends(get_session),
):
    source = await exploration_repo.snapshot(session, study.id)
    job = source.get("exploration", {})
    if job.get("id") != body.job_id:
        raise HTTPException(409, "연결 정보가 바뀌었어요. 최신 탐색을 확인하세요.")
    if job.get("status") not in ("paused", "limited", "failed", "done"):
        raise HTTPException(409, "구조 탐색이 진행 중입니다. 완료하거나 일시정지한 뒤 확인하세요.")
    current = await repo.get(session, study.id)
    row = await repo.save(
        session, study.id, scope={**current.scope_json, "reviewed_exploration_id": body.job_id}
    )
    return output(row, study.id)


@router.get("/studies/{study_id}/exploration", response_model=ExplorationOut)
async def get_exploration(
    after_version: int = -1,
    study: Study = Depends(owned_study),
    session: AsyncSession = Depends(get_session),
):
    job, source = await exploration_repo.progress(session, study.id, after_version)
    return ExplorationOut(job=job, source=source)


@router.post("/studies/{study_id}/exploration", response_model=ExplorationOut)
async def control_exploration(
    body: ExplorationIn,
    background: BackgroundTasks,
    launcher=Depends(exploration_launcher),
    study: Study = Depends(editable_study),
    session: AsyncSession = Depends(get_session),
):
    if body.action in ("begin", "start", "resume") and sessions.get(study.id) is None:
        current = await repo.get(session, study.id)
        if current and current.source_json.get("inspection", {}).get("authenticated"):
            raise HTTPException(
                422, "테스트 계정 연결이 만료됐어요. 화면 연결에서 다시 로그인해 주세요."
            )
    try:
        source = await exploration_repo.request(
            session, study.id, body.action, exploration.new_job, exploration.extend, body.job_id
        )
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from None
    job = source.get("exploration")
    if job:
        if body.action == "pause":
            exploration.request_pause(job["id"])
        elif job["status"] == "queued":
            background.add_task(launcher, study.id, job["id"])
    return ExplorationOut(
        job=exploration_repo.public_job(job) if job else None,
        source={k: source[k] for k in ("site_map", "preflight") if k in source},
    )


@router.get("/studies/{study_id}/revisions", response_model=list[RevisionOut])
async def revisions(
    study: Study = Depends(owned_study), session: AsyncSession = Depends(get_session)
):
    result = []
    for item, meta in await repo.revisions(session, study.id):
        runs = await repo.runs(session, item.id)
        result.append(
            RevisionOut(
                note=(meta.scope_json or {}).get("round_note", "") if meta else "",
                study_id=item.id,
                revision=meta.revision if meta else 1,
                name=item.name,
                status=item.status,
                created_at=meta.created_at.isoformat() if meta else None,
                runs=[
                    {"id": r.id, "mode": r.mode, "status": r.status, "progress": r.progress}
                    for r in runs
                ],
            )
        )
    return result


@router.post("/studies/{study_id}/revisions", response_model=StudyOut, status_code=201)
async def revision(
    body: RevisionIn | None = None,
    study: Study = Depends(owned_study),
    session: AsyncSession = Depends(get_session),
):
    await workspace_repo.lock_group(session, study)
    if await workspace_repo.is_trashed(session, study.id):
        raise HTTPException(404, "테스트가 없습니다.")
    if await run_repo.active_run(session, study.id):
        raise HTTPException(409, "현재 실행을 마치거나 취소한 뒤 수정 회차를 만드세요.")
    return await repo.create_revision(
        session, study, body.note if body else "", body.carry if body else True
    )


async def own_run(run_id, session, user_id):
    run = await run_repo.get_run(session, run_id, user_id)
    if run is None:
        raise HTTPException(404, "실행이 없습니다.")
    return run


@router.get("/runs/{run_id}/evidence", response_model=list[EvidenceOut])
async def evidence(
    run_id: int,
    after: int = 0,
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(current_user_id),
):
    await own_run(run_id, session, user_id)
    rows = await repo.evidence_index(session, run_id, after)
    return [
        EvidenceOut(
            id=r.id,
            persona_id=r.persona_id,
            turn=r.turn,
            screen=r.screen_json,
            image=f"/api/runs/{run_id}/evidence/{r.id}/image",
            action=r.action_json,
        )
        for r in rows
    ]


@router.get("/runs/{run_id}/evidence/{evidence_id}/image")
async def image(
    run_id: int,
    evidence_id: int,
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(current_user_id),
):
    await own_run(run_id, session, user_id)
    image_data = await repo.evidence_image(session, run_id, evidence_id)
    if image_data is None:
        raise HTTPException(404, "화면 근거가 없습니다.")
    return Response(
        base64.b64decode(image_data.partition(",")[2]),
        media_type="image/jpeg",
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.get("/runs/{run_id}/control", response_model=ControlOut)
async def control(
    run_id: int,
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(current_user_id),
):
    await own_run(run_id, session, user_id)
    row = await repo.control(session, run_id)
    return (
        ControlOut(cancel_requested=row.cancel_requested, error=row.error) if row else ControlOut()
    )


@router.post("/runs/{run_id}/cancel", response_model=ControlOut)
async def cancel(
    run_id: int,
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(current_user_id),
):
    run = await own_run(run_id, session, user_id)
    if run.status not in ("pending", "running"):
        raise HTTPException(409, "이미 종료된 실행입니다.")
    row = await repo.set_control(session, run_id, cancel=True)
    return ControlOut(cancel_requested=row.cancel_requested, error=row.error)
