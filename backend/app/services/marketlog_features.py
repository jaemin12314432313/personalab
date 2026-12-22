"""마켓로그 판매자 화면의 동명 버튼을 구분하고 실제로 관찰한 진입점을 보완한다."""

import re
from collections import defaultdict
from urllib.parse import parse_qs, urlsplit

from app.core import config as c
from app.services import feature_plan


def seller(source):
    if source.get("kind") != "web":
        return False
    title = (source.get("title") or "").lower()
    query = parse_qs(urlsplit(source.get("url", "")).query)
    return bool(re.search(r"\bmarketlog\b|마켓로그", title)) and (
        "merchant" in query.get("role", [])
        or "사장님 등록 상품" in (source.get("observed_screen") or {}).get("description", "")
    )


async def wait_for_menu(page, *, account=False, home=False):
    """세션 복원 중의 빈 화면과 메뉴가 바뀌는 중간 프레임은 제외한다."""
    await page.wait_for_function(
        r"""({account, home, delay}) => {
            const body = document.body;
            if (!body || body.innerText.includes('마켓로그를 불러오는 중')) return false;
            const labels = [...body.querySelectorAll('button,input,[role=button]')]
                .filter(el=>el.getClientRects().length &&
                    getComputedStyle(el).visibility!=='hidden')
                .map(el=>el.innerText || el.getAttribute('aria-label') || el.type);
            if (!labels.length) return false;
            const myMenu = /계정\s*정보|점포\s*(상세\s*)?정보|로그아웃/;
            if (account && !labels.some(t=>myMenu.test(t))) return false;
            if (home && !labels.some(t=>/내\s*정보/.test(t))) return false;
            const key = JSON.stringify(labels);
            const now = performance.now();
            if (window.__plSellerMenu?.key !== key) window.__plSellerMenu = {key, since:now};
            return now - window.__plSellerMenu.since >= delay;
        }""",
        arg={"account": account, "home": home, "delay": c.SELLER_STABLE_MS},
        timeout=c.BROWSER_PREVIEW_READY_MS,
    )


async def empty_notifications(page, path):
    # 알림창이 열린 뒤 뒤늦게 로드되는 상품 버튼은 창 뒤에 있어 누를 수 없다.
    if path != ["아이콘 버튼"]:
        return False
    heading = page.locator("h3", has_text="실시간 전통시장 알림")
    panel = heading.locator("../..").filter(has_text="아직 새로운 알림이 없습니다.")
    return await panel.first.is_visible()


def important(label):
    return bool(
        re.search(
            r"^내정보$|계정정보수정|점포(?:상세)?정보수정|상품상세$|^수정하기$|^삭제$|"
            r"등록상품|레시피추천|재료위치|지도수정|주요품목|영업시간|다시스캔|^가게정보$",
            feature_plan.simple(label),
        )
    )


def option(path, label):
    # 개별 값은 관찰 기록에 남긴다. 값마다 같은 양식을 다시 열 필요는 없다.
    return bool(
        path
        and (
            label.startswith("#")
            or re.match(r"추천\s*\d+\s", label)
            or any("주요품목" in feature_plan.simple(p) for p in path)
            and not important(label)
        )
    )


def area(page):
    """가장 가까운 화면을 사용한다. 예를 들어 지도에서 '내 정보'로 이동하면 계정 영역이다."""
    for step in reversed(page.get("path") or [page.get("label", "")]):
        key = feature_plan.simple(step)
        if "신규상품등록" in key or "새상품등록" in key:
            return "상품 등록"
        if "점포" in key and "정보" in key:
            return "점포 정보"
        if "계정정보" in key or key == "내정보":
            return "계정"
        if "레시피" in key or "재료위치" in key:
            return "레시피"
        if "상품상세" in key or key == "가게정보":
            return "상품 상세"
        if key == "수정하기" or "상품정보수정" in key:
            return "상품 수정"
    query = parse_qs(urlsplit(page.get("url", "")).query)
    if "register" in query.get("view", []) or (
        "merchant" in query.get("role", [])
        and not query.get("view")
        and (not page.get("path") or len(page["path"]) == 1)
    ):
        return "상품 등록"
    return ""


