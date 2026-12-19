"""판매자 과제에서 실제 선택값과 등록 뒤의 화면 근거를 한 방문 안에서 대조한다."""

import math
import re

from app.core.config import EARTH_RADIUS_KM, MARKET_LOCATION_RADIUS_KM
from app.core.regions import REGION_NAMES, region_name

MARKET = re.compile(r"([가-힣0-9]+시장)(?=에|에서|의|을|으로|인|[ ,.·\n]|$)")
REGISTER = re.compile(r"상품(?:을\s*사진으로|을)?\s*(?:등록|올리|올려|올릴)")
SUBMIT = re.compile(r"(?:상품\s*(?:등록|저장)\s*(?:완료|하기|확정)|등록\s*완료)$")
SUCCESS = re.compile(r"상품(?:이|을)?\s*(?:등록|저장)(?:이)?\s*(?:되었|됐|했|완료[!.])")
DETAIL = re.compile(r"(.+?)\s+상품\s*상세$")
COUNT = re.compile(r"등록\s*상품\s*\((\d+)\)")
SCAN = re.compile(r"""['‘“"](.+?)['’”"]\s*AI\s*스캔\s*완료""")
MISSING = re.compile(
    r"(영업\s*시간|전화\s*번호|연락처|점포\s*위치)\s*(?:미등록|미입력|미설정|없음)"
)
CONFIRM = re.compile(r"선택\s*(?:완료|확정)|변경\s*완료|시장\s*설정")
REGION = re.compile(r"([가-힣]+?)(?:특별시|광역시|특별자치시|특별자치도)\s")


COORDS = re.compile(
    r"위도\s*[:：]?\s*(-?\d+(?:\.\d+)?)\s*[,·/]?\s*경도\s*[:：]?\s*(-?\d+(?:\.\d+)?)"
)
SAVE_PIN = re.compile(r"위치(?:로)?\s*(?:등록|저장|확정|선택)")


def expected_region(context, market):
    if not market:
        return ""
    aliases = sorted(REGION_NAMES, key=len, reverse=True)
    match = re.search(
        r"(?:^|\s)(" + "|".join(aliases) + r")\s+(?:[가-힣]+[시군구]\s+)?" + re.escape(market),
        context,
    )
    return region_name(match[1]) if match else ""


def region_matches(expected, actual):
    if not expected or not actual:
        return True
    return region_name(actual) == expected or any(
        key in actual for key, name in REGION_NAMES.items() if name == expected
    )


def selected_region(controls):
    for e in controls:
        if e.get("kind") != "select":
            continue
        for option in e.get("options", []):
            label = option["text"].strip()
            if option["value"] in e.get("selected_options", []) and (
                label in REGION_NAMES or label.endswith(("특별시", "광역시", "특별자치도"))
            ):
                return label
    return ""


def pin_status(text, location):
    match = COORDS.search(text)
    if not match:
        return ""
    lat, lng = map(float, match.groups())
    if not (-90 <= lat <= 90 and -180 <= lng <= 180) or (abs(lat) < 0.001 and abs(lng) < 0.001):
        return "유효한 지도 위치 미확인"
    if not location:
        return ""
    a, b = math.radians(lat), math.radians(location["latitude"])
    delta = math.radians(lng - location["longitude"])
    h = math.sin((a - b) / 2) ** 2 + math.cos(a) * math.cos(b) * math.sin(delta / 2) ** 2
    distance = 2 * EARTH_RADIUS_KM * math.asin(min(1, math.sqrt(h)))
    return "가상 위치 주변" if distance <= MARKET_LOCATION_RADIUS_KM else "가상 위치와 다른 지역"


def compact(text):
    return "".join(text.split())


def requested_market(context):
    names = set(MARKET.findall(context)) - {"전통시장", "소속시장", "재래시장"}
    return names.pop() if len(names) == 1 else ""


def selected_market(controls):
    for e in controls:
        options = e.get("options") or []
        if e.get("kind") != "select" or not any("시장" in o["text"] for o in options):
            continue
        return next((o["text"] for o in options if o["value"] in e.get("selected_options", [])), "")
    return None


async def manual_market_match(page, screen, market):
    """현재 보이는 직접 입력란만 비교한다. 값 자체는 브라우저 밖으로 가져오지 않는다."""
    if not market:
        return None
    visible = [e for e in screen["elements"] if e.get("in_view", True)]
    if "직접" not in (selected_market(visible) or ""):
        return None
    fields = [
        e
        for e in visible
        if e.get("kind") == "input"
        and e.get("type") == "text"
        and re.search(r"시장\s*(?:이름|명|직접)", e.get("text") or "")
    ]
    if len(fields) != 1:
        return None
    field = fields[0]
    locator = page.locator(f'[data-personalab-element="{field["id"]}"]')
    return await locator.evaluate_all(
        r"""(nodes, market) => {
          if (nodes.length !== 1 || nodes[0].type !== 'text') return null;
          const value = nodes[0].value.replace(/\s+/g, '');
          return value ? value === market : null;
        }""",
        compact(market),
    )


