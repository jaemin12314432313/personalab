"""대표 발언과 같은 현상을 말한 미배정 기록을 독립 검토 후보에 추가한다."""

import re
from collections import defaultdict

from app.services import evidence_rules, guide_matching, guide_scope
from app.services.review_signals import signal_id

GENERATION = re.compile(
    r"""[‘“'"]([^’”'"\n]{2,80})[’”'"]\s*(?:AI|인공지능)\s*(?:스캔|분석|생성|인식)\s*완료""",
    re.I,
)


def link_generated_results(issues, signals):
    """같은 사람이 한 생성 결과를 확인한 연속 장면만 연결한다. 원문과 문제 수는 그대로 둔다."""
    turns = {(s.ref.persona_id, s.ref.turn): s for s in signals.values()}
    groups = defaultdict(dict)
    for issue in issues:
        issue.related_context = ""
        for ref in issue.evidence:
            ref.generated_at = None
            if issue.kind not in {"trust", "control"}:
                continue
            event = signals.get(signal_id(ref))
            if not event:
                continue
            for turn in range(ref.turn, max(0, ref.turn - 5), -1):
                prev = turns.get((ref.persona_id, turn))
                if not prev or prev.page != event.page:
                    break
                if turn < ref.turn and prev.ref.action not in {"fill", "scroll", "scroll_up"}:
                    break
                match = GENERATION.search(prev.text)
                if not match:
                    continue
                # 같은 값의 전체 이름이나 두 단어 이상의 인용만 원문 출처와 연결한다.
                quotes = re.findall(r"""[‘“'"]([^’”'"]+)[’”'"]""", ref.note)
                if any(
                    q == match[1] or (len(q.split()) >= 2 and q in match[1]) for q in quotes
                ):
                    ref.generated_at = turn
                elif not (
                    re.search(
                        r"확인하지 않|한 적이 없|확인 안|입력하지 않|무슨 근거|어떤 근거", ref.note
                    )
                    and (
                        (turn == ref.turn and re.search(r"사진|스캔|자동", ref.note))
                        or (
                            "추천" in ref.note
                            and any("AI 추천" in text for text in ref.visible_notices)
                        )
                    )
                ):
                    break
                groups[ref.persona_id, turn][issue.key] = issue
                break

    contexts = defaultdict(list)
    for (person, turn), batch in groups.items():
        if not {"control", "trust"} <= {i.kind for i in batch.values()}:
            continue
        if not any(
            e.persona_id == person and e.generated_at == turn
            for item in batch.values()
            for e in item.evidence
        ):
            continue
        for issue in batch.values():
            contexts[issue.key].append((person, len(batch)))
    for issue in issues:
        links = contexts.get(issue.key)
        if links:
            people = len({person for person, _ in links})
            issue.related_context = (
                f"AI 자동 입력값 확인·수정 중 한 사람이 겪은 문제 {links[0][1]}건"
                if len(links) == 1
                else f"AI 자동 입력값의 확인과 수정 · {people}명에게서 함께 관찰"
            )


def link_price_basis(issues):
    """가격 기준을 묻는 같은 사람의 관찰에서 수량과 중량 등 두 값이 모두 같을 때만 연결한다."""
    groups = defaultdict(dict)
    for issue in issues:
        if not re.search(r"가격|판매가|금액|단가", issue.title):
            continue
        for e in issue.evidence:
            if not re.search(r"기준|어느 쪽|무슨 단위|어떤 단위", e.note):
                continue
            if not re.search(r"가격|판매가|금액|단가|\d\s*원", e.note):
                continue
            values = re.findall(
                r"(\d+(?:\.\d+)?)\s*(개입|개|매입|매|묶음|팩|봉지|kg|g|ml|l)(?![a-z])",
                e.note.lower(),
            )
            units = {unit for _, unit in values}
            if len(set(values)) != 2 or len(units) != 2:
                continue
            groups[e.persona_id, tuple(sorted(set(values)))][issue.key] = issue
    for (_, values), batch in groups.items():
        pages = {issue.page for issue in batch.values()}
        if len(pages) < 2:
            continue
        labels = " · ".join(number + unit for number, unit in values)
        message = f"{labels}의 가격 기준 혼동 · 같은 사람이 {len(pages)}개 화면에서 언급"
        for issue in batch.values():
            if not issue.related_context:
                issue.related_context = message


def topics(note):
    """화면에 같은 요소가 있어도 관찰한 속성이 다르면 별개의 문제다."""
    if re.search(r"동의|약관", note):
        if re.search(
            r"(열어|읽|보기|확인할).{0,15}(곳|링크|버튼|방법).{0,12}(없|안 보|모르)", note
        ):
            yield "약관 열람"
        elif re.search(r"(처음|미리|벌써|이미|기본|기도 전에|자마자).{0,24}(체크|선택)", note):
            yield "사전 선택"
    if re.search(r"잘[려리림]|말줄임|생략", note):
        if re.search(r"몇\s*개|\d+\s*(?:개입|매입)|수량|개수|몇\s*장", note):
            yield "수량 잘림"
        # 수량 언급이 없는 단순 말줄임은 수량 누락으로 확대하지 않는다.
        return
    if re.search(guide_matching.ACTION_CHOICE, note):
        yield "실행 동작 혼동"
    if re.search(guide_matching.DESTINATION, note):
        yield "이동 목적지 혼동"
    for name in guide_scope.intents(note):
        if name in {"입력 목적", "입력 예시 구분", "입력 보존", "비밀번호 표시", "첨부 오류"}:
            yield name
        elif name == "필수 구분" and re.search(r"별표|필수\s*표시|\* 표시", note):
            yield name


def anchors(event, note):
    """화면 묶음, 요소, 현상이 일치해야 한다. 식별자가 없는 중복 문구는 인용어를 대조한다."""
    element = event.ref.element
    if element and element in event.controls:
        for topic in topics(note):
            yield event.page, event.component, element, topic
    if re.search(r"(?:제목|이름|상품명|명칭).{0,42}(?:두 번|두번|중복|반복)", note):
        for quote in re.findall(r"[‘“'\"]([^’”'\"]+)[’”'\"]", note):
            words = quote.split()
            if words and len(set(words)) == 1:
                yield event.page, "제목 중복", words[0]


def supplement(items, pending, signals, supported):
    """서로 다른 문제에 걸치거나 이미 배정된 발언은 건드리지 않는다. 판정은 audit이 한다."""
    assigned = {signal_id(e) for i in [*items, *pending] for e in i.evidence}
    by_anchor = defaultdict(set)
    for pos, issue in enumerate(items):
        for ref in issue.evidence:
            event = signals[signal_id(ref)]
            if supported(issue, ref, signals):
                for key in anchors(event, ref.note):
                    by_anchor[key].add(pos)
    added = 0
    for code, event in signals.items():
        if code in assigned or not event.eligible or len(event.observation) != 1:
            continue
        obs = event.observation[0]
        if obs["polarity"] != "issue":
            continue
        note = obs["note"]
        matches = {pos for key in anchors(event, note) for pos in by_anchor.get(key, ())}
        if len(matches) != 1:
            continue
        issue = items[matches.pop()]
        ref = event.ref.model_copy(update={"note": note})
        if issue.page != event.page or not supported(issue, ref, signals):
            continue
        if evidence_rules.evidence_gap(issue, event, note):
            continue
        issue.evidence.append(ref)
        added += 1
    return added