INSTRUCTION = """
마켓로그 판매자 화면이다. 화면별 관찰 번호는 각 메뉴가 속한 영역을 뜻한다.
분류는 상품, 점포, 계정, 레시피를 우선한다. 사진과 스캔은 상품에 포함한다.
신규 상품 등록, 기존 상품 수정, 등록 상품 상세 확인을 구분한다.
계정·점포 저장을 상품 저장으로 해석하지 않는다. 주요 품목은 점포의 판매 품목이다.
상품 홍보 문구 추천과 레시피 추천, 점포 위치 설정과 재료 위치 조회를 각각 구분한다.
내 정보 보기와 계정 수정, 상품 목록과 상세 보기를 각각 구분한다.
기존 상품의 태그와 추천 홍보 문구는 상품 정보 수정의 세부 항목으로 묶는다.
품목 선택지는 하나로 묶는다.
확인된 진입점만 쓰고 저장, 스캔, 지도 표시의 성공을 추정하지 않는다.
"""


def model_rows(rows, site):
    """모델 입력만 압축한다. 화면 대조에는 전체 경로를 사용한다."""
    pages = {p["url"]: p for p in site["pages"] if p.get("image")}
    unique = {}
    for text, url, kind in sorted(
        rows, key=lambda r: (r[2] != "screen", not important(r[0]), r[0], r[1] or "")
    ):
        if url not in pages or re.fullmatch(r"[a-z_]+|아이콘 버튼( \(\d+\))?", text):
            continue
        scope = area(pages[url])
        if text.startswith("#") or re.match(r"추천\s*\d+\s", text):
            continue
        if option(pages[url].get("path", []), text):
            continue
        unique.setdefault((scope, feature_plan.simple(text)), (text, url, kind))
    return list(unique.values())[: c.FEATURE_REVIEW_MAX_LABELS]


def contexts(rows, site):
    pages = {p["url"]: p for p in site["pages"] if p.get("image")}
    groups = defaultdict(list)
    for i, (_, url, _) in enumerate(rows):
        scope = area(pages.get(url, {}))
        if scope:
            groups[scope].append(i)
    return dict(groups)


