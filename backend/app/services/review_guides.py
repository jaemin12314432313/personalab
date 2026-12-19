"""평가와 개선이 공유하는 근거 검색. 검색 결과와 검증된 인용을 분리한다."""

import logging
import re
from itertools import islice, zip_longest

from app.core.config import (
    REVIEW_CANDIDATES,
    REVIEW_GUIDE_ALTERNATIVES,
    REVIEW_GUIDE_CONTEXTS,
    REVIEW_GUIDE_LIMIT,
    REVIEW_GUIDE_QUERIES,
    REVIEW_MIN_QUOTE,
    REVIEW_TEXT_LIMIT,
)
from app.services import guide_matching, guide_scope, uiux_rag
from app.services.review_signals import signal_id

log = logging.getLogger(__name__)


def search(title, element, notes, limit, *, include_alternatives=False):
    try:
        ranked = uiux_rag.issue_candidates(title, element, notes, limit)
        return guide_scope.retrieve(
            uiux_rag.get_index(),
            ranked,
            element,
            notes,
            limit,
            include_alternatives=include_alternatives,
        )
    except (OSError, ValueError, KeyError, TypeError):
        log.warning("가이드 검색 실패. 관찰 기록만 사용합니다.", exc_info=True)
        return []


def _target(text, signal):
    component = getattr(signal, "component", "")
    return f"[{component}] {text}" if component else text


def _query_note(signal, note):
    # 제출을 시도했다는 기록은 저장 성공의 증거가 아니다. 입력 검증에 막힌
    # 시점의 "끝났는지 모르겠다"를 완료 알림 규칙으로 연결하지 않는다.
    invalid = getattr(signal, "validation_after", False) or getattr(
        signal, "previous_validation", ""
    )
    if (
        invalid
        or getattr(signal, "submitted_before", None) is False
        and re.search(r"상품|등록 상품|올린|판매", note)
    ) and "처리 결과" in guide_scope.intents(note):
        return ""
    return note


def for_evaluation(signals):
    """같은 화면·행동의 발언을 묶고, 한 화면이 후보를 독점하지 않게 순환 선택한다."""
    groups = {}
    for code, s in signals.items():
        if s.flag in {"unchecked", "limited", "scenario"}:
            continue
        notes = [o for o in s.observation if o["polarity"] == "issue"]
        if not s.observation and (
            s.ref.action == "abandon" or s.flag or uiux_rag.review_topic(s.ref.note)
        ):
            notes = [{"dimension": "", "note": s.ref.note or s.detail}]
        for observation in notes:
            note = _query_note(s, observation["note"])
            if not note:
                continue
            topic = guide_scope.intents(note)
            target = _target(s.ref.element or "", s)
            key = (s.page, target, observation["dimension"], topic or (note,))
            codes, texts = groups.setdefault(key, ([], []))
            codes.append(code)
            if note not in texts and len(texts) < REVIEW_GUIDE_CONTEXTS:
                texts.append(note)
    # 쿼리 수를 제한하기 전에 화면별로 한 그룹씩 순환한다.
    by_page = {}
    for key, value in groups.items():
        by_page.setdefault(key[0], []).append((key, value))
    for page_groups in by_page.values():
        # 같은 화면에 발언이 많아도 오류 복구에 관한 관찰이 검색 예산에서 밀리지 않게 한다.
        page_groups.sort(key=lambda item: "오류 위치" not in item[0][3])
    ordered = (item for batch in zip_longest(*by_page.values()) for item in batch if item)
    results = []
    for (_, target, _, _), (codes, notes) in islice(ordered, REVIEW_GUIDE_QUERIES):
        docs = search("", target, "\n".join(notes), REVIEW_GUIDE_ALTERNATIVES)
        # 같은 검색 묶음이라도 각 관찰이 직접 뒷받침하는 지침만 배정한다.
        matched = []
        for doc in docs:
            linked = []
            for code in codes:
                event = signals[code]
                texts = [o["note"] for o in event.observation if o["polarity"] == "issue"]
                if not event.observation:
                    texts = [event.ref.note or event.detail]
                if any(guide_scope.verified(doc, _query_note(event, n), target) for n in texts):
                    linked.append(code)
            if linked:
                matched.append((doc, linked))
        results.append(matched)
    items = {}
    allowed = {}
    for row in zip_longest(*results):
        for pair in row:
            if not pair:
                continue
            doc, codes = pair
            if doc.id not in items and len(items) >= REVIEW_GUIDE_LIMIT:
                continue
            # 한 문서 안의 다른 문장이 이미 배정된 관찰의 근거를 덮어쓰지 못하게 한다.
            if doc.id in items and items[doc.id] != doc:
                continue
            items[doc.id] = doc
            for code in codes:
                allowed.setdefault(code, set()).add(doc.id)
    return items, allowed


def _grounded_note(ref, note):
    # 검색에만 생성 맥락을 추가한다. 인용하는 발언과 화면 원문은 변경하지 않는다.
    return f"AI 자동 입력 · {note}" if note and getattr(ref, "generated_at", None) else note


