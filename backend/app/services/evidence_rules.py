"""관찰 시점과 화면 단서로 판단할 수 있는 모순만 기계적으로 거른다."""

import re
from itertools import groupby

from app.core.config import REPEATED_ALERT_LIMIT
from app.core.regions import REGION_NAMES
from app.services.browser_journey import public_notice

BENEFIT = re.compile(
    r"순서가\s*분명|(?:바로|먼저)\s*(?:알\s*수|알았|보였|보인다|보여요|이해했)|"
    r"(?:단계|방법|상태|이유|순서|일).{0,12}(?:알 수 있|명확했|분명했)|"
    r"쉽게\s*(?:찾|알|확인)|바로\s*(?:넣을|입력할)\s*수"
)
DIFFICULTY = re.compile(
    r"어렵|어려|혼란|헷갈|모르|불편|부담|망설|막[혔히힌혀]|실패|모호|불분명|"
    r"안\s*보|보이지\s*않|잘못|못\s*(?:찾|했|하|알|보)|아니|없어서|문제|오류|"
    r"다시|번거|불안|가려|지연|작아서|지만|는데|않|불확실|수\s*없|못했|없었|안\s*됐"
)
WARNING = re.compile(r"먼저|필요|실패|없습니다|없어요|필수|해주세요|입력하|오류|찾지 못|확인하")


def positive_only(note):
    clear = BENEFIT.search(note) or re.search(
        r"알\s*수\s*있(?:었|어|다)|(?:바로|쉽게)\s*구분했", note
    )
    return bool(clear and not DIFFICULTY.search(note))


def neutral_state(note):
    """명시적 어려움 없이 누락된 입력이나 다음 할 일을 읽은 설명을 분리한다."""
    if not re.search(r"미입력|미등록|미선택|비어|채워야|입력이 필요|빈칸", note):
        return False
    if DIFFICULTY.search(note) or re.search(
        r"왜|어떻게|어떤|어디|막히|막혔|사라|늦|지워|부족|가리|오해|불명|틀리|착각|누락|놓쳤|난감|애매",
        note,
    ):
        return False
    return bool(
        re.search(r"확인했|확인할 수|보였|보입|알았다|알 수 있|채워야|입력해야|입력이 필요", note)
    )


FRICTION = re.compile(
    r"어렵|어려|착각|헷갈|혼란|혼동|못 찾|찾지 못|몰랐|모르|안 보|안보|보이지 않|"
    r"숨겨|가려(?!면)|잘려|작아|겹쳐|희미|모호|불분명|불편|불명확|불안|부담|망설|불필요|"
    r"왜|불일치|잘못|사라|지워|입력했|채웠|막혔|실패|오류|경고|누락|다시 입력|"
    r"반복|번거|멈칫|분간|구분하기|예상과|생각과|없는 줄|놓쳤|틀렸|답답|헤맸|"
    r"어디|어떻게|무엇|어떤|여러 번|중복|두 번|알기 힘|다시 적|구분이 안|고민|애매|"
    r"이미|했는데|했지만|남아 있지|계속|설명.{0,6}없|안내.{0,6}없|이유.{0,6}없|부족|"
    r"입력할 수 없|안 돼|안 되|안 됐|안 눌|느려|지연|표시되지 않|다시 찾"
)


def ordinary_step(note):
    """빈칸, 기본값 또는 예시를 알아보고 다음 일을 말한 것만으로 문제를 만들지 않는다."""
    if FRICTION.search(note):
        return False
    if re.search(r"먼저.{1,18}(?:확인|입력|선택).{0,8}해야 한다는 (?:뜻|의미)", note):
        return not re.search(r"지만|아닌|아니|맞는지|확신|의문|의심|때문에|정작", note)
    if re.search(r"예시|예제|힌트|예를 들어|예시값", note) and re.search(
        r"(?:내|제|직접|바로).{0,14}(?:적|쓰|넣|입력|채워).{0,14}(?:해야|야 할|야 한|야 하|면 되)",
        note,
    ):
        return True
    if re.search(r"칸.{0,6}비어", note) and re.search(
        r"(?:다음|제출|완료|가입).{0,10}못 (?:가|간|넘어|하|해)|아직 끝나지 않은", note
    ):
        return True
    if re.search(r"미선택|미등록|비어|빈칸|빈 칸|안 들어가|아직.{0,6}선택|선택.{0,5}이라", note):
        return bool(
            re.search(
                r"(?:골라|넣어|적어|채워|입력해|선택해|확인해).{0,8}"
                r"(?:야 하|야 할|야 한|야만|면 되)"
                r"|바로 보였|필요해 보|아직 값은 안 들어|입력 전 상태",
                note,
            )
        )
    return False