# 관찰된 문구가 있어야만 보완한다. 캡처 순서, 상품명, 계정 ID에 의존하지 않는다.
# 분류, 표시 이름, 설명, 관찰 문구, 영역, 기존 제안과 합칠 이름, 아래쪽 캡처 우선 여부
RULES = (
    (
        "상품",
        "사진으로 상품 등록",
        "사진을 스캔하고 상품명과 판매 가격을 입력해요.",
        "ai스캔실행.*(?:등록|촬영)|사진으로상품등록",
        "상품 등록",
        "상품등록|신규상품|새상품",
        False,
    ),
    (
        "상품",
        "등록 상품 목록 확인",
        "등록한 상품 목록을 펼치거나 접어요.",
        "^사장님등록상품.*미리보기",
        "상품 등록",
        "등록상품목록|상품목록|상품미리보기",
        False,
    ),
    (
        "상품",
        "등록 상품 상세 확인",
        "등록된 상품의 사진과 판매 가격을 살펴봐요.",
        "상품상세$",
        "상품 상세",
        "상품상세|등록상품확인",
        False,
    ),
    (
        "상품",
        "상품 정보 수정",
        "기존 상품의 사진과 판매 정보를 수정해요.",
        "^수정하기$|^상품정보수정$",
        "상품 수정",
        "상품.*(?:수정|편집)",
        False,
    ),
    (
        "상품",
        "상품 삭제",
        "등록 상품의 삭제 여부를 확인해요.",
        "^삭제$|^상품삭제$",
        "상품 등록",
        "상품삭제|등록상품삭제",
        False,
    ),
    (
        "상품",
        "상품 사진 다시 스캔",
        "카메라와 사진 불러오기 메뉴를 열어요.",
        "ai다시스캔|재스캔",
        "상품 수정",
        "스캔|사진관리|사진불러오기|사진첨부",
        False,
    ),
    (
        "상품",
        "상품 사진 삭제",
        "기존 상품에서 사진을 지우는 메뉴를 확인해요.",
        "^사진삭제$",
        "상품 수정",
        "사진삭제|이미지삭제",
        False,
    ),
    (
        "상품",
        "상품 태그 관리",
        "상품에 붙일 태그를 확인하고 선택해요.",
        "^#.+",
        "상품 수정",
        "태그|해시태그",
        True,
    ),
    (
        "상품",
        "상품 홍보 문구 선택",
        "추천된 홍보 문구를 살펴보고 선택해요.",
        "^추천[0-9]",
        "상품 수정",
        "홍보|상품설명|문구추천",
        True,
    ),
    (
        "점포",
        "가게 정보 확인",
        "상품 상세에서 판매하는 가게의 정보를 살펴봐요.",
        "^가게정보$",
        "상품 상세",
        "가게정보|점포정보확인",
        False,
    ),
    (
        "점포",
        "점포 상세 정보 수정",
        "점포의 연락처와 소개를 수정해요.",
        "^점포(?:상세)?정보수정",
        "점포 정보",
        "점포.*정보수정|점포관리",
        False,
    ),
    (
        "점포",
        "점포 위치 등록",
        "주소 검색과 위치 선택 화면을 열어요.",
        "지도수정|점포위치등록",
        "점포 정보",
        "(점포|가게|매장)위치|지도수정",
        False,
    ),
    (
        "점포",
        "영업시간 설정",
        "영업 시작·종료 시간과 정기 휴무일을 설정해요.",
        "^영업시간",
        "점포 정보",
        "영업시간|휴무일",
        True,
    ),
    (
        "점포",
        "주요 판매 품목 선택",
        "점포에서 판매하는 품목을 선택해요.",
        "^주요품목",
        "점포 정보",
        "품목|상품분류|상품카테고리",
        True,
    ),
    (
        "계정",
        "내 정보 관리",
        "계정과 점포 설정 메뉴를 한곳에서 확인해요.",
        "^내정보$",
        "계정",
        "내정보|마이페이지",
        False,
    ),
    (
        "계정",
        "로그아웃",
        "현재 계정에서 로그아웃하는 버튼을 확인해요.",
        "^로그아웃$",
        "계정",
        "로그아웃",
        False,
    ),
    (
        "계정",
        "계정 정보 수정",
        "이름과 연락처, 비밀번호를 변경해요.",
        "^계정정보수정",
        "계정",
        "계정.*(?:수정|변경)|비밀번호변경",
        False,
    ),
    (
        "레시피",
        "레시피 추천 확인",
        "상품에 맞는 레시피와 재료 목록을 살펴봐요.",
        "^레시피추천",
        "레시피",
        "레시피추천|추천레시피",
        False,
    ),
    (
        "레시피",
        "재료 위치 확인",
        "레시피에서 재료 위치 지도 화면을 열어요.",
        "재료위치",
        "레시피",
        "재료.*(?:위치|지도)",
        False,
    ),
)


def wrong_target(name, label, page):
    """다른 설정 폼의 저장이나 변경을 상품 조작으로 채택하지 않는다."""
    name = feature_plan.simple(name)
    label = feature_plan.simple(label)
    if "상품" in name and area(page) in {"계정", "점포 정보"}:
        return True
    if re.search("상품.*(?:저장|등록|분류)", name):
        return not re.search("상품.*(?:등록|저장|분류)|ai스캔실행", label)
    return False


