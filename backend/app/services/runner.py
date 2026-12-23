"""Ask·Act 실행기. 페르소나를 한 명씩 돌리며 결과와 진행률을 저장한다."""

import asyncio
import logging
from collections.abc import Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import (
    LLM_DEFAULT_MODEL,
    OPENAI_DEFAULT_MODEL,
    PROMPT_REVISION,
    REPORT_RULES_VERSION,
    REVIEW_MAX_ISSUES,
    RUN_STATUS_DONE,
    RUN_STATUS_FAILED,
    SITE_DEFAULT_MAX_TURNS,
    SOL_LITE_MODEL,
    SOL_LITE_OUTPUT_FLOOR,
    SOL_LITE_REASONING,
    SOL_LITE_TIMEOUT,
    TURN_NUMBER_OFFSET,
    settings,
)
from app.core.db import SessionLocal
from app.repositories import run as run_repo
from app.repositories import study as study_repo
from app.repositories import workflow as workflow_repo
from app.schemas.report import FollowupCheck
from app.services import (
    browser,
    feature_review,
    heuristic,
    journey_review,
    marketlog_fixture,
    review_audit,
    review_frames,
    review_insights,
    review_overlap,
    review_signals,
    rule_agent,
    screen_names,
    site_map,
    uiux_rag,
    ux_improve,
    ux_review,
)
from app.services.act.decide import decide_step
from app.services.act.loop import agent_loop
from app.services.ask.answer import ask_persona, check_ask
from app.services.event_export import RunExport, action_profiles, now_utc
from app.services.event_upload import uploader
from app.services.llm import (
    FatalLLMError,
    InvalidBatch,
    LLMError,
    require_persona_transmission,
    run_usage,
)
from app.services.report import build_results, display_id

log = logging.getLogger(__name__)

Launcher = Callable[[int], Awaitable[None]]


def task_with_context(task: str, product_description: str | None, scope: dict) -> str:
    """LLM 판단에 쓸 과제 문장에, 사용자가 적은 제품 소개와 대상 사용자 설명을 덧붙인다.

    제품 설명은 '이름\\n설명' 형태로 저장된다. 비어 있는 항목은 넣지 않는다.
    """
    parts = [task]
    name, _, desc = (product_description or "").partition("\n")
    name, desc = name.strip(), desc.strip()
    if name or desc:
        parts.append("제품 소개: " + name + (f" — {desc}" if desc else ""))
    audience = ((scope.get("audience") or {}).get("description") or "").strip()
    if audience:
        parts.append("이 테스트의 대상 사용자: " + audience)
    return "\n".join(parts)


def _ask_with_retries(persona: dict, product: dict, questions: list[dict]) -> dict | None:
    """검증을 통과할 때까지 최대 llm_max_retries 번.

    끝내 실패하면 None. 그 페르소나는 집계에서 빠진다.
    """
    for _ in range(settings.llm_max_retries):
        out = ask_persona(persona, product, questions)
        problem = check_ask(out, product["features"])
        if problem is None:
            return out
        log.warning("Ask 응답 무효: %s", problem)
    return None


async def save_report_snapshot(session: AsyncSession, run, outcome: str) -> None:
    """
    Act 실행이 끝나거나 중단된 순간의 결과를 한 번 저장한다. 실패해도 실행 상태는 바꾸지 않는다.
    """
    if run.mode != "act":
        return
    try:
        personas = await study_repo.list_personas(session, run.study_id)
        acts = await run_repo.list_act_logs(session, run.id)
        notes = await workflow_repo.annotations(session, run.id)
        results = [r.model_dump(mode="json") for r in build_results(personas, [], acts, notes)]
        await run_repo.save_run_report(session, run.id, outcome, REPORT_RULES_VERSION, results)
    except Exception:
        await session.rollback()
        log.exception("결과 스냅샷 저장 실패 run_id=%s", run.id)


