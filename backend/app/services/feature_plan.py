"""선택한 기능의 수행 증거를 세션별로 기록한다. 판정에는 행동 이유나 모델 추측을 쓰지 않는다."""

import re

from app.core import config as c


def simple(text):
    return re.sub(r"[\s·_-]|\(\d+\)", "", text or "").lower()


# 순서가 아니라 기능별로 필요한 결과를 정의한다. 선행 조건은 경로 강제가 아니다.
SPECS = {
    "signup": ("계정", "가입 완료 안내", ""),
    "location": ("점포 관리", "지정 시장과 위치 저장 확인", "점포 선택"),
    "shop": ("점포 관리", "점포 정보 저장 결과 확인", ""),
    "photo": ("상품 관리", "사진 첨부 후 상품 저장 확인", ""),
    "product": ("상품 관리", "새 상품 저장 확인", ""),
    "detail": ("상품 관리", "방금 등록한 상품의 상세 화면 확인", "상품 등록"),
    "upload": ("파일 관리", "사진 첨부 상태 확인", ""),
    "login": ("계정", "로그인 후 계정 메뉴 확인", ""),
    "other": ("기타 기능", "관련 조작 후 결과 화면 또는 완료 안내 확인", ""),
}


def kind(name):
    key = simple(name)
    if "회원가입" in key or key.endswith("계정생성"):
        return "signup"
    if re.search(r"점포|매장|가게", key):
        if re.search(r"위치(?:등록|설정|저장)", key):
            return "location"
        if re.search(r"(?:상세)?정보(?:수정|변경|저장)", key):
            return "shop"
    if re.search(
        r"등록(?:된|한)?상품(?:상세)?(?:확인|조회|보기)$|상품등록(?:후|결과)(?:상세)?확인$", key
    ):
        return "detail"
    if re.search(r"상품(?:사진)?(?:등록|추가|저장)(?:하기|완료)?$", key):
        return "photo" if "사진" in key else "product"
    if re.search(r"사진(?:첨부|추가|불러오기|업로드)$", key):
        return "upload"
    if key.endswith("로그인"):
        return "login"
    return "other"


VIEW_PROOFS = {
    "가게정보확인": ("점포 관리", "가게 정보에서 상호명과 영업시간 표시"),
    "레시피추천확인": ("레시피", "추천 레시피와 재료 목록 표시"),
    "재료위치확인": ("레시피", "재료 위치 선택 후 출발점이 표시된 지도 확인"),
}


def describe(name):
    if simple(name) in VIEW_PROOFS:
        category, proof = VIEW_PROOFS[simple(name)]
        return {"category": category, "success": proof, "requires": ""}
    if simple(name) == "영업시간설정":
        return {
            "category": "점포 관리",
            "success": "시작·종료 시간 입력 후 점포 정보 저장",
            "requires": "",
        }
    if simple(name) == "등록상품목록확인":
        return {
            "category": "상품 관리",
            "success": "등록 상품 목록에서 개별 상품 선택",
            "requires": "",
        }
    category, success, requires = SPECS[kind(name)]
    if category == "기타 기능":
        if re.search("조회|보기|목록|상세|확인$", name):
            category, success = "정보 확인", "조작 후 같은 이름의 결과 화면 확인"
        elif re.search("수정|변경|저장|등록|추가", name):
            category, success = "정보 관리", "조작 후 해당 기능의 완료 안내 확인"
        elif re.search("찾기|검색", name):
            category = "검색"
    return {"category": category, "success": success, "requires": requires}


def selected(source, scope):
    review = (source.get("site_map") or {}).get("feature_review") or {}
    chosen = review.get("selected", [])
    # 사용자가 기능 확인과 별개로 직접 쓴 중점 관찰 항목은 유지한다.
    manual = [n for n in scope.get("priorities") or [] if n not in review.get("inserted", [])]
    return list(dict.fromkeys([*chosen, *manual]))[: c.SITE_SCAN_MAX_PRIORITIES]


def task_sections(source, scope):
    """저장된 기존 회차와 새 회차에서 같은 범위 표현을 사용한다."""
    review = (source.get("site_map") or {}).get("feature_review") or {}
    automatic = set(review.get("inserted") or []) & set(review.get("selected") or [])
    names = scope.get("priorities") or []
    if not names:
        return "", ""
    conditions = {
        item["name"]: item["condition"]
        for item in review.get("items", [])
        if item.get("condition") and item["name"] in review.get("selected", [])
    }

    def labels(items):
        return "; ".join(
            f"{name} (진입 조건: {conditions[name]})" if name in conditions else name
            for name in items
        )

    prefix = " 우선 확인할 항목: "
    previous = prefix + labels(names)
    if not automatic.intersection(names):
        return previous, previous
    manual = [name for name in names if name not in automatic]
    replacement = prefix + labels(manual) if manual else ""
    replacement += " 참여자 전체의 관찰 범위(개인별 필수 과제 아님): " + labels(
        name for name in names if name in automatic
    )
    return previous, replacement + "."