def environment_only(note):
    """기기 권한이나 카메라 제약과 화면의 복구 안내 문제를 구분한다."""
    return bool(
        re.search(r"카메라|촬영|마이크|위치 권한|기기 권한", note)
        and re.search(
            r"사용할 수 없|쓸 수 없|불가|못 쓰|못 찍|허용되지|차단|권한이 없|켜지지|"
            r"촬영은 못 해서.{0,12}(?:불러오기|파일 선택)|카메라가 안 된다고",
            note,
        )
        and not re.search(
            r"찾|어디|몰랐|모르|헷갈|어려|어렵|혼동|안 보|보이지 않|설명 없이|"
            r"(?:대안|대체|버튼|불러오기).{0,20}(?:막혔|작동하지|없어|안 되|실패|못)|"
            r"안내.{0,14}(?:없|늦|부족)|이유.{0,10}(?:없|모호)|반복|다시 시도|가려|작아|"
            r"대안이 없|다른 방법이 없|돌아갈|실패했는데",
            note,
        )
    )


def ungrounded(note):
    return positive_only(note) or ordinary_step(note) or environment_only(note)


def misread_button(title, signal, note):
    """실제 버튼 이름을 이미 일어난 결과로 읽은 발언만 구별한다."""
    if (
        getattr(signal, "component", "") != "버튼"
        or not re.search(r"버튼|레이블|문구", title)
        or re.search(r"실패|미반영|누락|지연|오류", title)
        or not re.search(r"(?:이미|벌써).{0,16}(?:줄|오해|착각|헷갈)", note)
    ):
        return False
    element = getattr(getattr(signal, "ref", None), "element", "")
    return bool(
        element
        and element in getattr(signal, "controls", ())
        and element in re.findall(r"""[‘“'"]([^’”'"]+)[’”'"]""", note)
    )