async def evaluate_heuristic(
    session: AsyncSession, run_id: int, persona, card_text: str, task_text: str
) -> dict | None:
    """탐색을 마친 한 사람의 기록을 휴리스틱 8개 기준으로 평가한다. 지나간 화면이 없으면 None.

    LLM 호출은 동기라 스레드로 넘긴다. 실패하면 LLMError 를 그대로 올린다(부르는 쪽이 격리한다).
    """
    evidence = await workflow_repo.evidence_rows(session, run_id, persona.id)
    logs = await run_repo.list_ai_act_logs(session, run_id, persona.id)
    screens = heuristic.build_journey(evidence, logs)
    if not screens:
        return None
    result = await asyncio.to_thread(heuristic.evaluate, card_text, task_text, screens)
    return heuristic.record_of(persona.id, screens, result)


async def persist_run_meta(
    session: AsyncSession, run, meta: dict, sink, failed: int, heuristic_data: dict | None = None
) -> None:
    """실행 조건과 사용량을 남긴다. 실패해도 실행 결과에는 영향이 없다.

    휴리스틱 평가 결과도 여기에 함께 넣는다. 사람마다 따로 저장하면 동시에 도는 사람들이 같은 JSON
    행을 동시에 고치게 되므로, 모아 두었다가 한 번에 저장한다(DB 구조 변경 없이).
    """
    if run.mode != "act":
        return
    try:
        data = {
            **meta,
            "usage": sink.snapshot() if meta["engine"] == "llm" else None,
            "failed_personas": failed,
        }
        if heuristic_data is not None:
            data["heuristic"] = heuristic_data
        await workflow_repo.save_run_meta(session, run.study_id, run.id, data)
    except Exception:
        await session.rollback()
        log.exception("실행 조건 저장 실패 run_id=%s", run.id)


async def evaluate_paths(review, signals, task, cancelled, run_id):
    batches = list(journey_review.batches(signals))
    total = sum(map(len, batches))
    if not total:
        return False
    counts = {"total": total, "checked": 0, "retried": 0, "recovered": 0}
    review.journey_counts = counts
    queue = [(batch, False) for batch in batches]
    fatal = False
    for batch, recovery in queue:
        if await cancelled():
            raise browser.BrowserCancelled("사용자가 실행을 취소했습니다.")
        if recovery:
            counts["retried"] += len(batch)
        try:
            links = await asyncio.to_thread(
                journey_review.evaluate, task, batch, signals, recovery=recovery
            )
        except InvalidBatch:
            # 검증 실패한 묶음만 나눈다. 한 사람의 경로는 자르지 않는다.
            if not recovery and len(batch) > 1:
                mid = len(batch) // 2
                queue.extend([(batch[:mid], True), (batch[mid:], True)])
        except Exception as error:
            log.warning("흐름 평가 실패 run_id=%s type=%s", run_id, type(error).__name__)
            if isinstance(error, FatalLLMError):
                fatal = True
                break
        else:
            review.journeys.extend(links)
            counts["checked"] += len(batch)
            if recovery:
                counts["recovered"] += len(batch)
    review.journey_evaluation = (
        "ready" if counts["checked"] == total else "partial" if counts["checked"] else "failed"
    )
    return fatal


def recheck_fixes(review, issues, signals, feedback=None):
    """한 번만 재검토한다. 초안과 재검토 오류는 확정된 결과에 섞지 않는다."""
    copies = [i.model_copy(deep=True) for i in issues]
    draft = review.model_copy(update={"audit_counts": {}})
    options = {"feedback": feedback} if feedback else {}
    fixes = ux_improve.improve(copies, signals, journeys=review.journeys, recheck=True, **options)
    # 그대로 돌아온 보류안은 재검증 요청이나 확정 결과에 넣지 않는다.
    copies = [
        item
        for item in copies
        if not (prior := (feedback or {}).get(item.key))
        or any(getattr(fixes[item.key], key) != prior[key] for key in ("change", "steps", "retest"))
    ]
    if not copies:
        return
    fixes = {item.key: fixes[item.key] for item in copies}
    review_audit.attach_fixes(draft, copies, fixes, True, signals)
    counts = review.audit_counts
    counts["fix_rechecked"] = counts.get("fix_rechecked", 0) + len(copies)
    if recovered := draft.audit_counts.get("recovered_fix_guides"):
        counts["recovered_fix_guides"] = counts.get("recovered_fix_guides", 0) + recovered
    originals = {item.key: item for item in issues}
    for item in copies:
        original = originals[item.key]
        if item.fix_status == "accepted":
            original.fix, original.fix_status = item.fix, item.fix_status
            counts["fix_withheld"] -= 1
            if item.fix.reference:
                review.corpus = uiux_rag.get_index().version