def for_improvement(issue, signals, *, with_plan=False):
    """한 사람의 첫 행동 대신 여러 사람의 기록과 평가 근거를 함께 사용한다."""
    records = {}
    queries = {}
    # 같은 사람의 반복 기록보다 다른 참여자의 첫 반응을 먼저 포함한다.
    first = {}
    for e in issue.evidence:
        first.setdefault(e.persona_id, e)
    for e in [*first.values(), *issue.evidence]:
        signal = signals[signal_id(e)]
        target = e.element if e.element is not None else issue.element or e.target
        key = (getattr(signal, "component", ""), target, e.note)
        if key not in records or (
            getattr(signal, "correction", None) and "correction" not in records[key]
        ):
            queries[key] = _grounded_note(e, _query_note(signal, e.note[:REVIEW_TEXT_LIMIT]))
            records[key] = {
                **({"generated_at": e.generated_at} if getattr(e, "generated_at", None) else {}),
                **(
                    {"correction": signal.correction} if getattr(signal, "correction", None) else {}
                ),
                "target": target,
                "component": getattr(signal, "component", ""),
                "action_target": e.target,
                "dimension": e.dimension,
                "note": e.note[:REVIEW_TEXT_LIMIT],
                "controls": signal.controls,
                "next_action": e.next_action,
                "validation_after": getattr(signal, "validation_after", False),
                "saved_before": getattr(signal, "saved_before", None),
            }
    # 같은 말이 앞부분을 차지해 뒤쪽의 구체적인 단서가 빠지지 않게 한다.
    rows = [(record, queries[key]) for key, record in records.items()]
    if len(rows) > REVIEW_GUIDE_CONTEXTS:
        rows.sort(key=lambda r: (not r[0].get("correction"), not r[0]["validation_after"]))
        representatives = {}
        rest = []
        for record, note in rows:
            signature = (record["component"], guide_scope.intents(note))
            if signature not in representatives:
                representatives[signature] = record, note
            else:
                rest.append((record, note))
        rows = (
            sorted(
                representatives.values(),
                key=lambda r: (not r[0].get("correction"), not guide_scope.intents(r[1])),
            )
            + rest
        )
        rows = rows[:REVIEW_GUIDE_CONTEXTS]
    evidence = [r for r, _ in rows]
    query_notes = [n for _, n in rows]
    # 단서·조작·반응은 반드시 같은 관찰에서 와야 한다. 평가 인용도 예외가 아니다.
    targets = [
        f"[{e['component']}] {e['target']}" if e["component"] else e["target"] or ""
        for e in evidence
    ]
    pool = search(
        issue.title,
        " ".join(dict.fromkeys(targets)),
        "\n".join(query_notes),
        REVIEW_CANDIDATES,
        include_alternatives=True,
    )
    if issue.guideline:
        pool.insert(0, issue.guideline)
    bound = {}
    for doc in pool:
        key = (doc.id, doc.excerpt)
        if key in bound or not applies(issue, doc):
            continue
        paired = [
            pos
            for pos, (note, target) in enumerate(zip(query_notes, targets, strict=True), 1)
            if note
            and applies_to_text(f"{target} {note}", doc, issue.title)
            and guide_scope.verified(doc, note, target)
        ]
        if paired:
            bound[key] = (doc, paired)
    directions = guide_scope.align([d for d, _ in bound.values()])
    choices = {}
    for group in directions:
        if group.conflict:
            continue
        # 원문은 문서당 한 문장만 전달한다. 다른 회사의 원문을 이어 붙이지 않는다.
        doc = next((d for d in group.sources if d.id not in choices), None)
        if doc is None:
            continue
        choices[doc.id] = (doc, group, bound[doc.id, doc.excerpt][1])
        if len(choices) >= REVIEW_CANDIDATES:
            break
    if with_plan:
        return evidence, choices
    return evidence, [d for d, _, _ in choices.values()]


def proposal_sources(issue, fix, signals):
    """검증자가 선택할 수 있는 근거만 재검색한다. 자동으로 출처를 붙이지 않는다."""
    _, choices = for_improvement(issue, signals, with_plan=True)
    result = {}
    for _, group, _ in choices.values():
        for doc in group.sources:
            if supported_action(issue, fix, doc) and citation(doc, doc.excerpt):
                result.setdefault(doc.id, doc)
                break
    return list(result.values())


def supported_action(issue, fix, doc):
    """검증과 출력에서 같은 원문·관찰·수정 단계만 연결한다."""
    if not doc or not fix.steps:
        return ""
    draft = issue.model_copy(update={"fix": fix})
    if not applies(draft, doc, proposal=True):
        return ""
    topic = guide_scope.align([doc])[0].name
    for pos, step in enumerate(fix.steps, 1):
        for event in issue.evidence:
            target = _observed_target(event)
            note = _grounded_note(event, event.note)
            if not guide_scope.verified(doc, note, target, [step]):
                continue
            if topic == "버튼 이름" and (rename := guide_scope.button_rename(step, target)):
                return rename
            return f"변경 {pos} · {topic}" if len(fix.steps) > 1 else topic
    return ""