def observation_scope(source, scope, task):
    """이전 회차에서 자동 생성한 부분만 바꾸고 직접 쓴 관찰 항목은 유지한다."""
    previous, current = task_sections(source, scope)
    if previous == current or current in task:
        return task
    return task.replace(previous, current, 1)


class Visit:
    def __init__(self, source, scope):
        self.names = selected(source, scope)
        review = (source.get("site_map") or {}).get("feature_review") or {}
        self.shared = set(review.get("selected") or []) & set(review.get("inserted") or [])
        self.aliases = {
            i["name"]: simple(i.get("label")) for i in review.get("items", []) if i.get("name")
        }
        self.states = {}
        self.last_messages = set()
        self.signup = False
        self.account = False
        self.shop = False
        self.saved_shop = False
        self.report_states = {}
        self.hours_fields = set()
        self.list_entries = set()

    def observe(self, screen, messages, history, checks, turn):
        if not self.names:
            return {}
        prior = history[-1] if history else {}
        click = prior.get("action") == "click"
        target = simple(prior.get("target"))
        actions = (
            {simple(t) for t in (prior.get("target") or "").splitlines()}
            if prior.get("action") in {"click", "fill", "drag", "long_press"}
            else set()
        )
        controls = {
            simple(t)
            for el in screen.get("elements", [])
            if el.get("in_view", True) and el.get("kind") != "select"
            for t in (el.get("text") or "").splitlines()
        }
        current = {simple(t) for t in messages if t}
        fresh = current - self.last_messages
        self.last_messages = current
        changed = prior.get("screen_id") != screen.get("id") and bool(history)
        self.signup |= click and "회원가입" in target
        self.account |= click and target.endswith("로그인")
        self.shop |= click and bool(re.search(r"(점포|매장|가게)(상세)?정보(수정|변경)", target))
        alerts = {simple(t) for t in prior.get("browser_alerts", [])}
        evidence = fresh | alerts
        if self.shop and click and re.search("저장|수정완료", target):
            self.saved_shop |= any(
                re.search(
                    r"(점포|가게|매장)(상세)?정보.{0,8}(수정되었|저장되었|저장완료|수정완료)", m
                )
                for m in evidence
            )
        known = {
            "signup": self.signup
            and any(
                re.search(r"가입(이)?(정상적으로|정상)?(완료되었|완료됐|성공)", m) for m in evidence
            ),
            "login": self.account and changed and "로그아웃" in controls,
            "location": checks.get("지정 시장 일치"),
            "shop": self.saved_shop,
            "photo": checks.get("상품 저장") and checks.get("사진 첨부"),
            "product": checks.get("상품 저장"),
            "upload": checks.get("사진 첨부") or prior.get("test_photo_attached"),
            "detail": checks.get("등록한 상품 상세 확인"),
        }
        markers = {
            "signup": "회원가입",
            "login": "로그인",
            "location": "지도에서점포위치등록하기",
            "shop": "점포상세정보수정",
            "photo": "사진불러오기",
            "product": "상품등록완료",
            "detail": "상품상세",
            "upload": "사진불러오기",
        }
        for name in self.names:
            state = self.states.get(name, {})
            if state.get("state") == "confirmed":
                continue
            k = kind(name)
            keys = {simple(name), self.aliases.get(name), markers.get(k)} - {None, ""}
            if controls & keys and not state:
                state = {"state": "seen", "turn": turn}
            if actions & keys or (k in {"photo", "product"} and click and "상품등록완료" in target):
                state = {"state": "attempted", "turn": max(1, turn - 1)}
            if known.get(k):
                state = {"state": "confirmed", "turn": turn, "proof": SPECS[k][1]}
            elif k == "other" and state.get("state") == "attempted":
                # 일반 기능은 대상이 명시된 새 완료 알림 또는 조회 화면을 직접 대조한다.
                key = simple(name).removesuffix("하기")
                success = any(
                    re.fullmatch(
                        re.escape(key) + r"(이|가)?(정상적으로|정상)?"
                        r"(완료되었습니다|완료됐습니다|성공했습니다)[.!]?",
                        m,
                    )
                    for m in evidence
                )
                title = simple(screen.get("dialog_label") or screen.get("label"))
                if success or (
                    changed
                    and title == key
                    and key.endswith(("보기", "조회", "상세", "목록", "확인"))
                ):
                    state = {
                        "state": "confirmed",
                        "turn": turn,
                        "proof": "완료 안내" if success else "결과 화면",
                    }
            if state:
                self.states[name] = state
        # Additional evidence is for reporting only. Keep the agent's context independent.
        self._report_observations(controls, prior, evidence, turn, screen, fresh)
        result = {n: dict(x) for n, x in self.states.items()}
        ranks = {"seen": 1, "attempted": 2, "confirmed": 3}
        for name, observation in self.report_states.items():
            existing = result.get(name)
            if not existing or ranks[observation["state"]] > ranks[existing["state"]]:
                result[name] = dict(observation)
        return result

    def _report_observations(self, controls, prior, evidence, turn, screen, fresh):
        action = prior.get("action")
        target = simple(prior.get("target"))
        click = action == "click"
        fields = {"영업시작시간", "영업종료시간"}
        for name in self.names:
            key = simple(name)
            previous = self.report_states.get(name, {})
            if previous.get("state") == "confirmed":
                continue
            state = None
            triggers = {key, key.removesuffix("확인"), self.aliases.get(name) or key}
            if key in VIEW_PROOFS and click and target in triggers:
                # 탭을 누른 직후 새로 노출된 결과만 사용한다. 버튼명이나 과거 본문은 제외한다.
                if key == "레시피추천확인":
                    opened = {"추천레시피", "재료목록"} <= fresh
                elif key == "가게정보확인":
                    opened = {"상호명", "영업시간"} <= fresh
                else:
                    opened = any(m.startswith("출발점") for m in fresh) and any(
                        e.get("map_surface") and e.get("in_view", True)
                        for e in screen.get("elements", [])
                    )
                if opened:
                    state = {"state": "confirmed", "turn": turn, "proof": VIEW_PROOFS[key][1]}
            elif key == "영업시간설정":
                if prior.get("browser_back") or (
                    click and re.search(r"(점포|매장|가게)(상세)?정보수정|뒤로|취소|닫기", target)
                ):
                    self.hours_fields.clear()
                if controls & fields and not previous:
                    state = {"state": "seen", "turn": turn}
                if action == "fill" and target in fields:
                    self.hours_fields.add(target)
                    state = {"state": "attempted", "turn": max(1, turn - 1)}
                if click and target in ("저장", "저장완료", "수정완료", "변경사항저장"):
                    saved = any(
                        re.fullmatch(
                            r"(점포|가게|매장)(상세)?정보(가|를)?(성공적으로)?"
                            r"(저장|수정)(완료|되었습니다|됐습니다|되었어요|됐어요)[.!]?",
                            m,
                        )
                        for m in evidence
                    )
                    if self.hours_fields == fields and saved:
                        state = {
                            "state": "confirmed",
                            "turn": turn,
                            "proof": describe(name)["success"],
                        }
                    if saved:
                        self.hours_fields.clear()
            elif key == "등록상품목록확인":
                # A visible list heading alone is not evidence of using the list.
                if click and target in self.list_entries:
                    state = {
                        "state": "confirmed",
                        "turn": max(1, turn - 1),
                        "proof": describe(name)["success"],
                    }
                elif click and "등록상품" in target and "미리보기" in target:
                    state = {"state": "attempted", "turn": max(1, turn - 1)}
                has_list = any(
                    t in ("사장님등록상품", "등록상품", "등록상품목록") for t in controls
                )
                if has_list and not previous and not state:
                    state = {"state": "seen", "turn": turn}
                self.list_entries = (
                    {t for t in controls if t.endswith("상품상세")} if has_list else set()
                )
            if state:
                self.report_states[name] = state

    def context(self, *, observing=False):
        done = [n for n in self.names if self.states.get(n, {}).get("state") == "confirmed"]
        tried = [n for n in self.names if self.states.get(n, {}).get("state") == "attempted"]
        remaining = [n for n in self.names if n not in done + tried]
        if observing and self.shared:
            # 전체 기능은 과제와 관찰 기록에 남기고, 개인에게는 직접 지정한 항목만 상기한다.
            return {
                "수행 확인": done,
                "조작 후 결과 미확인": tried,
                "직접 지정한 미확인 항목": [n for n in remaining if n not in self.shared],
            }
        return {
            "수행 확인": done,
            "조작 후 결과 미확인": tried,
            "미확인": remaining,
        }
