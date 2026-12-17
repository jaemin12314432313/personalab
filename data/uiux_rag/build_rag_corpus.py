"""4대 표준(KRDS 2025.08 PDF + 토스 + 라인 LDS + 당근 SEED) 통합 UI·UX 처방 RAG 코퍼스 빌더.

- KRDS PDF(1,181페이지)에서 공공기관 전용 행정 상징(공식 배너·운영기관 식별자·정책 정보 확인·서문)을 제외하고,
  디자인 원칙·디자인 스타일(색상/명도대비/타이포/레이아웃)·컴포넌트·기본 패턴·서비스 패턴(검색/로그인/신청·입력폼/오류/동의)의
  모든 사용성·접근성 규칙을 실제 인쇄 페이지 번호(p.XX)와 함께 추출한다.
- 수집 완료된 토스(43개), 당근 SEED(83개), 라인 LDS(103개) 원문에서 순수 코드 import/변경이력/정산 세금 문서를 걸러내고,
  모든 UI·UX 규칙·Do & Don't·라이팅·다크패턴·컴포넌트 위계 섹션을 청크 단위로 정제한다.
- 각 청크에 연결 휴리스틱(h1~h8), 관련 이탈 코드(DROP_REASONS), UI/UX 구분 태그, 출처(citation + url/page)를 부여해
  백엔드가 외부 벡터DB 없이도 밀리초 단위로 하이브리드(BM25 + 화면 신호 매칭 + 출처 다양성) 검색할 수 있는
  `backend/app/data/uiux_rag_corpus.json`을 생성한다.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import pymupdf

REPO_ROOT = Path(__file__).resolve().parents[2]
PDF_PATH = REPO_ROOT.parent / "디지털 정부서비스 UIUX 가이드라인(2025.08).pdf"
RAW_DIR = Path(__file__).resolve().parent / "raw"
BACKEND_DATA_DIR = REPO_ROOT / "backend" / "app" / "data"

# 공공기관 전용 항목 제외 필터
KRDS_SKIP_BREADCRUMB = (
    "가이드라인 소개",
    "공식 배너",
    "운영기관 식별자",
    "정책 정보 확인",
    "용어집",
    "디자인 토큰",
)

# 온라인 문서 중 비-UI/UX 운영·정산·빌드 전용 문서 제외
TOSS_SKIP_URL = re.compile(
    r"(register-business|settlement|publicity|copyright|console-minor|service-termination|"
    r"build-profiles|build-process|anon-key|anonymous-key|migration\.md|figma-ui-license)",
    re.I,
)
DAANGN_SKIP_URL = re.compile(
    r"(design-token/reference|changelog|migration|updates|lynx|breeze|ai-integration)",
    re.I,
)

# 휴리스틱(h1~h8) 및 이탈사유(DROP_REASONS) 자동 태깅 키워드 사전
HEURISTIC_RULES: dict[str, re.Pattern[str]] = {
    "h1": re.compile(r"(단계\s*표시|진행\s*상태|스피너|로딩|피드백|스낵바|토스트|배지|현재\s*위치|상태\s*안내|progress|loading|status|indicator|feedback)", re.I),
    "h2": re.compile(r"(라이팅|문구|용어|해요체|능동형|명확|이해|직관|레이블|타이틀|동사|CTA|writing|voice|tone|label|copy)", re.I),
    "h3": re.compile(r"(취소|닫기|뒤로|이전|되돌리기|다크\s*패턴|인터럽트|바텀\s*시트|모달|팝업|거절|탈퇴|유저\s*피해|modal|dialog|cancel|back|dismiss|sheet)", re.I),
    "h4": re.compile(r"(일관성|표준|버튼\s*위계|색상\s*역할|컨테이너|통일|브랜드|헤더|푸터|hierarchy|primary|secondary|consistency)", re.I),
    "h5_9": re.compile(r"(오류|에러|복구|유효성|검증|초점|포커스|인라인|필수|확인|경고|예방|error|validation|alert|confirm|focus|inline)", re.I),
    "h6": re.compile(r"(플레이스홀더|placeholder|아이콘|기억|인식|시각|대비|명도|타이포|글자\s*크기|가독성|레이아웃|간격|여백|터치|contrast|typography|icon|spacing|size)", re.I),
    "h7_10": re.compile(r"(건너뛰기|간편\s*로그인|소셜|도움|툴팁|코치마크|FAQ|안내|빠른|단축|검색|필터|skip|help|tooltip|search|shortcut)", re.I),
    "h8": re.compile(r"(간결|단순|과밀|최소화|입력\s*폼|신청서|단계\s*분리|점진적|항목\s*수|복잡|불필요|form|input|simplicity|concise|progressive)", re.I),
}

DROP_RULES: dict[str, re.Pattern[str]] = {
    "UNCLEAR_PURPOSE": re.compile(r"(목적|첫\s*화면|헤더|타이틀|라이팅|CTA|행동\s*유도|안내|스플래시|온보딩)", re.I),
    "TOO_MANY_STEPS": re.compile(r"(신청서|입력\s*폼|단계\s*표시|단계\s*분리|건너뛰기|간결|필수\s*입력|텍스트\s*입력|셀렉트|폼|form|input|step)", re.I),
    "PRIVACY": re.compile(r"(개인\s*식별|개인정보|동의|약관|인증|로그인|비밀번호|민감|보안|체크박스|privacy|consent|auth)", re.I),
    "TRUST": re.compile(r"(신뢰|다크\s*패턴|광고|결제|유저\s*피해|오류|명확|안내|확인|정책)", re.I),
    "PRICE": re.compile(r"(결제|인앱\s*결제|토스페이|요금|가격|환불|유료)", re.I),
    "FEATURE_MISSING": re.compile(r"(검색|필터|정렬|도움|목록\s*탐색|탭|메뉴|search|filter)", re.I),
    "SWITCHING_COST": re.compile(r"(로그인|간편|연동|마이그레이션|불러오기)", re.I),
    "NAVIGATION_LOST": re.compile(r"(탐색|메뉴|내비게이션|브레드크럼|탭|링크|버튼|모달|페이지네이션|뒤로|navigation|tab|menu|button|link)", re.I),
}

UI_SIGNAL_RE = re.compile(
    r"(색상|명도\s*대비|4\.5|타이포|글자|크기|px|mm|간격|여백|레이아웃|아이콘|엘리베이션|고대비|버튼|위계|Primary|Solid|Outlined|체크박스|라디오|인풋|컨테이너|해상도|Safe\s*Area)",
    re.I,
)
UX_SIGNAL_RE = re.compile(
    r"(단계|흐름|패턴|오류|포커스|라이팅|문구|해요체|다크\s*패턴|동의|건너뛰기|로그인|신청|검색|피드백|안내|확인)",
    re.I,
)


def classify_tags(title: str, text: str) -> tuple[list[str], list[str], str]:
    blob = f"{title}\n{text}"
    h_tags = [k for k, pat in HEURISTIC_RULES.items() if pat.search(blob)]
    if not h_tags:
        h_tags = ["h4", "h8"]
    d_tags = [k for k, pat in DROP_RULES.items() if pat.search(blob)]
    if not d_tags:
        d_tags = ["NAVIGATION_LOST", "UNCLEAR_PURPOSE"]
    has_ui = bool(UI_SIGNAL_RE.search(blob))
    has_ux = bool(UX_SIGNAL_RE.search(blob))
    domain = "UI·UX" if (has_ui and has_ux) else ("UI" if has_ui else "UX")
    return h_tags, d_tags, domain


def clean_code_blocks(md: str) -> str:
    # 긴 JSX/TSX/CSS 코드 블록은 처방 문장 검색에 노이즈가 되므로 제거하되 짧은 예시 문구는 유지
    md = re.sub(r"```[a-zA-Z]*\n.*?```", "", md, flags=re.S)
    md = re.sub(r"<ComponentExample[^>]*/>", "", md)
    md = re.sub(r"^import\s+.*$", "", md, flags=re.M)
    md = re.sub(r"\n{3,}", "\n\n", md)
    return md.strip()


def split_md_sections(md: str, min_len: int = 110, max_len: int = 1100) -> list[tuple[str, str]]:
    cleaned = clean_code_blocks(md)
    if not cleaned:
        return []
    parts = re.split(r"\n(?=#{1,3}\s+)", cleaned)
    chunks: list[tuple[str, str]] = []
    buf_title = ""
    buf_lines: list[str] = []

    def flush() -> None:
        nonlocal buf_title, buf_lines
        body = "\n".join(buf_lines).strip()
        if len(body) >= min_len:
            if len(body) <= max_len:
                chunks.append((buf_title, body))
            else:
                # 문단 단위로 분할
                paras = body.split("\n\n")
                cur = ""
                for p in paras:
                    if len(cur) + len(p) + 2 <= max_len:
                        cur = f"{cur}\n\n{p}".strip() if cur else p
                    else:
                        if len(cur) >= min_len:
                            chunks.append((buf_title, cur))
                        cur = p
                if len(cur) >= min_len:
                    chunks.append((buf_title, cur))
        buf_lines = []

    for part in parts:
        lines = part.strip().splitlines()
        if not lines:
            continue
        first = lines[0].strip()
        if first.startswith("#"):
            flush()
            buf_title = first.lstrip("#").strip()
            buf_lines = lines[1:]
        else:
            buf_lines.extend(lines)
    flush()
    return chunks


def parse_krds_pdf() -> list[dict]:
    if not PDF_PATH.is_file():
        raise FileNotFoundError(f"KRDS PDF 파일을 찾을 수 없습니다: {PDF_PATH}")
    doc = pymupdf.open(str(PDF_PATH))
    chunks: list[dict] = []

    # p.49(디자인 원칙) ~ p.1142(서비스 패턴 신청 완료) 스캔
    cur_breadcrumb = ""
    cur_title = ""
    cur_page = 49
    cur_lines: list[str] = []

    rule_head_re = re.compile(r"^(0[1-9]|[12][0-9])\s+([가-힣A-Za-z].{4,80})$")
    sec_head_re = re.compile(r"^(사용성 가이드라인|접근성 가이드라인|플랫폼 고려 사항|구조|유형|원칙|색상 대비|명도 대비|크기 및 간격)$")
    noise_line_re = re.compile(r"^([0-9]+(-[a-z])?|디지털 정부서비스 UI/UX 가이드라인\s*\|?)$")

    def flush_krds() -> None:
        nonlocal cur_lines
        body = "\n".join(cur_lines).strip()
        body = re.sub(r"\n{3,}", "\n\n", body)
        cur_lines = []
        if len(body) < 95:
            return
        # 다이어그램 숫자 나열만 있는 페이지 조각 제외
        korean_chars = len(re.findall(r"[가-힣]", body))
        if korean_chars < 45:
            return
        full_title = f"{cur_breadcrumb} — {cur_title}".strip(" —")
        if len(body) > 1050:
            body = body[:1050].rsplit(" ", 1)[0] + "…"
        h_tags, d_tags, domain = classify_tags(full_title, body)
        chunks.append({
            "source": "krds",
            "authority": "행정안전부 KRDS (디지털 정부서비스 UI/UX 가이드라인 2025.08)",
            "title": full_title,
            "citation": f"디지털 정부서비스 UI/UX 가이드라인(2025.08) · {cur_breadcrumb} (p.{cur_page})",
            "url": "https://www.krds.go.kr",
            "page": cur_page,
            "domain": domain,
            "heuristics": h_tags,
            "drop_reasons": d_tags,
            "content": body,
        })

    for idx in range(48, min(1143, len(doc))):
        raw_lines = [ln.strip() for ln in doc[idx].get_text("text").splitlines() if ln.strip()]
        if not raw_lines:
            continue
        # 상단 헤더에서 브레드크럼과 인쇄 쪽수 추출
        breadcrumb = cur_breadcrumb
        printed_page = idx + 1
        body_start = 0
        for i, ln in enumerate(raw_lines[:5]):
            if " / " in ln and "디지털 정부서비스" not in ln:
                breadcrumb = re.sub(r"\s+/\s+", " > ", ln)
                body_start = max(body_start, i + 1)
            elif re.fullmatch(r"\d{2,4}", ln):
                printed_page = int(ln)
                body_start = max(body_start, i + 1)
            elif "디지털 정부서비스 UI/UX 가이드라인" in ln:
                body_start = max(body_start, i + 1)

        if any(skip in breadcrumb for skip in KRDS_SKIP_BREADCRUMB):
            continue

        if breadcrumb != cur_breadcrumb:
            flush_krds()
            cur_breadcrumb = breadcrumb
            cur_title = "핵심 가이드"
            cur_page = printed_page

        for ln in raw_lines[body_start:]:
            if noise_line_re.match(ln):
                continue
            m_rule = rule_head_re.match(ln)
            if m_rule:
                flush_krds()
                cur_title = f"지침 {m_rule.group(1)}: {m_rule.group(2)}"
                cur_page = printed_page
                cur_lines.append(ln)
                continue
            if sec_head_re.match(ln):
                flush_krds()
                cur_title = ln
                cur_page = printed_page
                continue
            cur_lines.append(ln)
            if sum(len(x) for x in cur_lines) > 950:
                flush_krds()
                cur_page = printed_page

    flush_krds()
    print(f"[KRDS PDF] 정제 완료: {len(chunks)}개 처방 규칙 청크 추출")
    return chunks


def parse_online_collections() -> list[dict]:
    chunks: list[dict] = []

    # 1) Toss
    toss_docs = json.loads((RAW_DIR / "toss" / "_collected.json").read_text(encoding="utf-8"))
    toss_cnt = 0
    for doc in toss_docs:
        if TOSS_SKIP_URL.search(doc["raw_url"]):
            continue
        for sec_title, body in split_md_sections(doc["text"]):
            # 순수 SDK 함수 시그니처만 있는 섹션 제외
            if len(re.findall(r"[가-힣]", body)) < 40:
                continue
            title = f"{doc['title']} — {sec_title}" if sec_title and sec_title != doc["title"] else doc["title"]
            h_tags, d_tags, domain = classify_tags(title, body)
            chunks.append({
                "source": "toss",
                "authority": doc["authority"],
                "title": title,
                "citation": f"{doc['authority']} · {title}",
                "url": doc["url"],
                "page": None,
                "domain": domain,
                "heuristics": h_tags,
                "drop_reasons": d_tags,
                "content": body,
            })
            toss_cnt += 1
    print(f"[Toss] 정제 완료: {toss_cnt}개 처방 규칙 청크")

    # 2) Daangn SEED
    daangn_docs = json.loads((RAW_DIR / "daangn" / "_collected.json").read_text(encoding="utf-8"))
    daangn_cnt = 0
    for doc in daangn_docs:
        if DAANGN_SKIP_URL.search(doc["raw_url"]):
            continue
        for sec_title, body in split_md_sections(doc["text"]):
            if sec_title.lower() in ("props", "api", "installation", "imports"):
                continue
            if len(re.findall(r"[가-힣]", body)) < 35:
                continue
            title = f"{doc['title']} — {sec_title}" if sec_title and sec_title != doc["title"] else doc["title"]
            h_tags, d_tags, domain = classify_tags(title, body)
            chunks.append({
                "source": "daangn_seed",
                "authority": "당근 SEED 디자인 시스템",
                "title": title,
                "citation": f"당근 SEED 디자인 시스템 · {title}",
                "url": doc["url"],
                "page": None,
                "domain": domain,
                "heuristics": h_tags,
                "drop_reasons": d_tags,
                "content": body,
            })
            daangn_cnt += 1
    print(f"[Daangn SEED] 정제 완료: {daangn_cnt}개 처방 규칙 청크")

    # 3) LINE LDS
    line_docs = json.loads((RAW_DIR / "line" / "_collected.json").read_text(encoding="utf-8"))
    line_cnt = 0
    for doc in line_docs:
        for sec_title, body in split_md_sections(doc["text"], min_len=95):
            title = f"{doc['title']} ({doc['section']}) — {sec_title}" if sec_title and sec_title != doc["title"] else f"{doc['title']} ({doc['section']})"
            h_tags, d_tags, domain = classify_tags(title, body)
            chunks.append({
                "source": "line_lds",
                "authority": "라인 디자인 시스템 (LINE Design System)",
                "title": title,
                "citation": f"라인 디자인 시스템 (LDS) · {doc['title']}" + (f" > {sec_title}" if sec_title else ""),
                "url": doc["url"],
                "page": None,
                "domain": domain,
                "heuristics": h_tags,
                "drop_reasons": d_tags,
                "content": body,
            })
            line_cnt += 1
    print(f"[LINE LDS] 정제 완료: {line_cnt}개 처방 규칙 청크")
    return chunks


def main() -> None:
    krds_chunks = parse_krds_pdf()
    online_chunks = parse_online_collections()
    all_chunks = krds_chunks + online_chunks

    # 고유 ID 부여
    counters: dict[str, int] = {}
    prefix_map = {"krds": "KRDS", "toss": "TOSS", "daangn_seed": "SEED", "line_lds": "LINE"}
    for item in all_chunks:
        src = item["source"]
        counters[src] = counters.get(src, 0) + 1
        item["id"] = f"{prefix_map[src]}-{counters[src]:04d}"

    BACKEND_DATA_DIR.mkdir(parents=True, exist_ok=True)
    corpus_payload = {
        "version": "2026-12-14.v1",
        "sources": {
            "krds": {"name": "행정안전부 디지털 정부서비스 UI/UX 가이드라인 (2025.08)", "chunks": counters.get("krds", 0)},
            "toss": {"name": "토스 Apps in Toss UI/UX 가이드 · TDS · UX 라이팅", "chunks": counters.get("toss", 0)},
            "daangn_seed": {"name": "당근 SEED Design System (Foundations · Components · Patterns)", "chunks": counters.get("daangn_seed", 0)},
            "line_lds": {"name": "라인 디자인 시스템 (LINE Design System LDSM · LDSG)", "chunks": counters.get("line_lds", 0)},
        },
        "total_chunks": len(all_chunks),
        "chunks": all_chunks,
    }
    out_file = BACKEND_DATA_DIR / "uiux_rag_corpus.json"
    out_file.write_text(json.dumps(corpus_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    summary_only = {k: v for k, v in corpus_payload.items() if k != "chunks"}
    (Path(__file__).resolve().parent / "corpus_summary.json").write_text(
        json.dumps(summary_only, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("=== 통합 4대 표준 RAG 코퍼스 구축 완료 ===")
    print(json.dumps(summary_only, ensure_ascii=False, indent=2))
    print(f"저장 위치: {out_file} ({out_file.stat().st_size / 1024 / 1024:.2f} MB)")


if __name__ == "__main__":
    main()