async def review_run(
    session, run, personas, screens, task, enabled, cancelled, *, workflow=None, meta=None
):
    """탐색이 끝난 뒤 호출한다. 부분 실패 시에도 이미 확보한 근거와 진단을 보존한다."""
    annotations = await workflow_repo.annotations(session, run.id)
    results = build_results(
        personas,
        [],
        await run_repo.list_act_logs(session, run.id),
        annotations,
    )
    observed = await workflow_repo.observed_screens_meta(session, run.id)
    screen_map = {**screens, **{s["id"]: s for s in observed}}
    review, signals = review_signals.collect(results, screen_map, annotations)
    site = ((workflow.source_json or {}).get("site_map") or {}) if workflow else {}
    if workflow:
        review.feature_checks = feature_review.cross_check(
            workflow.source_json or {}, workflow.scope_json or {}, results, screen_map, annotations
        )
    if not signals:
        await screen_names.apply(review, screen_map, site, False)
        review_audit.record_warnings(review, results)
        return review
    drafts = []
    fatal = False
    if not enabled:
        review.evaluation = "disabled"
    else:
        errors = successes = 0
        for batch in ux_review.batches(signals):
            if await cancelled():
                raise browser.BrowserCancelled("사용자가 실행을 취소했습니다.")
            keys = ux_review.image_keys(batch)
            turns = {
                k: (batch[k].ref.persona_id, batch[k].ref.turn - TURN_NUMBER_OFFSET) for k in keys
            }
            photos = (
                await workflow_repo.review_images(session, run.id, list(turns.values()))
                if observed
                else {}
            )
            images = {
                k: photos.get(t) or screen_map.get(batch[k].ref.screen, {}).get("image")
                for k, t in turns.items()
            }
            try:
                drafts.extend(
                    await asyncio.to_thread(ux_review.evaluate, task, review.metrics, batch, images)
                )
                successes += 1
            except ux_review.PartialDiagnosis as partial:
                drafts.extend(partial.drafts)
                successes += 1
                errors += 1
                log.warning("UX 평가 일부만 검증됨 run_id=%s", run.id)
            except Exception as error:
                errors += 1
                log.warning("UX 평가 실패 run_id=%s type=%s", run.id, type(error).__name__)
                if isinstance(error, FatalLLMError):
                    fatal = True
                    break
        review.evaluation = ("partial" if successes else "failed") if errors else "ready"
    if observed and not fatal and review.evaluation in ("ready", "partial"):
        ux_review.recover_edit_candidates(drafts, signals)
    ux_review.assemble(review, signals, drafts)
    if enabled and not fatal:
        fatal = await evaluate_paths(review, signals, task, cancelled, run.id)
    if any(issue.guideline for issue in review.issues) or any(j.guideline for j in review.journeys):
        review.corpus = uiux_rag.get_index().version
    if review.evaluation in ("ready", "partial") and review.issues and not fatal:
        if observed:
            if await cancelled():
                raise browser.BrowserCancelled("사용자가 실행을 취소했습니다.")
            try:
                targets = review_frames.targets(review_audit.prepare(review, signals), signals)
                frames = (
                    await workflow_repo.audit_frames(session, run.id, targets) if targets else {}
                )
                await asyncio.to_thread(review_audit.apply, review, signals, frames)
            except Exception as error:
                fatal = isinstance(error, FatalLLMError)
                review.audit = "failed"
                review_audit.defer(review)
                log.warning("UX 대조 실패 run_id=%s type=%s", run.id, type(error).__name__)
        review_audit.filter_guides(review)
        checked = [issue for issue in review.issues if issue.fix_status != "evidence_pending"]
        review_overlap.link_generated_results(checked, signals)
        review_overlap.link_price_basis(checked)
        if fatal:
            checked = []
        if checked:
            review.improvement = "ready"
        for i in range(0, len(checked), REVIEW_MAX_ISSUES):
            if await cancelled():
                raise browser.BrowserCancelled("사용자가 실행을 취소했습니다.")
            issues = checked[i : i + REVIEW_MAX_ISSUES]
            try:
                kwargs = {"journeys": review.journeys} if review.journeys else {}
                fixes = await asyncio.to_thread(ux_improve.improve, issues, signals, **kwargs)
                if await cancelled():
                    raise browser.BrowserCancelled("사용자가 실행을 취소했습니다.")
                feedback = await asyncio.to_thread(
                    review_audit.attach_fixes, review, issues, fixes, bool(observed), signals
                )
                if any(i.fix and i.fix.reference for i in issues):
                    review.corpus = uiux_rag.get_index().version
                if observed and (
                    retry := [i for i in issues if review_audit.needs_recheck(i, signals)]
                ):
                    if await cancelled():
                        raise browser.BrowserCancelled("사용자가 실행을 취소했습니다.")
                    try:
                        await asyncio.to_thread(recheck_fixes, review, retry, signals, feedback)
                    except FatalLLMError:
                        fatal = True
                        review.improvement = "failed"
                        break
                    except Exception as error:
                        log.warning(
                            "보류된 개선안 재검토 실패 run_id=%s type=%s",
                            run.id,
                            type(error).__name__,
                        )
            except browser.BrowserCancelled:
                raise
            except Exception as error:
                for item in issues:
                    item.fix_status = "unchecked"
                review.improvement = "failed"
                log.warning("UX 개선안 생성 실패 run_id=%s type=%s", run.id, type(error).__name__)
                if isinstance(error, FatalLLMError):
                    fatal = True
                    break
        review_audit.filter_guides(review)
    if (
        observed
        and review.issues
        and review.audit == "skipped"
        and (fatal or review.evaluation not in ("ready", "partial"))
    ):
        review_audit.defer(review)
    review_audit.record_warnings(review, results)
    if (
        observed
        and review.evaluation in ("ready", "partial")
        and "eligible_observations" not in review.audit_counts
    ):
        review_audit.record_coverage(review, signals, {})
    if observed and review.audit_counts.get("eligible_observations"):
        review_audit.retain_unassigned(review, signals)
    if enabled and not fatal and meta is not None:
        if await cancelled():
            raise browser.BrowserCancelled("사용자가 실행을 취소했습니다.")
        try:
            review.insights = list(review_insights.strengths(signals, review))[:3]
            review.insights.extend(
                list(review_insights.segments(review, personas, results, signals))[:3]
            )
            prev = await review_insights.previous(session, workflow, meta, review, personas)
            candidates = review.insights.copy()
            if prev:
                review.insights.append(prev)
                if prev.comparable:
                    candidates.append(prev)
            if candidates:
                await asyncio.to_thread(review_insights.synthesize, candidates)
                review.synthesis = "ready"
        except Exception as error:
            review.synthesis = "failed"
            log.warning("추가 해석 실패 run_id=%s type=%s", run.id, type(error).__name__)
    if not await cancelled():
        await screen_names.apply(review, screen_map, site, enabled and not fatal)
    return review