def reconcile(source, rows, site, items, engine):
    """모델이 서로 다른 화면의 근거를 섞었으면 원래 화면에서 다시 연결한다."""
    pages = {p["url"]: p for p in site["pages"] if p.get("image")}
    candidates = [
        (feature_plan.simple(label), area(pages[url]), label, url, kind)
        for label, url, kind in rows
        if url in pages
    ]
    home = pages.get(source.get("url"))
    home_text = (source.get("observed_screen") or {}).get("description", "")
    has_list = home and (
        "사장님 등록 상품" in home_text
        or any("사장님등록상품" in feature_plan.simple(t) for t in home.get("feature_controls", []))
    )
    result = []
    used = set()
    covered = set()
    for category, name, description, pattern, scope, aliases, lower in RULES:
        hits = [row for row in candidates if row[1] == scope and re.search(pattern, row[0])]
        if name == "등록 상품 목록 확인" and has_list:
            hits.extend(
                row
                for row in candidates
                if row[3] == home["url"] and row[0].startswith("사장님등록상품")
            )
        if name == "상품 삭제":
            hits = [
                row
                for row in hits
                if row[4] == "screen" and pages[row[3]].get("outcome") in ("confirmation", "dialog")
            ]
        if name == "상품 사진 삭제":
            # 삭제 후에는 사진과 버튼이 모두 사라져서 클릭 직전의 편집 화면을 보여준다.
            hits = [row for row in hits if row[4] == "control"] or hits
        if name == "내 정보 관리":
            hits = [row for row in hits if row[4] == "screen"]
        if not hits:
            continue
        covered.update(row[0] for row in hits)
        if name in {"상품 태그 관리", "상품 홍보 문구 선택"}:
            edit = next((entry for entry in result if entry["name"] == "상품 정보 수정"), None)
            if edit:
                used.add(aliases)
                edit.setdefault("fields", []).append("태그" if "태그" in name else "홍보 문구")
                lower_url = edit["url"] + "#scroll-1"
                if lower_url in pages and any(hit[3] == edit["url"] for hit in hits):
                    edit["url"] = lower_url
                fields = "·".join(edit["fields"])
                edit["description"] = f"기존 상품의 사진, 판매 정보와 {fields}를 수정해요."
                continue
        _, _, label, url, kind = min(
            hits, key=lambda row: (row[4] != "screen", len(pages[row[3]].get("path", [])), row[3])
        )
        if name == "등록 상품 목록 확인" and has_list:
            # 목록을 누른 뒤의 캡처에는 목록이 접혀 있을 수 있다.
            url = home["url"]
        if lower and url + "#scroll-1" in pages:
            url += "#scroll-1"
        if "지도를 불러오지 못" in label:
            description = "위치 등록 창에 지도 로딩 오류가 표시됐어요."
        used.add(aliases)
        # 화면명과 기능명이 다를 때는 기존 '관련 화면' 판정을 유지한다.
        status = kind if feature_plan.simple(name) == feature_plan.simple(label) else "related"
        # 같은 화면의 같은 메뉴에서 나온 설명만 사용한다.
        linked = next(
            (
                item
                for item in items
                if engine == "ai"
                and not item.get("added")
                and item.get("description")
                and feature_plan.simple(item["name"]) == feature_plan.simple(name)
                and any(item.get("url") == hit[3] and item.get("label") == hit[2] for hit in hits)
            ),
            None,
        )
        if linked and "지도를 불러오지 못" not in label:
            description = linked["description"]
        result.append(
            {
                **feature_plan.describe(name),
                "name": name,
                "description": description,
                "category": category,
                "label": label,
                "url": url,
                "added": False,
                "condition": "",
                "status": status,
                "origin": "ai" if linked else "screen_rule",
            }
        )

    matched = bool(result)
    for item in items:
        name = feature_plan.simple(item["name"])
        if item.get("added"):
            result.append(item)
            continue
        if any(re.search(pattern, name) for pattern in used):
            continue
        if item.get("url") not in pages:
            continue
        # 일반 '저장하기'에는 대상이 없다. 다른 폼의 저장을 상품 등록으로 승격하지 않는다.
        label = feature_plan.simple(item["label"])
        if wrong_target(name, label, pages[item["url"]]):
            continue
        if matched and (engine != "ai" or label in covered):
            continue
        # 새 기능에는 별도의 조작 근거가 필요하다. 저장, 태그 값, 아이콘 등은 독립 기능이 아니다.
        if matched and (
            not label
            or re.fullmatch(r"[a-z]+|저장하기|저장완료|변경|변경완료|새로고침|아이콘버튼", label)
            or not related_action(name, label)
        ):
            continue
        if "레시피" in name or "재료" in name:
            category = "레시피"
        elif re.search("점포|가게|매장|영업시간|품목", name):
            category = "점포"
        elif re.search("내정보|계정|로그아웃|회원", name):
            category = "계정"
        elif re.search("상품|사진|스캔|태그", name):
            category = "상품"
        else:
            category = item["category"]
        result.append({**item, "category": category})
    return result


def related_action(name, label):
    key = re.sub(r"(하기|확인|보기|조회)$", "", label)
    return len(key) >= 2 and key in name