def conditions(doc):
    """인용문 뒤의 적용 조건·예외는 모델이 확인하되 인용문에는 합치지 않는다."""
    if not doc:
        return []
    try:
        originals, _ = guide_scope.catalogue(uiux_rag.get_index())
    except (OSError, ValueError, KeyError, TypeError):
        return []
    original = originals.get(doc.id)
    if not original or not doc.excerpt or doc.excerpt not in original.excerpt:
        return []
    rest = original.excerpt.partition(doc.excerpt)[2].strip()
    return [
        line
        for line in re.split(r"(?<=[.!?])\s+", rest)
        if line.endswith(".")
        and len(line) <= REVIEW_TEXT_LIMIT
        and re.search(r"경우|때는|단,|제외|하지 않|할 수 없|해서는 안|되지 않|다만", line)
        and not re.search(r"㏂|^[-•#]|피해야 할 사례", line)
    ][:REVIEW_GUIDE_ALTERNATIVES]


def prompt_choice(doc, group, positions):
    return {
        **prompt_ref(doc),
        "principle": group.name,
        "evidence_rows": positions,
        "conditions": conditions(doc),
        "related_sources": list(
            dict.fromkeys(x.authority for x in group.sources if x.source != doc.source)
        ),
    }


def prompt_ref(doc):
    return {"id": doc.id, "source": doc.authority, "title": doc.title, "excerpt": doc.excerpt}


def citation(doc, quote):
    if not doc or not quote:
        return None
    # PDF의 줄 바꿈은 무시하되, 출력은 원문에서 해당 구간만 가져온다.
    cleaned = " ".join(quote.split())
    if len(cleaned) < REVIEW_MIN_QUOTE or cleaned.endswith("…"):
        return None
    match = re.search(r"\s+".join(map(re.escape, cleaned.split())), doc.excerpt)
    if not match:
        return None
    # 금지 문구가 중간에 잘려 반대 의미가 되는 경우를 거른다.
    tail = doc.excerpt[match.end() :].lstrip()
    if re.match(r"(?:(?:하|되)?지\s*(?:않|말|마|못)|해서는\s*안|할\s*수\s*없|을\s*제외)", tail):
        return None
    return doc.model_copy(update={"excerpt": match.group()})


# 서로 다른 절차에만 적용되는 지침은 문구가 실제 원문이어도 근거로 사용하지 않는다.
# 텍스트가 짧은 기록에서는 관련성을 보수적으로 판단해 반응만 남긴다.
CONTEXT_RULES = (
    (
        r"되돌릴 수 없|철회가 불가|취소할 수 없|수정할 수 없는",
        r"되돌|철회|취소 불가|변경 불가|확정 후|제출 후.{0,12}수정",
    ),
    (
        r"클릭 가능.{0,25}영역|타깃 영역|터치 영역",
        r"터치|조작 영역|누르기|작아서|간격|잘못 눌|클릭 영역|누를 수 있",
    ),
    (r"신청(?:서| 완료).{0,40}(포함하지|제외한다)", r"신청서|신청 완료"),
    (r"가입.{0,10}전송|인증번호", r"인증|본인 확인|일회용 번호"),
    (
        r"입력.{0,10}(?:필요한 이유|수집)|수집.{0,18}(필요|목적)",
        r"수집|사유|이유|왜.{0,15}(?:묻|필요|요구|입력)|어디에 쓰",
    ),
    (r"(?:파일|사진).{0,20}업로드|첨부하는 데", r"첨부|업로드|파일|사진|영상"),
)


def _observed_target(e):
    target = e.element or e.target or ""
    if e.action == "click" and target == e.target:
        return f"[클릭] {target}"
    return target


def applies(issue, ref, *, proposal=False):
    if not ref:
        return False
    context = " ".join([issue.title, issue.element or "", *(e.note for e in issue.evidence)])
    # 제안에 새로 쓴 단어로 원래 관찰과 무관한 지침의 적용 범위를 넓히지 않는다.
    if getattr(ref, "title", "") and not guide_matching.compatible(ref.title, context):
        return False
    if not applies_to_text(context, ref, issue.title):
        return False
    if not getattr(ref, "id", None):
        # 원문 검사만 하는 호출자를 지원하되 보고서의 문서 참조에는 실제 출처가 필요하다.
        return not getattr(ref, "title", None)
    if proposal and (not issue.fix or not issue.fix.steps):
        return False
    steps = issue.fix.steps if proposal else ()
    for e in issue.evidence:
        target = _observed_target(e)
        if guide_scope.verified(ref, _grounded_note(e, e.note), target, steps):
            return True
    return False


def applies_to_text(context, ref, title=""):
    quote = " ".join(ref.excerpt.split())
    if re.search(r"수집|정보의 입력", quote) and re.search(
        r"노출|공개 범위|가림", title or context
    ):
        if not re.search(r"노출|공개 범위|가림|마스킹", quote):
            return False
    # 구성 요소 정의만으로 배치나 변경 방향을 정당화할 수 없다.
    if re.search(r"상태를 관리합니다|용어 정의|사용되는 컴포넌트이다", quote):
        return False
    return all(
        not re.search(condition, quote) or re.search(required, context)
        for condition, required in CONTEXT_RULES
    )
