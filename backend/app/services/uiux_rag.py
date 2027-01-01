"""공공·기업 디자인 시스템과 사람·AI 상호작용 지침을 검색하는 하이브리드 RAG 검색기.

외부 벡터DB나 네트워크 호출 없이 `app/data/uiux_rag_corpus.json`(2,552개 공식 처방 청크)을
메모리 역색인(BM25 + 휴리스틱/이탈코드/화면 구조 신호 가중치 + 출처 다양성 재순위화)으로 검색한다.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

from app.core.config import GUIDE_POOL_FACTOR, REVIEW_CANDIDATES, REVIEW_GUIDE_EXCERPT
from app.schemas.report import PersonaResultOut, RagGuidelineRef, RagPrescriptionOut
from app.services import guide_matching

CORPUS_PATH = Path(__file__).resolve().parents[1] / "data" / "uiux_rag_corpus.json"
TOKEN_RE = re.compile(r"[가-힣]{2,}|[a-zA-Z0-9]{2,}")

# 화면 관찰 차원 -> 휴리스틱 기준 매핑
DIM_TO_HEURISTICS: dict[str, tuple[str, ...]] = {
    "이해": ("h2", "h6", "h8"),
    "길찾기": ("h1", "h3", "h4"),
    "시각": ("h6", "h4", "h8"),
    "입력·피드백": ("h5_9", "h8", "h1"),
    "신뢰": ("h5_9", "h3", "h4"),
    "조작성": ("h6", "h3", "h7_10"),
    "인상": ("h8", "h4"),
}

DROP_TO_HEURISTICS: dict[str, tuple[str, ...]] = {
    "UNCLEAR_PURPOSE": ("h2", "h8", "h1"),
    "TOO_MANY_STEPS": ("h8", "h7_10", "h1"),
    "PRIVACY": ("h8", "h3", "h5_9"),
    "PRICE": ("h2", "h4"),
    "TRUST": ("h3", "h4", "h5_9"),
    "FEATURE_MISSING": ("h7_10", "h6"),
    "SWITCHING_COST": ("h7_10", "h4"),
    "NAVIGATION_LOST": ("h1", "h3", "h6"),
}

DROP_DEFAULT_QUERY: dict[str, str] = {
    "UNCLEAR_PURPOSE": "첫 화면 목적 안내 명확한 타이틀 행동 유도 CTA 버튼 라이팅",
    "TOO_MANY_STEPS": "신청서 작성 사용자 입력 폼 단계 분리 필수 입력 최소화 건너뛰기 단계 표시기",
    "PRIVACY": "개인 식별 정보 입력 동의 약관 필수 선택 구분 민감 정보 수집 목적 안내",
    "PRICE": "결제 요금 조건 명확한 안내 확인 다크패턴 방지",
    "TRUST": "다크패턴 방지 신뢰 운영 정보 명확한 오류 및 확인 안내",
    "FEATURE_MISSING": "검색 필터 탐색 메뉴 도움말 빠른 경로 안내",
    "SWITCHING_COST": "로그인 간편 인증 데이터 연동 온보딩 안내",
    "NAVIGATION_LOST": "탐색 메뉴 현재 위치 단계 표시기 뒤로 이전 돌아가기 버튼 레이블 구체화",
}

DIM_DEFAULT_QUERY: dict[str, str] = {
    "이해": "UX 라이팅 쉬운 용어 명확한 버튼 레이블 타이틀 행동 결과 안내",
    "길찾기": "탐색 메뉴 탭 브레드크럼 단계 표시기 이전 돌아가기 현재 위치",
    "시각": "명도 대비 4.5 타이포그래피 글자 크기 버튼 강조 위계 Primary 레이아웃 간격",
    "입력·피드백": "텍스트 입력 레이블 플레이스홀더 인라인 오류 메시지 포커스 이동 피드백",
    "신뢰": "동의 체크박스 필수 선택 구분 다크패턴 방지 개인정보 안내",
    "조작성": "버튼 터치 영역 크기 간격 Safe Area 체크박스 조작 가능",
    "인상": "간결한 화면 구성 시각적 계층 일관성",
}

GENERIC_BUTTON_RE = re.compile(
    r"^(확인|다음|제출|보기|더\s*보기|자세히\s*보기|완료|계속|submit|next|more)$", re.I
)
SENSITIVE_FIELD_RE = re.compile(r"(휴대폰|전화번호|연락처|주소|주민|생년월일|계좌|카드)", re.I)


def _tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    for raw in TOKEN_RE.findall(text.lower()):
        tokens.append(raw)
        # 한국어 복합명사·조사 결합 보완을 위해 3글자 이상 한글은 앞 2글자 어근도 색인
        if len(raw) >= 3 and "가" <= raw[0] <= "힣":
            tokens.append(raw[:2])
    return tokens


def design_material(chunk: dict) -> bool:
    """가이드 원본은 보존하고 배포·연동 문서는 검색에서 제외한다."""
    if chunk.get("source") == "toss":
        url = chunk.get("url", "")
        if "/design/" not in url and not url.endswith("/8-writing-principles-of-toss"):
            return False
        if "/design/prepare/" in url or chunk.get("title", "").startswith(
            ("디자인 도구", "토스 디자인 시스템 (TDS)")
        ):
            return False
    return not re.search(
        r"\bSDK\b|\bAPI\b|콘솔 설정|설치 방법|개발 환경|출시 검수|피그마|\bFigma\b|"
        r"Publish 버튼|디자인 도구",
        chunk.get("title", "") + " " + chunk.get("content", ""),
        re.I,
    )


# 일상어로 남긴 반응을 설계 가이드의 검색어에 연결한다. 세 번째 값은 본문 필수 조건이다.
REVIEW_TOPICS = (
    (
        r"(?:검색|결과).{0,16}(?:없|안 나|안 뜨|못 찾)|재검색|검색 결과가 비",
        "검색 결과 없음 재검색 검색어 수정 대안 안내",
        r"검색 결과.{0,20}(?:없|존재하지|0건|없는)|재검색.{0,20}(?:도움|방법|대안)",
    ),
    (
        r"탭.{0,18}(?:헷갈|선택|구분|갈리|어느|어떤)|(?:선택|활성).{0,12}탭",
        "탭 목록 선택된 메뉴 상태 명확하게 표현 구분 인디케이터",
        r"(?:선택|활성).{0,30}(?:탭|메뉴).{0,30}(?:표현|구분|표시|강조)",
    ),
    (
        r"첨부|업로드|사진.{0,14}(?:붙었|올라|적용|반영|선택|바꾸|다시|삭제)",
        "파일 업로드 첨부 선택된 파일 상태 목록 삭제 진행 표시",
        r"(?:파일|업로드).{0,24}(?:첨부|삭제|표시|목록|상태|진행|확인|완료)",
    ),
    (
        r"(?:검색어|검색칸|검색창|주소로 검색).{0,24}(?:입력|넣|어떤|뭘|헷갈|예시|무엇)",
        "검색어 입력 필드 검색 범위 안내 예시 레이블",
        r"검색어.{0,35}(?:범위|안내|도움|레이블|예시|입력 방법)",
    ),
    (
        r"(?:먼저|미리).{0,20}(?:해야|등록|알려|안내|준비|작성)|선행 조건|순서.{0,10}헷갈",
        "서비스 신청 전 필요한 정보 사전 안내 유의사항 절차 단계",
        r"(?:사전|미리|이용 전|시작하기 전|신청 전|입력폼 상단).{0,35}(?:안내|필요|정보|확인|제공)",
    ),
    (
        r"(?:비밀번호|아이디|휴대폰|전화번호|입력).{0,22}(?:조건|예시|형식|규칙|자릿수|자리 수)",
        "입력 필드 값 형식 조건 도움말 예시 입력 방법",
        r"(?:입력|값|형식).{0,35}(?:예시|조건|방법|도움말|형식)",
    ),
    (
        r"(?:닉네임|프로필).*(?:공개|보이|보일|노출)",
        "개인정보 공개 범위 노출 동의",
        r"공개 범위|(?:닉네임|프로필).{0,18}(?:공개|노출)",
    ),
    (
        r"개인\s*정보|수집|(?:이메일|닉네임|연락처|휴대폰|전화번호).*(?:왜|어디|필요|이유|용도)",
        "개인 식별 정보 입력 필요한 이유 설명 수집 목적",
        r"(?:개인|수집|식별).*(?:이유|필요|목적|동의)",
    ),
    (
        r"글씨|글자|글꼴|폰트|대비|회색|흐리|흐려|가독|읽기 어려",
        "글자 크기 본문 타이포그래피 명도 대비 텍스트 색상 가독성",
        r"글자 크기|명도 대비|색상 대비|텍스트 크기|가독성",
    ),
    (
        r"터치|누르기|잘못 눌|눌리|버튼.{0,10}(?:작|붙어|간격)",
        "터치 영역 버튼 크기 간격 조작",
        r"(?:버튼|터치|조작).*(?:크기|간격|영역)",
    ),
    (
        r"자세히\s*보기|버튼 이름|버튼 문구|어디로|링크 이름|이동할지",
        "버튼 레이블 행동 결과 목적지 예측 링크",
        r"(?:버튼|링크|레이블).*(?:예측|목적지|명확|구체적)",
    ),
    (
        r"오류|에러|틀렸|잘못 입력|다시 입력",
        "오류 메시지 입력 필드 오류 원인 해결 방법",
        r"오류.*(?:해결|원인|설명|방법|메시지)",
    ),
    (
        r"보냈|전송|발송|처리됐|저장됐|완료됐",
        "사용자 액션 결과 메시지 성공 완료 표시 피드백",
        r"액션의 결과|성공 (?:표시|메세지|메시지)|작업 결과.{0,16}(?:제공|전달|확인)",
    ),
    (
        r"처리 중|로딩|진행 상태",
        "작업 결과 성공 완료 상태 알림 메시지 진행 상태 피드백",
        r"(?:완료|성공|진행 상태|처리 결과).*(?:알림|안내|표시|메시지|피드백)",
    ),
    (
        r"단계가 많|너무 길|입력.{0,8}많|반복 입력|번거로|번거롭",
        "입력폼 필수 입력 항목 최소화 중복 정보 단계 간소화",
        r"(?:입력|항목|단계).*(?:최소|줄이|중복|반복|간소)",
    ),
)


def review_topic(query):
    return next((t for t in REVIEW_TOPICS if re.search(t[0], query)), None)


def issue_candidates(title, element, reason, limit):
    """UI 문제 내용과 본문이 겹치는 후보만 남긴다. 출처 선택은 다음 단계에서 한다."""
    if limit <= 0:
        return []
    context = query = f"{title} {element} {reason}"
    terms = set(_tokenize(query)) - {
        "사용",
        "사용자",
        "화면",
        "문제",
        "있어",
        "없어",
        "대한",
        "입력",
        "요소",
        "다음",
        "버튼",
        "확인",
        "안내",
        "표시",
        "하기",
    }
    if not terms:
        return []
    topic = review_topic(title) or review_topic(reason) or review_topic(element)
    pricing = re.search(r"요금|가격|비용|구독|[0-9]원", query)
    if topic:
        query = f"{topic[1]} {query}"
    # 평가와 개선의 반환 수가 달라도 같은 범위에서 문맥이 맞는 문서를 찾는다.
    candidates = get_index().search(
        query, top_k=max(REVIEW_CANDIDATES, limit) * GUIDE_POOL_FACTOR, diversify_sources=False
    )
    vector = guide_matching.concepts(title, element, reason)
    # 검색 결과, 개인정보 수집 목적 등 명시된 맥락은 일반적인 '다음 단계'나
    # '입력 필드'보다 우선한다. 이때도 기존 본문 일치 조건을 그대로 적용한다.
    specific = re.search(
        r"검색 결과|재검색|검색창|검색어|검색칸|선택.{0,8}탭|탭.{0,12}(?:구분|선택|활성)|"
        r"수집|(?:닉네임|프로필).{0,20}(?:공개|노출)|"
        r"(?:이메일|연락처|휴대폰|전화번호).{0,22}(?:왜|이유|용도)|"
        r"(?:비밀번호|아이디|입력).{0,12}(?:조건|형식|자릿수|규칙)",
        title or reason,
    )
    if vector and not (specific and topic):
        ranked = guide_matching.rank(get_index(), vector, context, candidates, limit)
        if ranked or not topic:
            return ranked
    refs = []
    for c in candidates:
        if not guide_matching.compatible(c["title"], context):
            continue
        ref = to_guideline_ref(c, excerpt_limit=REVIEW_GUIDE_EXCERPT)
        content = ref.excerpt
        if (
            re.search(r"선택.{0,8}탭|탭.{0,12}(?:구분|선택|활성)", title or reason)
            and "탭" not in content
        ):
            continue
        if re.search(
            r"수집|(?:이메일|연락처|휴대폰|전화번호).{0,22}(?:왜|이유|용도)", title or reason
        ) and not re.search(r"수집|필요한 이유|입력.{0,16}(?:목적|이유)", content):
            continue
        if re.search(r"전화번호|생년월일|성별", content[:110]) and not re.search(
            r"전화번호|생년월일|성별|연락처|휴대폰", context
        ):
            continue
        if re.search(r"비밀번호.{0,12}(?:조건|규칙|형식)", title or reason) and not re.search(
            r"비밀번호|입력 조건|입력 규칙|입력 형식", content
        ):
            continue
        if topic and not re.search(topic[2], content):
            continue
        if not topic and len(terms.intersection(_tokenize(content))) < 2:
            continue
        if any(
            word in ref.title and word not in query for word in ("긴급 공지", "건너뛰기", "Haptic")
        ):
            continue
        if pricing and not topic and not re.search("요금|가격|비용|금액|결제", content):
            continue
        if "Icons" in ref.title and "아이콘" not in query:
            continue
        refs.append(ref)
        if len(refs) >= limit:
            break
    return refs[:limit]


class _RagIndex:
    def __init__(self, payload: dict) -> None:
        self.version: str = payload.get("version", "")
        self.sources: dict = payload.get("sources", {})
        self.chunks: list[dict] = payload.get("chunks", [])
        self.doc_freqs: Counter[str] = Counter()
        self.doc_tokens: list[Counter[str]] = []
        self.doc_lens: list[int] = []

        for chunk in self.chunks:
            # 제목 가중치를 높이기 위해 제목을 2회 반영
            toks = _tokenize(f"{chunk['title']} {chunk['title']} {chunk['content']}")
            counts = Counter(toks)
            self.doc_tokens.append(counts)
            self.doc_lens.append(max(1, len(toks)))
            for tok in counts:
                self.doc_freqs[tok] += 1

        self.total_docs = max(1, len(self.chunks))
        self.avg_dl = sum(self.doc_lens) / self.total_docs if self.doc_lens else 1.0

    def search(
        self,
        query: str,
        *,
        drop_reasons: tuple[str, ...] | list[str] = (),
        heuristics: tuple[str, ...] | list[str] = (),
        domain: str | None = None,
        top_k: int = 3,
        diversify_sources: bool = True,
    ) -> list[dict]:
        q_tokens = _tokenize(query)
        drop_set = set(drop_reasons)
        heur_set = set(heuristics)
        k1, b = 1.5, 0.75
        scored: list[tuple[float, int]] = []

        for idx, chunk in enumerate(self.chunks):
            tf_map = self.doc_tokens[idx]
            dl = self.doc_lens[idx]
            bm25 = 0.0
            for qt in q_tokens:
                tf = tf_map.get(qt, 0)
                if not tf:
                    continue
                df = self.doc_freqs.get(qt, 0)
                idf = math.log(1.0 + (self.total_docs - df + 0.5) / (df + 0.5))
                bm25 += idf * (tf * (k1 + 1.0)) / (tf + k1 * (1.0 - b + b * dl / self.avg_dl))

            if bm25 <= 0.0 or not design_material(chunk):
                continue

            boost = 0.0
            if drop_set:
                matched_drops = drop_set.intersection(chunk.get("drop_reasons") or ())
                boost += 2.2 * len(matched_drops)
            if heur_set:
                matched_heurs = heur_set.intersection(chunk.get("heuristics") or ())
                boost += 1.8 * len(matched_heurs)
            if domain and (chunk.get("domain") == domain or chunk.get("domain") == "UI·UX"):
                boost += 0.8
            # 실행 가능한 Do/Don't 또는 번호 지침이 있는 청크 가산
            content = chunk.get("content", "")
            if (
                "[Do" in content
                or "모범 사례" in content
                or "피해야 할 사례" in content
                or chunk["title"].startswith(("컴포넌트", "서비스 패턴", "기본 패턴"))
            ):
                boost += 1.1

            total = bm25 + boost
            if total > 1.5:
                scored.append((total, idx))

        scored.sort(key=lambda item: item[0], reverse=True)
        if not diversify_sources or len(scored) <= top_k:
            return [self.chunks[idx] for _, idx in scored[:top_k]]

        # 한 출처가 독점하지 않도록 상위 후보에서 출처 다양성(KRDS · 토스 · 당근 · 라인) 우선 선발
        selected: list[dict] = []
        used_idx: set[int] = set()
        seen_sources: Counter[str] = Counter()
        pool = scored[: max(top_k * 8, 24)]

        # 1패스: 점수가 충분히 높은 서로 다른 출처부터 1개씩 선발
        top_score = pool[0][0] if pool else 0.0
        for score, idx in pool:
            if len(selected) >= top_k:
                break
            src = self.chunks[idx]["source"]
            if seen_sources[src] == 0 and score >= top_score * 0.52:
                selected.append(self.chunks[idx])
                used_idx.add(idx)
                seen_sources[src] += 1

        # 2패스: 남은 자리는 점수 순으로 채움(동일 제목 중복 방지)
        seen_titles = {c["title"] for c in selected}
        for _, idx in pool:
            if len(selected) >= top_k:
                break
            if idx in used_idx:
                continue
            cand = self.chunks[idx]
            if cand["title"] in seen_titles:
                continue
            selected.append(cand)
            used_idx.add(idx)
            seen_titles.add(cand["title"])

        return selected


@lru_cache(maxsize=1)
def get_index() -> _RagIndex:
    if not CORPUS_PATH.is_file():
        return _RagIndex({"version": "empty", "sources": {}, "chunks": []})
    payload = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    supplement = CORPUS_PATH.with_name("review_principles.json")
    if supplement.is_file():
        for item in json.loads(supplement.read_text(encoding="utf-8")):
            payload["chunks"].append(
                dict(item, domain="UI·UX", page=None, heuristics=[], drop_reasons=[])
            )
            source = payload["sources"].setdefault(
                item["source"], {"name": item["authority"], "chunks": 0}
            )
            source["chunks"] += 1
        payload["version"] += "+principles.1"
    return _RagIndex(payload)


def corpus_stats() -> dict:
    idx = get_index()
    return {
        "ready": len(idx.chunks) > 0,
        "version": idx.version,
        "total_chunks": len(idx.chunks),
        "sources": idx.sources,
    }


def _clean_doc_text(text: str) -> str:
    cleaned = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", text or "")
    cleaned = re.sub(r"<[^>]+>", "", cleaned)
    cleaned = re.sub(r"\*\*([^*]+)\*\*", r"\1", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _excerpt(text: str, limit: int = 260) -> str:
    flat = _clean_doc_text(text)
    return flat if len(flat) <= limit else flat[:limit].rstrip() + "…"


def to_guideline_ref(chunk: dict, excerpt_limit: int = 260) -> RagGuidelineRef:
    raw_url = chunk.get("url") or ""
    clean_url = "" if raw_url.endswith("/undefined") else raw_url
    return RagGuidelineRef(
        id=chunk["id"],
        source=chunk["source"],
        authority=chunk["authority"],
        title=_clean_doc_text(chunk["title"]),
        citation=_clean_doc_text(chunk["citation"]),
        url=clean_url,
        page=chunk.get("page"),
        domain=chunk.get("domain") or "UI·UX",
        excerpt=_excerpt(chunk["content"], excerpt_limit),
    )


def retrieve_guidelines(
    query: str,
    *,
    drop_reasons: tuple[str, ...] | list[str] = (),
    heuristics: tuple[str, ...] | list[str] = (),
    domain: str | None = None,
    top_k: int = 3,
    diversify_sources: bool = True,
) -> list[dict]:
    return get_index().search(
        query,
        drop_reasons=drop_reasons,
        heuristics=heuristics,
        domain=domain,
        top_k=top_k,
        diversify_sources=diversify_sources,
    )


def format_rag_context_for_journey(task: str, screens: list[dict], top_k: int = 5) -> str:
    """휴리스틱 평가 프롬프트에 전달할 화면별 지침."""
    idx = get_index()
    if not idx.chunks or not screens:
        return ""

    signals: list[str] = [task]
    drop_codes: list[str] = []
    heur_keys: list[str] = []

    for s in screens:
        elements = s.get("elements") or []
        inputs = [el for el in elements if el.get("kind") in ("input", "textarea", "select")]
        buttons = [el for el in elements if el.get("kind") in ("a", "button")]
        if len(inputs) >= 5:
            signals.append(
                "신청서 작성 입력 폼 필수 입력 과다 단계 분리 건너뛰기 텍스트 입력 레이블"
            )
            heur_keys.extend(["h8", "h7_10", "h1"])
            drop_codes.append("TOO_MANY_STEPS")
        if any(SENSITIVE_FIELD_RE.search(el.get("text") or "") for el in inputs):
            signals.append("개인 식별 정보 입력 개인정보 수집 목적 동의 필수 선택 구분")
            heur_keys.extend(["h3", "h5_9"])
            drop_codes.append("PRIVACY")
        if any(GENERIC_BUTTON_RE.search((el.get("text") or "").strip()) for el in buttons):
            signals.append("버튼 CTA 라이팅 명확한 행동 유도 결과 중심 문구 Primary 버튼 위계")
            heur_keys.extend(["h2", "h4", "h6"])
        for act in s.get("actions") or []:
            if act.get("reason"):
                signals.append(str(act["reason"]))
            if act.get("drop_reason"):
                code = str(act["drop_reason"])
                drop_codes.append(code)
                signals.append(DROP_DEFAULT_QUERY.get(code, ""))
                heur_keys.extend(DROP_TO_HEURISTICS.get(code, ()))

    chunks = idx.search(
        " ".join(signals),
        drop_reasons=list(dict.fromkeys(drop_codes)),
        heuristics=list(dict.fromkeys(heur_keys)) or ["h1", "h2", "h5_9", "h8"],
        top_k=top_k,
        diversify_sources=True,
    )
    if not chunks:
        return ""

    lines = [
        "[참조 한국형 UI·UX 표준 가이드라인 (RAG 검색 결과)]",
        "개선 제안은 아래의 가이드 중 화면 사실에 맞는 항목을 적용해 "
        "'[화면 ID · 요소명] 수정안 (근거 문서명)' 형식으로 작성한다.",
    ]
    for c in chunks:
        lines.append(f"- ({c['id']} | {c['citation']}) {_excerpt(c['content'], 320)}")
    return "\n".join(lines)


def _action_summary(
    screen_title: str,
    code: str | None,
    dimension: str | None,
    sample_note: str,
    refs: list[RagGuidelineRef],
    screen_elements: list[dict],
) -> str:
    """이전 회차용 참고 자료. 검색 결과를 수정 처방이나 이탈의 근거로 단정하지 않는다."""
    return f"‘{screen_title}’ 관련 가이드 후보 · {dimension or code} · {_excerpt(sample_note, 70)}"


def prescriptions_for_results(
    results: list[PersonaResultOut],
    screens_meta: list[dict] | None = None,
    max_items: int = 6,
) -> list[RagPrescriptionOut]:
    """리포트 응답(ReportOut.prescriptions)에 실어 보낼 화면·문제별 지침."""
    idx = get_index()
    if not idx.chunks or not results:
        return []

    screen_map: dict[str, dict] = {str(s.get("id") or ""): s for s in (screens_meta or [])}

    # 1) 자발적 이탈(abandon) 그룹 수집
    drop_groups: dict[tuple[str, str], list[str]] = {}
    # 2) 이탈이 없더라도 남긴 UX 문제 관찰(observations polarity=issue) 그룹 수집
    obs_groups: dict[tuple[str, str], tuple[int, list[str]]] = {}
    obs_people: dict[tuple[str, str], set[int]] = {}

    sev_score = {"blocking": 3, "moderate": 2, "minor": 1}

    for r in results:
        if not r.act:
            continue
        end = r.act.end
        if end.result == "drop" and end.drop_reason and end.drop_reason != "MAX_TURNS":
            last_ev = r.act.events[-1] if r.act.events else None
            # 시스템 강제 반복 종료(마지막 행동이 abandon이 아닌 NAVIGATION_LOST) 구분
            if not (
                end.drop_reason == "NAVIGATION_LOST"
                and (not last_ev or last_ev.action != "abandon")
            ):
                scr = end.screen or (r.act.path[-1] if r.act.path else "")
                key = (scr, end.drop_reason)
                reason_txt = (last_ev.reason if last_ev and last_ev.reason else "") or ""
                drop_groups.setdefault(key, []).append(reason_txt)

        for ev in r.act.events:
            for obs in ev.observations or []:
                if obs.polarity != "issue" or not obs.note:
                    continue
                key = (ev.screen, obs.dimension)
                cur_rank, notes = obs_groups.get(key, (0, []))
                new_rank = max(cur_rank, sev_score.get(obs.severity or "", 1))
                obs_people.setdefault(key, set()).add(r.id)
                notes.append(obs.note)
                obs_groups[key] = (new_rank, notes)

    prescriptions: list[RagPrescriptionOut] = []

    # 우선순위 1: 이탈 발생 화면·사유 (인원 많은 순)
    for (scr_id, code), quotes in sorted(
        drop_groups.items(), key=lambda x: len(x[1]), reverse=True
    ):
        if len(prescriptions) >= max_items:
            break
        s_info = screen_map.get(scr_id) or {}
        s_title = str(s_info.get("label") or scr_id or "해당 화면")
        s_elems = s_info.get("elements") or []
        elem_names = " ".join(str(e.get("text") or "") for e in s_elems[:12])
        query = f"{s_title} {DROP_DEFAULT_QUERY.get(code, '')} {' '.join(quotes[:3])} {elem_names}"
        matched = idx.search(
            query,
            drop_reasons=[code],
            heuristics=list(DROP_TO_HEURISTICS.get(code, ())),
            top_k=3,
            diversify_sources=True,
        )
        if not matched:
            continue
        refs = [to_guideline_ref(c) for c in matched]
        prescriptions.append(
            RagPrescriptionOut(
                screen=scr_id,
                code=code,
                dimension=None,
                affected_count=len(quotes),
                summary=_action_summary(
                    s_title, code, None, quotes[0] if quotes else "", refs, s_elems
                ),
                references=refs,
            )
        )

    # 우선순위 2: 주요 화면별 UX 문제 관찰 (심각도와 인원 순)
    ranked_obs = sorted(
        obs_groups.items(),
        key=lambda x: (x[1][0], len(obs_people[x[0]])),
        reverse=True,
    )
    for (scr_id, dim), (_rank, notes) in ranked_obs:
        if len(prescriptions) >= max_items:
            break
        s_info = screen_map.get(scr_id) or {}
        s_title = str(s_info.get("label") or scr_id or "해당 화면")
        s_elems = s_info.get("elements") or []
        elem_names = " ".join(str(e.get("text") or "") for e in s_elems[:12])
        domain = "UI" if dim in ("시각", "조작성") else "UI·UX"
        query = f"{s_title} {DIM_DEFAULT_QUERY.get(dim, '')} {' '.join(notes[:3])} {elem_names}"
        matched = idx.search(
            query,
            heuristics=list(DIM_TO_HEURISTICS.get(dim, ())),
            domain=domain,
            top_k=3,
            diversify_sources=True,
        )
        if not matched:
            continue
        refs = [to_guideline_ref(c) for c in matched]
        prescriptions.append(
            RagPrescriptionOut(
                screen=scr_id,
                code=None,
                dimension=dim,
                affected_count=len(obs_people[(scr_id, dim)]),
                summary=_action_summary(
                    s_title, None, dim, notes[0] if notes else "", refs, s_elems
                ),
                references=refs,
            )
        )

    return prescriptions