def evidence_gap(issue, signal, note):
    """관찰은 남기되 확인되지 않은 범위와 인과관계는 개선 후보에서 보류한다."""
    title = issue.title
    if ordinary_step(note):
        return "정상적인 입력 또는 선택 외의 어려움 미확인"
    if environment_only(note):
        return "기기 제약 외의 화면 문제 미확인"
    if (
        getattr(signal, "submitted_before", None) is False
        and re.search(r"0\s*개|빈 목록", title)
        and re.search(r"상태|저장|반영", title)
        and not re.search(r"시작|방법|경로|추가|버튼|가려|클릭|눌러", title)
    ):
        return "등록 전 빈 목록과 등록 절차의 문제를 구분해야 함"
    if getattr(signal, "first_map_view", False) and re.search(
        r"기준점.{0,3}없|검색 결과.{0,4}없|검색 실패|핀.{0,5}표시되지", title
    ):
        return "첫 지도 관찰에서 검색이나 지점 선택 결과는 확인되지 않음"
    if re.search(r"필수 항목 명시|입력 항목 누락|필수 항목 미표시", title) and getattr(
        signal, "lists_required_fields", False
    ):
        return "화면에 입력 항목 안내가 있어 누락과 가시성 구분 필요"
    if (
        getattr(signal, "submitted_before", None) is False
        and re.search(r"0\s*개|빈 목록|등록된 상품이 없", note)
        and re.search(r"무엇이 저장|저장된 게 없|저장됐|등록된 건지|반영", note)
        and not re.search(r"어디서|버튼|시작|새로 등록|추가 방법|등록 방법|경로", note)
    ):
        return "등록 시도 전 빈 목록만으로 저장 결과 판단 불가"
    # 거절 안내를 인용한 문장에서도 실제 반응이 긍정이면 문제로 세지 않는다.
    if re.search(r"(?:해야 할 일|순서|다음 행동)이 (?:분명|명확)해졌", note) and not re.search(
        r"어려|불편|헷갈|지만|번거|다시|한참|뒤늦게", note
    ):
        return "다음 행동을 파악했다는 반응"
    # 채우기 직전의 빈칸 관찰은 입력 실패와 다르다. 오류나 혼동이 명시된 경우는 보존한다.
    if (
        getattr(getattr(signal, "ref", None), "action", None) == "fill"
        and getattr(signal.ref, "element", None)
        and signal.ref.element == getattr(signal.ref, "target", None)
        and re.search(r"칸.{0,5}비어", note)
        and re.search(r"가입|제출|마무리|다음 단계|완료 버튼|같은 값을 다시 확인", note)
        and not re.search(
            r"왜|어디|무엇|헷갈|모르|불편|번거|어려|어렵|이상|부담|실패|오류|지워|사라"
            r"|입력했|채웠|채운 뒤|다시 입력|남아 있지 않|반복|잘못|멈칫|구분|예시|혼동",
            note,
        )
    ):
        return "입력 직전 빈칸 외의 문제 미확인"
    if (
        re.search(r"(?:칸|재입력|항목|필드).{0,12}비어", note)
        and re.search(
            r"아직.{0,14}(?:가입|완료|끝내|다음|제출|저장).{0,12}(?:못|수 없)|입력이 더 필요",
            note,
        )
        and not re.search(
            r"헷갈|모르|불편|어려|번거|불명|혼동|무엇|왜|입력했|채웠|사라|지워|계속|다시|오류",
            note,
        )
    ):
        return "미입력 상태만 확인됨"
    if not re.search(
        r"헷갈|모르|불편|어려|번거|불명|혼동|무엇|왜|어디|어렵|막혀|못 찾|안 보|보이지 않"
        r"|다시|돌아|모호|늦게|작아|놓쳤|확실하지|답답|필요한지",
        note,
    ):
        if re.search(r"(?:대신|대체).{0,32}(?:바로 보|바로 알|분명|명확)", note):
            return "대체 경로를 인지한 기록"
        if re.search(r"먼저.{0,20}(?:확인|입력|설정).{0,15}(?:안내|뜻으로 읽)", note):
            return "선행 절차 인지 외의 어려움 미확인"
    if re.search(r"떠오를 수|실수할 수|잘못 누를 수도", note) and not re.search(
        r"잘못 눌렀|되돌아|헷갈렸|다시 찾았", note
    ):
        return "실제 조작 혼동 미확인"
    if re.search(r"비밀번호.{0,16}(?:표시|전환|보기|숨기|마스킹|가림)", title) and not re.search(
        r"가려|마스킹|보이지|안 보|숨기|숨겨|표시.{0,5}전환|보기 버튼|입력값.{0,8}확인", note
    ):
        return "비밀번호 표시 전환 불편 미확인"
    if (
        getattr(signal, "submitted_before", None) is False
        and re.search(r"등록|저장|반영", title)
        and re.search(r"목록|등록 상품이 없|등록된 상품이 없|0개", note)
        and re.search(r"저장됐|저장되었|올린|등록됐|반영됐", note)
        and not misread_button(title, signal, note)
    ):
        return "최초 등록 요청 전 관찰"
    # 제출이 거절된 뒤의 빈 목록은 저장 후 반영 지연의 근거가 아니다.
    if (
        getattr(signal, "saved_before", None) is False
        and getattr(signal, "previous_validation", "")
        and re.search(r"0\s*개|빈 목록|등록된 상품이 없", note)
        and re.search(r"결과|반영|저장|완료", title)
    ):
        return "입력 오류 뒤의 목록으로 저장 결과를 판단할 수 없음"
    if (
        getattr(signal, "saved_before", None) is False
        and re.search(r"0\s*개|등록\s*상품\s*수|저장.{0,8}반영", title)
        and re.search(r"등록|저장|반영", title)
    ):
        return "상품 저장 전 목록 관찰"
    if (
        getattr(signal, "submitted_before", None) is False
        and re.search(
            r"방금.{0,12}(?:등록|올린|저장)|(?:등록|저장)(?:한|했|된).{0,14}(?:제품|물건|상품)",
            note,
        )
        and re.search(r"목록|등록\s*상품|0개|저장|반영|완료", title)
    ):
        return "최초 등록 요청 전 관찰"
    if getattr(signal, "validation_after", False) and re.search(
        r"눌리지|안 눌|클릭이 안|비활성|작동하지", note + " " + title
    ):
        return "클릭 직후 브라우저 입력 오류 표시"
    if neutral_state(note):
        return "상태 확인만 기록됨"
    # 빈 상태를 정확히 읽은 것과 빈 상태 때문에 실제로 막힌 것은 다르다.
    if (
        re.search(r"비어|빈칸|빈 칸|미입력|미등록|미선택", note)
        and re.search(
            r"아직.{0,16}(?:아니|남았|끝나지|완료되지)"
            r"|상태로 보|비어 있[었는]|채워야 다음|넣어야 할 내용이 보",
            note,
        )
        and not re.search(
            r"헷갈|혼란|어렵|어려|막혀|모르|사라|실패"
            r"|부담|불편|못|오류|다시|지워|불분명|어떤|어디|왜|무엇|안 보|안 돼|안 되",
            note,
        )
    ):
        return "미입력 상태만 확인됨"
    if (
        re.search(r"지역.{0,15}(?:어긋|불일치|맞지)", title)
        and re.search(r"에(?:서)?\s*다른\s*시장", getattr(issue, "element", "") or "")
        and not re.search(r"선택.{0,10}(?:달|바뀌|다른 지역|안 맞)|잘못 표시", note)
    ):
        return "선택 지역과 표시 내용의 불일치 미확인"
    if re.search(r"영어|영문", note + " " + title) and getattr(signal, "icon_only", False):
        return "아이콘의 실제 문구 확인 필요"
    if re.search(r"검색.{0,20}(?:없|실패|안 됨|오류)", title) and re.search(
        r"검색.{0,8}(?:사용할 수 없|실패했|오류)", signal.ref.note
    ):
        return "검색 서비스 오류 확인 필요"
    if re.search(r"(?:목록|선택지).{0,26}(?:없음|누락|미제공)", title) and signal.selected:
        return "현재 선택 범위에서만 관찰됨"
    if re.search(r"(?:완료|선택|저장|클릭|등록|입력)\s*(?:직)?후", title) and not re.search(
        r"후|뒤|눌렀|했는데|했지만|여전히|반영|방금|그대로", note
    ):
        return "행동 이후 결과 미확인"
    if re.search(r"형식|입력\s*규칙", title) and not re.search(
        r"형식|규칙|예시|양식|숫자|하이픈|자릿수|오류|몇\s*자|입력\s*방법", note
    ):
        return "입력 형식과 관련된 근거 부족"
    if re.search(r"반복|중복", title) and not re.search(
        r"다시\s*(?:뜨|떠|보|나타|나오|표시|안내)|반복|계속|또\s*(?:떠|보|나)|여러\s*번|두 번|중복",
        note,
    ):
        return "반복 여부 미확인"
    return ""