class SellerVisit:
    """시연 앱의 데이터나 URL에 접근하지 않고 현재 보이는 정보와 행동 결과만 사용한다."""

    def __init__(self, scope):
        context = " ".join(
            [
                (scope.get("audience") or {}).get("context") or "",
                scope.get("scenario") or "",
                scope.get("focus") or "",
            ]
        )
        priorities = " ".join(scope.get("priorities") or [])
        self.product = bool(
            REGISTER.search(context)
            or (
                REGISTER.search(priorities)
                and re.search(r"등록(?:된)?\s*상품.{0,10}(?:확인|관리|상세|미리보기)", priorities)
            )
        )
        self.require_detail = bool(
            re.search(
                r"결과\s*확인|등록(?:된)?\s*상품.{0,8}(?:확인|관리|상세|미리보기)|상세\s*확인|등록\s*후.{0,10}확인",
                context + " " + priorities,
            )
        )
        self.market = requested_market(context) if self.product or "점포" in context else ""
        self.expected = expected_region(context, self.market)
        self.location = scope.get("test_location")
        self.name_confirmed = False
        self.pin_pending = False
        self.confirming = False
        self.market_ok = False
        self.region = ""
        self.missing = set()
        self.submitted = False
        self.saved = False
        self.name = ""
        self.opened = False
        self.detail = False
        self.store_detail = False
        self.attached = False
        self.form_seen = False
        self.prerequisite = False
        self.list_seen = False
        self.before_count = None
        self.existing = set()
        self.scanned_name = ""

    @property
    def pending(self):
        return (self.product and not (self.detail if self.require_detail else self.saved)) or (
            bool(self.market) and not self.market_ok
        )

    def observe(self, screen, messages, history, *, manual_match=None):
        if not self.product and not self.market:
            return {}
        controls = [e for e in screen["elements"] if e.get("in_view", True)]
        labels = [e.get("text") or "" for e in controls if e.get("kind") != "select"]
        text = "\n".join(messages + labels)
        last = history[-1] if history else {}
        clicked = last.get("target") or "" if last.get("action") == "click" else ""
        blocked = []
        info = {}
        if self.market:
            current = selected_market(controls)
            if self.expected:
                info["과제의 점포 지역"] = self.expected
            if current is not None:
                self.confirming = False
                info["선택된 시장"] = current
                manual = "직접" in current
                region = selected_region(controls)
                if region:
                    info["선택된 지역"] = region
                if manual:
                    info["직접 입력 일치"] = manual_match
                matches = (
                    manual_match
                    if manual
                    else bool(
                        re.search(r"(?:^|\s)" + re.escape(self.market) + r"$", current.strip())
                    )
                )
                prefix = current.split()[0] if not manual and " " in current else ""
                mismatch = not region_matches(self.expected, region) or not region_matches(
                    self.expected, prefix
                )
                if mismatch or not matches:
                    blocked.extend(
                        e["id"]
                        for e in controls
                        if e.get("kind") != "select" and CONFIRM.search(e.get("text", ""))
                    )
                else:
                    self.confirming = True
                    self.region = prefix or region
            else:
                if self.confirming and CONFIRM.search(clicked) and not last.get("browser_alerts"):
                    self.name_confirmed = True
                    self.market_ok = not self.location
                elif not self.location and not self.name_confirmed:
                    self.market_ok |= any(
                        re.search(r"(?:^|\s)" + re.escape(self.market) + r"$", m.strip())
                        and region_matches(
                            self.expected, m.strip().split()[0] if " " in m.strip() else ""
                        )
                        for m in messages
                    )
                self.confirming = False
            if self.pin_pending and SAVE_PIN.search(clicked):
                notices = " ".join(last.get("browser_alerts") or [])
                if re.search(
                    r"위치.{0,12}(?:등록|저장)(?:되었|됐|했습니다| 완료)", notices + " " + text
                ):
                    self.market_ok = self.name_confirmed
            self.pin_pending = False
            if any(e.get("map_surface") for e in controls) or COORDS.search(text):
                status = pin_status(text, self.location)
                if status:
                    info["지도 위치 대조"] = status
                region = REGION.search(text)
                wrong = bool(
                    self.region
                    and region
                    and not region_matches(region_name(self.region), region[1])
                    and not region_matches(region_name(region[1]), self.region)
                )
                if (
                    not (self.name_confirmed or self.market_ok)
                    or wrong
                    or status not in ("", "가상 위치 주변")
                    or (self.location and not status)
                ):
                    blocked.extend(e["id"] for e in controls if SAVE_PIN.search(e.get("text", "")))
                elif status == "가상 위치 주변":
                    self.pin_pending = True
            if self.name_confirmed and self.location and not self.market_ok:
                info["위치 확인"] = "시장명만 확인됨 · 점포 위치 미확인"
            info.update({"지정 시장": self.market, "시장 일치 확인": self.market_ok})
        if self.product:
            self._observe_product(screen, messages, labels, last, clicked, text)
            info["진행 상황"] = self.summary()
            info["등록 후 상세 확인 필요"] = self.require_detail
            if self.saved and self.name:
                info["등록 확인 상품명"] = self.name
            if self.missing:
                info["화면에서 본 미등록 항목"] = sorted(self.missing)
        if blocked:
            info["상황과 불일치해 확정할 수 없는 요소"] = blocked
        return info

    def _observe_product(self, screen, messages, labels, last, clicked, text):
        self.attached |= bool(last.get("test_photo_attached"))
        if last.get("test_photo_attached"):
            self.scanned_name = ""
        if self.attached and (scan := SCAN.search(text)):
            self.scanned_name = scan[1].strip()
        count = COUNT.search(text)
        titles = {m[1].strip() for label in labels if (m := DETAIL.fullmatch(label.strip()))}
        self.form_seen |= bool(re.search(r"상품\s*상세\s*정보\s*입력|상품명\s*\*|스캔 사진", text))
        if re.search(r"상품을?\s*등록할 수 없|먼저 등록해", text):
            self.prerequisite = True
        elif self.form_seen and "상품명" in text:
            self.prerequisite = False
        for field in ("영업시간", "전화번호", "연락처", "점포위치"):
            if re.search(field + r"(?:\d{2}[:\-]|\d{3}[-\d])", compact(text)):
                self.missing.discard(field)
        self.missing.update(compact(f) for f in MISSING.findall(text))
        if SUBMIT.search(clicked.strip()) and (
            "상품" in clicked or self.form_seen and clicked.strip() == "등록 완료"
        ):
            self.submitted = True
        if not self.submitted:
            if count:
                self.before_count = int(count[1])
            self.existing.update(titles)
            return
        if not self.saved:
            for message in [*messages, *last.get("browser_alerts", [])]:
                if not SUCCESS.search(message):
                    continue
                self.saved = True
                match = re.search(r"""['‘“"](.+?)['’”"]\s*상품""", message)
                if match:
                    self.name = match[1].strip()
                break
        # 비동기 저장 후 일시적인 알림이 사라져도, 이전 목록과 새 항목을 대조할 수 있다.
        if count and self.before_count is not None and int(count[1]) == self.before_count + 1:
            added = titles - self.existing
            if self.scanned_name in added:
                self.name = self.scanned_name
                self.saved = True
            elif (
                self.before_count == 0
                and len(added) == 1
                and not self.scanned_name
                and not self.name
            ):
                self.name = next(iter(added))
                self.saved = True
        if self.saved:
            self.missing.clear()
            self.prerequisite = False
        if not self.saved or not self.name:
            return
        if self.name in titles:
            self.list_seen = True
        selected = DETAIL.fullmatch(clicked.strip())
        if self.list_seen and selected and compact(selected[1]) == compact(self.name):
            self.opened = True
        if self.opened and compact(screen.get("dialog_label") or "") == compact(
            self.name + " 상품 상세"
        ):
            # 빈 대화상자나 로딩 중인 틀만으로 상세 내용을 확인했다고 보지 않는다.
            body = compact(" ".join(messages))
            if compact(self.name) in body and re.search(r"판매가|판매가격|[0-9]원", body):
                self.detail = True
            if "영업시간" in body and ("상호명" in body or "점포" in body):
                self.store_detail = True

    def checks(self):
        facts = {}
        if self.market:
            facts["지정 시장 일치"] = self.market_ok
        if self.product:
            facts.update(
                {
                    "사진 첨부": self.attached,
                    "등록 요청": self.submitted,
                    "상품 저장": self.saved,
                }
            )
            if self.require_detail:
                facts["등록한 상품 상세 확인"] = self.detail
        return facts

    def summary(self):
        if not self.product and not self.market:
            return ""
        facts = []
        if self.market:
            facts.append("시장 일치" if self.market_ok else "지정 시장 미확인")
        if self.product:
            if self.detail:
                facts.append("상품 등록 후 동일 상품 상세 확인")
                if self.store_detail:
                    facts.append("가게 정보 확인")
            elif self.saved:
                facts.append("상품 등록 확인")
                if self.require_detail:
                    facts.append("동일 상품 상세 미확인")
            elif self.submitted:
                facts.append("등록 시도 · 저장 결과 미확인")
            else:
                facts.append("상품 등록 미확인")
                if self.missing:
                    facts.append("미등록 표시 확인 " + ", ".join(sorted(self.missing)))
                elif self.prerequisite:
                    facts.append("선행 조건 안내 확인")
                elif not self.form_seen:
                    facts.append("입력 화면 미확인")
            if self.attached:
                facts.append("사진 첨부")
        return " · ".join(facts)