async def execute_run(session: AsyncSession, run_id: int) -> None:
    run = await run_repo.claim_run(session, run_id)
    if run is None:
        return
    with run_usage() as sink:
        await _execute_claimed_run(session, run, run_id, sink)


async def _execute_claimed_run(session, run, run_id, sink):
    run_meta: dict = {"engine": "rule", "model": None, "prompt_rev": PROMPT_REVISION}
    export = RunExport(run.study_id, run_id) if run.mode == "act" else None
    profiles = None
    completed = False
    failures: list[tuple[int, str]] = []
    try:
        if await study_repo.study_source(session, run.study_id) == "local-demo":
            raise RuntimeError("로컬 점검 예시는 유료 실행에 사용하지 않습니다.")
        local = marketlog_fixture.approved(run_id)
        if local:
            workflow = await workflow_repo.get(session, run.study_id)
            option = marketlog_fixture.paid_option(workflow.source_json) if workflow else None
            if not option or run.mode != "act":
                raise RuntimeError("마켓로그 실행 조건이 바뀌었습니다.")
            sink.local_approval = True
            sink.estimate_limit = option["limit"]
        rule = not local and rule_agent.use_rule_engine() and run.mode == "act"
        if not rule:
            require_persona_transmission()
            run_meta = {
                "engine": "llm",
                "model": settings.llm_model
                or (
                    OPENAI_DEFAULT_MODEL if settings.llm_provider == "openai" else LLM_DEFAULT_MODEL
                ),
                "prompt_rev": PROMPT_REVISION,
            }
        personas = await study_repo.list_personas(session, run.study_id)
        workflow = await workflow_repo.get(session, run.study_id)
        browser_source = (
            workflow.source_json
            if workflow and workflow.source_json.get("kind") in ("web", "html")
            else None
        )
        # 프로필은 브라우저 Act와 그 평가·개선에 한정한다. 사전 수집과 인터뷰는 별도다.
        if (
            run.mode == "act"
            and browser_source
            and not rule
            and (local or settings.browser_run_profile == "sol-lite1")
        ):
            sink.sol_lite = True
            run_meta.update(
                model=SOL_LITE_MODEL,
                prompt_rev=f"{PROMPT_REVISION}-sol-lite1",
                browser_run_profile="sol-lite1",
                reasoning=SOL_LITE_REASONING,
                timeout_seconds=SOL_LITE_TIMEOUT,
                output_token_floor=SOL_LITE_OUTPUT_FLOOR,
                estimate_stop_usd=sink.estimate_limit,
                run_concurrency=settings.run_concurrency,
                heuristic_eval=settings.heuristic_eval,
            )
        default_turns = SITE_DEFAULT_MAX_TURNS if browser_source else settings.max_turns
        max_turns = (workflow.scope_json.get("max_turns") if workflow else None) or default_turns

        if sink.sol_lite:
            run_meta["max_turns"] = max_turns

        async def cancelled():
            control = await workflow_repo.control(session, run_id)
            return bool(control and control.cancel_requested)

        if run.mode == "ask":
            p = await study_repo.get_product(session, run.study_id)
            product = {"description": p.description, "features": p.features_json, "price": p.price}
            questions = [
                {"code": q.code, "type": q.type, "text": q.text}
                for q in await study_repo.list_questions(session, run.study_id)
            ]
        else:
            proto = await study_repo.get_prototype(session, run.study_id)
            task = await study_repo.get_task(session, run.study_id)
            screens = {s["id"]: s for s in proto.screens_json}
            start = proto.screens_json[0]["id"]

        followups = []
        seen_pages = set()
        assigned = set()

        async def cancelled_on(sess):
            control = await workflow_repo.control(sess, run_id)
            return bool(control and control.cancel_requested)

        async def process(sess, persona):
            """
            페르소나 한 명을 돌린다. 동시에 여러 명을 돌릴 때는 사람마다 따로 연 세션을 넘긴다.
            """
            # LLM 호출은 동기라 스레드로 넘긴다. 이벤트 루프를 막지 않게
            if await cancelled_on(sess):
                raise browser.BrowserCancelled("사용자가 실행을 취소했습니다.")
            attrs = persona.attributes_json
            if run.mode == "ask":
                out = await asyncio.to_thread(_ask_with_retries, attrs, product, questions)
                if out is not None:
                    await run_repo.add_ask_response(sess, run.id, persona.id, out)
            elif browser_source:
                user_id = display_id(persona)
                scope = dict(workflow.scope_json)
                # 확인용 세션에서 발견한 내부 주소를 비로그인 참여자에게 배정하지 않는다.
                if (
                    site_map.site_mode(scope)
                    and not marketlog_fixture.verified(browser_source)
                    and not browser_source.get("inspection", {}).get("authenticated")
                ):
                    start_url = site_map.next_start(browser_source, seen_pages | assigned)
                    scope["_start_url"] = start_url
                    if start_url:
                        assigned.add(
                            site_map.page_key(start_url)
                        )  # 동시에 도는 사람과 같은 시작점을 받지 않게

                async def save(turn, screen, image, action, row):
                    timestamp = now_utc()
                    seen_pages.add(site_map.page_key(screen.get("url", "")))
                    await workflow_repo.add_evidence(
                        sess, run.id, persona.id, turn, screen, image, action
                    )
                    if row is not None:
                        await run_repo.add_ai_act_logs(sess, run.id, persona.id, [row])

                    if export:
                        export.record(
                            user_id, turn, screen, action, row, timestamp, participant=persona
                        )

                async def cancelled_here():
                    return await cancelled_on(sess)

                product_row = None if rule else await study_repo.get_product(sess, run.study_id)
                task_text = (
                    task.description
                    if rule
                    else task_with_context(
                        task.description, product_row.description if product_row else None, scope
                    )
                )
                extra = {}
                if not rule and scope.get("verify_after_exit"):
                    check = FollowupCheck(persona_id=persona.id, exit_turn=0)
                    followups.append(check)
                    extra["followup"] = check
                await browser.explore(
                    browser_source,
                    scope,
                    attrs,
                    task_text,
                    max_turns,
                    save,
                    cancelled_here,
                    **extra,
                    **(
                        {"decide": rule_agent.decide_browser, "tolerate_blocked": True}
                        if rule
                        else {"allow_revisit": True, "persona_confirms": True}
                    ),
                )

            else:
                product_row = None if rule else await study_repo.get_product(sess, run.study_id)
                task_text = (
                    task.description
                    if rule
                    else task_with_context(
                        task.description,
                        product_row.description if product_row else None,
                        dict(workflow.scope_json) if workflow else {},
                    )
                )
                timestamps = []
                rows = await asyncio.to_thread(
                    agent_loop,
                    attrs,
                    task_text,
                    screens,
                    start,
                    task.goal_screen_id,
                    max_turns,
                    decide=rule_agent.decide_screens if rule else decide_step,
                    on_record=lambda: timestamps.append(now_utc()),
                )
                await run_repo.add_ai_act_logs(sess, run.id, persona.id, rows)
                if export:
                    for index, row in enumerate(rows):
                        # 수동 프로토타입은 마지막 조작과 종료가 같은 turn을 쓴다.
                        export.record(
                            display_id(persona),
                            index,
                            screens[row["screen_id"]],
                            {"action": row["action"]},
                            row,
                            timestamps[index],
                            participant=persona,
                        )

        total = len(personas)
        if export and settings.personalab_upload_synthetic_profiles:
            try:
                profiles = action_profiles(run.study_id, run_id, personas)
            except Exception:
                log.exception("페르소나 내보내기 준비 실패 run_id=%s", run_id)
        concurrency = settings.run_concurrency if (run.mode == "act" and browser_source) else 1

        async def guarded(sess, persona):
            """한 명의 일시적 실패가 나머지 사람의 실행까지 멈추지 않게 한다.
            취소·키/결제/권한 오류처럼 모두에게 해당하는 오류와 예상 못한 오류는 그대로 올려 실행
            전체를 멈춘다."""
            try:
                await process(sess, persona)
            except FatalLLMError:
                raise
            except (LLMError, browser.BrowserError) as error:
                if isinstance(error, browser.BrowserCancelled):
                    raise
                if sess is not session:
                    await (
                        sess.rollback()
                    )  # 사람마다 따로 연 세션만 되돌린다. 공유 세션의 run 객체는 건드리지 않는다
                failures.append((persona.id, str(error)))
                log.warning(
                    "페르소나 실행 실패(다른 사람은 계속) run_id=%s persona_id=%s: %s",
                    run_id,
                    persona.id,
                    error,
                )

        # 웹·HTML 탐색은 실행 하나에 크로미움을 한 번만 띄워 모두가 나눠 쓴다(사람마다 새로 띄우지
        # 않는다)
        async with browser.shared_browser():
            if concurrency <= 1:
                for i, persona in enumerate(personas, 1):
                    await guarded(session, persona)
                    await run_repo.set_run_state(session, run, progress=i / total)
            else:
                # 사람 수가 많을 때 한 명씩 돌면 너무 오래 걸려서, 정해 둔 인원만큼 동시에 돌린다
                gate = asyncio.Semaphore(concurrency)
                lock = asyncio.Lock()
                finished = 0

                async def worker(persona):
                    nonlocal finished
                    async with gate:
                        async with SessionLocal() as sess:
                            await guarded(sess, persona)
                        async with lock:
                            finished += 1
                            await run_repo.set_run_state(session, run, progress=finished / total)

                try:
                    async with asyncio.TaskGroup() as group:
                        for persona in personas:
                            group.create_task(worker(persona))
                except ExceptionGroup as group_error:
                    raise group_error.exceptions[0] from None
        if await cancelled():
            raise browser.BrowserCancelled("사용자가 실행을 취소했습니다.")
        if failures and len(failures) >= total:
            raise LLMError(f"모든 페르소나의 실행이 실패했습니다. 첫 오류: {failures[0][1]}")
        if run.mode == "act":
            try:
                review = await review_run(
                    session,
                    run,
                    personas,
                    screens,
                    task.description,
                    settings.heuristic_eval and not rule,
                    cancelled,
                    workflow=workflow,
                    meta=run_meta,
                )
                review.followup_checks = [v for v in followups if v.exit_turn]
                run_meta["review"] = review.model_dump(mode="json")
            except browser.BrowserCancelled:
                raise
            except Exception:
                log.exception("후속 분석 실패 run_id=%s", run_id)
                await session.rollback()
                run = await run_repo.get_run(session, run_id)
                run_meta["review_error"] = True
            if await cancelled():
                raise browser.BrowserCancelled("사용자가 실행을 취소했습니다.")
        await persist_run_meta(session, run, run_meta, sink, len(failures))
        await run_repo.set_run_state(session, run, status=RUN_STATUS_DONE)
        if failures:
            await workflow_repo.set_control(
                session,
                run_id,
                error=(
                    f"{len(failures)}명은 실행 중 오류로 종료 기록이 없습니다. "
                    f"첫 오류: {failures[0][1]}"
                ),
            )
        await save_report_snapshot(session, run, "done")
        completed = True
    except Exception as error:
        log.exception("실행 실패 run_id=%s", run_id)
        await session.rollback()
        failed_run = await run_repo.get_run(session, run_id)
        if failed_run is not None:
            await run_repo.set_run_state(session, failed_run, status=RUN_STATUS_FAILED)
            await persist_run_meta(session, failed_run, run_meta, sink, len(failures))
            await save_report_snapshot(
                session,
                failed_run,
                "cancelled" if isinstance(error, browser.BrowserCancelled) else "failed",
            )
            await workflow_repo.set_control(
                session,
                run_id,
                error=str(error)
                if isinstance(error, browser.BrowserError | LLMError)
                else "실행을 완료하지 못했습니다. 연결 상태와 입력을 확인하세요.",
            )
    finally:
        if export:
            path = await asyncio.to_thread(export.write, settings.event_export_dir)
            if completed and path and export.records:
                await uploader.enqueue(path, export.study_id, profiles=profiles)


async def execute_in_background(run_id: int) -> None:
    """요청이 끝난 뒤 돌기 때문에 요청 세션과 별도로 연다."""
    async with SessionLocal() as session:
        # 화면 확인용 계정은 탐색 브라우저에 전달하지 않는다.
        with browser.with_session_state(None):
            await execute_run(session, run_id)