def warning_key(row):
    if row.action != "click" or not row.target:
        return None
    alert = (row.reason or "").partition("화면 알림 “")[2].rstrip("”")
    if not alert or not WARNING.search(alert):
        return None
    return getattr(row, "screen_id", None) or row.screen, row.target, public_notice(alert)


def repeated_warnings(rows):
    for key, group in groupby(rows, warning_key):
        if key:
            repeated = list(group)
            if len(repeated) >= REPEATED_ALERT_LIMIT:
                yield key, repeated


def copy_clauses(text):
    """금지한 문구와 노출 시점을 변경한 문구는 단순 추가 검사에서 제외한다."""
    boundary = r"(?<=[.!?,])\s+|(?<=말고)\s+|(?<=말며)\s+|(?<=않고)\s+|(?<=하고)\s+"
    for clause in re.split(boundary, text):
        if re.search(
            r"(?:넣|붙이|추가하|보여\s*주|노출하|표시하)지\s*(?:말|마|않)|"
            r"(?:이후|후|뒤|때)에만.{0,25}(?:표시|노출|보여)|"
            r"(?:을|를).{0,36}(?:으?로)\s*바꿔",
            clause,
        ):
            continue
        yield clause


def copy_only(fix, visible):
    """같은 안내를 다른 따옴표나 공백으로 다시 쓰는 제안도 검사한다."""

    def norm(s):
        return re.sub(r"[\W_]+", "", s.lower())

    changes = " ".join([fix.change, *fix.steps])
    if re.search(r"옮기|이동|연결|바꾸|교체|재배치|비활성|자동|강조", changes):
        return False
    lines = [norm(v) for v in visible if v]
    for step in (part for text in (fix.change, *fix.steps) for part in copy_clauses(text)):
        if not re.search(r"추가|표시|넣어|붙이|붙여|두어|노출|넣고|보여", step):
            continue
        for quote in re.findall(r"""[‘“'"]([^’”'"]+)[’”'"]""", step):
            phrase = norm(quote)
            if len(phrase) >= 5 and any(phrase in line for line in lines):
                if not re.search(r"대신|기존|변경|수정|축소|분리|에서.{0,12}로", step):
                    return True
    return False


def display_only_duplicate(fix):
    """저장 원문 보존과 화면에서 덧붙이는 값의 처리 범위가 모두 명시돼야 한다."""
    steps = " ".join(fix.steps)
    if not re.search(
        r"(?:원문|저장된 값|저장값|원본).{0,28}(?:그대로 유지|그대로 보존|변경하지 않)", steps
    ):
        return False
    if not re.search(
        r"(?:표시할 때만|표시 단계에서만|화면에서만|렌더링할 때만)"
        r".{0,30}(?:접두어|접미어|덧붙|추가하지|중복|결합)",
        steps,
    ):
        return False
    return not re.search(
        r"(?:유지|보존)하지\s*(?:않|말|마)|"
        r"(?:저장값|저장된|원문|원본|데이터|입력값).{0,28}(?:제거|삭제|덮어|지우|치환|변경해|수정해)|"
        r"(?:경고|필수|안내|주의|동의).{0,20}(?:제거|숨기|숨겨|감추|없애|삭제)",
        " ".join([fix.change, *fix.steps]),
    )


def risky_suggestion(fix, notes):
    """관찰과 모순되는 변경은 검토 대상으로 남긴다."""
    proposal = " ".join([fix.change, *fix.steps])
    if re.search(r"먼저|전에|선행|순서|아직.{0,12}없", " ".join(notes)) and re.search(
        r"(?:안내|조건|필수|경고).{0,40}(?:보조 문구|뒤로 미|나중에 표시|먼저 읽히지 않|숨겨|숨기)",
        proposal,
    ):
        return True
    if re.search(
        r"(?:저장값|저장된|원문|원본|입력값).{0,25}(?:중복|반복).{0,14}(?:삭제|지우|제거)",
        proposal,
    ):
        return True
    if re.search(
        r"(?:중복|같은 이름|동일한? 이름).{0,18}(?:숨기|숨겨|감추|제거|접고|없애|삭제)", proposal
    ) and not display_only_duplicate(fix):
        return True
    return bool(
        re.search(r"(?:시장명|시장 이름).{0,15}지역명.{0,15}(?:함께|같이|추가)", fix.change)
        and any(
            re.search(r"(?:" + "|".join(REGION_NAMES) + r")\s+[가-힣0-9]+시장", note)
            for note in notes
        )
        and not re.search(r"구분선|색상|대비|굵기|줄바꿈", fix.change)
    )
