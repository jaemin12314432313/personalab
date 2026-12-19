"""관찰 표현과 설계 지침을 공통 UI 개념으로 대조한다. 사용자 문장은 캐시하지 않는다."""

import math
import re
from dataclasses import dataclass
from functools import lru_cache

from app.core.config import (
    GUIDE_BODY_WEIGHT,
    GUIDE_HEAD_CHARS,
    GUIDE_LEXICAL_WEIGHT,
    GUIDE_SOURCE_BONUS,
    GUIDE_TITLE_WEIGHT,
)


@dataclass(frozen=True)
class Concept:
    label: str
    observation: str
    directive: str


MISSING_MARK = (
    r"(?:별표|필수\s*표시|\* 표시).{0,16}(?:없|빠져|안 보|보이지).{0,36}"
    r"(?:빠졌|필수|채워야|입력해야|선택해야|꼭)"
)
EXAMPLE_VALUE = (
    r"(?:회색|예시|예제|플레이스홀더|흐린 글).{0,32}(?:번호|값|글자|입력|내용|주소|이름)"
    r".{0,24}(?:들어 있|입력돼|입력된|적힌 줄|착각|헷갈|오해|구분이 안|쓰여 있)"
)
ACTION_CHOICE = (
    r"(?:고르|선택|불러오|열리|이동|저장|전송|예약|결제).{0,16}(?:는지|인지|할지|건지)"
    r".{0,26}(?:바로|실행|켜지|촬영|열리|전송|저장|결제|이동).{0,22}(?:헷갈|모르|애매|불분명)"
)
DESTINATION = (
    r"(?:안내|메뉴|화면|링크).{0,64}(?:같은 곳인지|같은 화면인지|같은 메뉴인지)|"
    r"(?:곳|화면|메뉴)이?\s*맞는지.{0,14}(?:모르|헷갈|확신)"
)

# 앞쪽은 사용자 표현, 뒤쪽은 문서 원문에서 요구하는 적용 조건이다.
# 서비스명, 화면 ID, 특정 문서 번호나 상품명은 검색 점수에 사용하지 않는다.
CONCEPTS = (
    Concept("입력 예시 구분", EXAMPLE_VALUE, r"플레이스홀더.{0,95}인라인 텍스트"),
    Concept("동작 선택", ACTION_CHOICE, r"버튼의 텍스트 레이블은 버튼을 통해 실행되는 기능"),
    Concept("목적지 식별", DESTINATION, r"링크 레이블은 연결된 목적지"),
    Concept(
        "필수 입력 구분",
        r"필수(?:성|값| 사항| 항목| 입력| 표시)|선택 사항|꼭.{0,10}(?:적|입력|채워)|"
        r"(?:누락|빠뜨|비워|비어|빈칸).{0,22}(?:막|경고|필수|저장할 수 없)|" + MISSING_MARK,
        r"필수(?:적인)? (?:입력|항목).{0,30}(?:구분|일관|표시|명시)|구분.{0,14}필수 입력",
    ),
    Concept(
        "입력 오류 복구",
        r"오류|에러|잘못 입력|누락|다시 요구|어디를? (?:고|수정)|다시 채|수정 위치|"
        r"(?:완료|저장|제출).{0,15}(?:경고|안 되|고쳐|반려)",
        r"오류가 발생한 (?:요소|항목)|오류.{0,26}(?:입력한 값|명확한|해결|메시지를 제공)|"
        r"오류 메시지.{0,18}(?:문제|입력)|사용자의 입력 값이 유지",
    ),
    Concept(
        "전화번호 레이블",
        r"(?:전화번호|휴대폰 번호|연락처).{0,30}(?:레이블|"
        r"입력 칸|숫자|값|비어|번호처럼|채워|칸에|구분)",
        r"전화번호.{0,16}레이블|레이블.{0,16}전화번호",
    ),
    Concept(
        "선택 전 안내",
        r"미선택|선택 전|(?:시작|종료|마감|예약)\s*시간.{0,32}(?:입력|비어|공란|선택|골라|넣|채워)|"
        r"(?:옵션|지역|시간|품목|항목|메뉴).{0,22}(?:안 고|골라야|고를지|값이 없)",
        r"선택값이 없을 때.{0,70}어떤 종류의 값|셀렉트에 레이블이 제공되지 않으면",
    ),
    Concept(
        "목록에서 옵션 찾기",
        r"목록.{0,25}(?:보이|찾|표시|고르|고를|골라)|목록에 없음|옵션 순서|목록에서 선택",
        r"목록의 순서는 사용자가 옵션을 훑는|옵션 텍스트를 간결하게|"
        r"item label은 사용자가 한눈에 구분|선택 이후에도 고른 값",
    ),
    Concept(
        "값 선택과 현재 상태",
        r"(?:시작|종료|마감|영업|예약)\s*시간.{0,26}(?:입력|따로|골라|넣|선택|비어|미등록|공란)|"
        r"미선택|선택 전|선택값|선택 상태|선택 지역|지역 선택|선택.{0,12}불일치|"
        r"(?:목록|메뉴)에서.{0,14}(?:골라|고르|선택)|드롭다운|셀렉트|옵션 목록|기본값|기본 선택",
        r"모든 셀렉트에는 레이블|선택한 이후에 그 값이 무엇을|선택값이 없을 때 Trigger|"
        r"사용자가 선택한 옵션.{0,25}표시|선택 전.{0,20}안내",
    ),
    Concept(
        "입력 항목 식별",
        r"입력(?:칸|란| 필드| 안내| 칸).{0,24}(?:뜻|레이블|무엇|뭘|어떤|구분|분명|혼동|헷갈|힌트)|"
        r"(?:칸|항목|필드).{0,12}(?:무엇을|어떤|뭘|입력할|의미|라벨)|"
        r"(?:무엇|어떤 값|뭘).{0,18}(?:넣|적|쓰|입력)|플레이스홀더|placeholder|"
        r"(?:입력|값|지역).{0,18}(?:비어|빈칸).{0,20}(?:뜻|이해|맞춰|헷갈|알기)",
        r"모든 텍스트 입력 필드에는 레이블|입력 필드와 입력폼에 이름|"
        r"(?:placeholder|플레이스홀더).{0,55}(?:label|입력 상태|기본 상태|레이블)|"
        r"입력 필드.{0,18}설명 제공",
    ),
    Concept(
        "펼침 상태",
        r"접혀|펼치|펼쳐|확장 상태|아코디언",
        r"아코디언의 (?:활성화|확장) 상태|헤더 전체를 클릭 가능",
    ),
    Concept(
        "작업 전 준비 사항",
        r"선행|전제|미리 알|시작 전|준비 사항|등록 전.{0,20}(?:필요|조건|안내|막힘)|"
        r"(?:먼저|사전에).{0,23}(?:넣어야|등록해야|작성해야|준비해야|알려|안내)|"
        r"(?:등록|시작|제출|신청).{0,18}(?:하려면|전에|못 하|막힘|할 수 없|진행 불가)",
        r"다음 화면을 예상할 수 있는|제출 요건이 갖추어지지|작성을 중단해야 하는 상황|"
        r"과업을 완료하는 데 필요한 모든|시작하기 전.{0,32}안내|"
        r"필요한 (?:정보|사항).{0,22}(?:사전에|미리) (?:안내|제공)",
    ),
    Concept(
        "단계와 이동 경로",
        r"다음 (?:단계|이동|조작)|이동 경로|진입 경로|"
        r"어디부터|진입점|순서.{0,12}(?:헷갈|모호|혼동)|"
        r"먼저 어디|어디로 (?:가|넘어)|다음 순서|경로가|가는 메뉴|이어지는|이어갈",
        r"다음 화면을 예상|작업을 완료하는 방법에 대한 단계별 안내|"
        r"단계 레이블은|현재 단계를 명확|단계.{0,10}논리적으로 전개|"
        r"사용자가 필요로 하는 기능과 행동 버튼",
    ),
    Concept(
        "조작 결과 예측",
        r"(?:버튼|수정|메뉴|목록|링크).{0,18}(?:의미|목적|예상|모호|정체|어디로|미리보기인지)|"
        r"뭘 누|어떤 버튼|무슨 버튼|무슨 동작|이름만|눌러야 할지|시작점|어디서 시작",
        r"버튼의 텍스트 레이블은|다음 화면을 예상|링크 레이블은 연결된 목적지|"
        r"사용자가 필요로 하는 기능과 행동 버튼|가장 중요한 행동",
    ),
    Concept(
        "기능 사용 불가와 대체 수단",
        r"(?:촬영|카메라|마이크|위치 권한|권한 거부|"
        r"녹음|스캔).{0,30}(?:못|불가|사용할 수 없|충돌|불러|안 돼|대체)|"
        r"(?:불가|사용할 수 없).{0,18}(?:다른 방법|대안|대체|불러오기)",
        r"오류정보는 단순히|오류가 발생했을 때 즉각적인 메시지|"
        r"(?:오류|실패|문제 발생).{0,25}(?:해결 방법|대체 수단|대안|조치)",
    ),
    Concept(
        "저장 및 처리 결과",
        r"(?:저장|등록|제출|신청|처리|완료).{0,20}(?:됐는지|"
        r"반영|완료 여부|결과|저장되지|0\s*개|피드백)|"
        r"처리 결과|성공 여부",
        r"액션의 결과|작업 결과.{0,20}(?:전달|알림|메시지)|"
        r"완료.{0,30}(?:성공 메세지|성공 메시지)|feedback is (?:used|provided) when",
    ),
    Concept(
        "비밀번호 필드",
        r"비밀번호.{0,22}(?:확인칸|재입력|다시 입|입력 요구|입력칸|조건|규칙)",
        r"비밀번호.{0,26}(?:입력|표시|규칙|조건).{0,18}(?:제공|명시|안내|보이)|"
        r"비밀번호 입력.{0,24}레이블",
    ),
    Concept(
        "안내 가독성",
        r"(?:안내|표시|문구|글자|글씨|안내문).{0,14}(?:작아|"
        r"작음|작게|작아서|작고|작습니다)|텍스트 크기",
        r"글자 크기.{0,22}(?:이상|크게|작은|사용|가독성)|"
        r"텍스트 크기.{0,24}(?:가독성|확대|"
        r"작은|이상|조정할)|계층에 맞는 글자 크기|폰트 크기가.{0,12}미만",
    ),
)

# 좁은 용도의 규칙을 단어 하나가 겹친다는 이유로 다른 화면에 사용하지 않는다.
SPECIALTIES = (
    (r"모달", r"팝업|창|모달|다이얼로그"),
    (r"^LINE Voice", r"말투|문체|표현|문장|용어"),
    (r"도움 패널", r"도움말|도움 패널"),
    (
        r"^Select — Placeholder",
        r"미선택|미등록|아직|고르기 전|빈칸|비어|기본값|선택 전|넣어야|골라야|값이 없",
    ),
    (r"체크박스|checkbox", r"체크박스|체크 |체크해|복수 선택|checkbox"),
    (r"라디오 버튼|radio button", r"라디오 버튼|단일 선택|radio button"),
    (r"텍스트 영역|text area", r"텍스트 영역|여러 줄|긴 글|본문|자유 서술"),
    (r"서비스 정보 확인|신청서 작성|서비스 패턴 > 신청", r"신청|서식|민원"),
    (r"동의|약관", r"동의|약관|승인"),
    (r"검색어 입력|검색 결과 확인", r"검색|검색어"),
    (r"로그인 > 서비스 이용", r"로그인|로그아웃|인증|세션"),
    (r"여러 개의 전화번호", r"여러.{0,5}번호|두.{0,4}번호|추가 연락처"),
    (r"구조화 목록", r"목록|리스트|항목별|카드 목록"),
    (r"단계 표시기", r"단계|순서|여러 화면|진행률|진행 상황"),
    (r"셀렉트|^select\b|pulldown", r"선택|고르|고를|골라|옵션|드롭다운|셀렉트|목록|시간|품목"),
    (r"아이디 형식", r"아이디|계정명|이메일"),
    (r"아바타", r"아바타|프로필"),
    (r"패스워드|비밀번호", r"비밀번호|패스워드"),
    (
        r"비밀번호를 표시",
        r"(?:암호|비밀번호).{0,15}(?:표시|가려|가리|공개|노출|가림|보이|볼 수|숨기)|"
        r"마스킹|눈 아이콘",
    ),
    (
        r"비활성화 상태의 입력폼 제출",
        r"비활성|활성화|잠겨|잠금|버튼.{0,16}(?:회색|안 눌|누를 수 없|막혀)",
    ),
    (r"첨부파일", r"첨부|파일"),
    (
        r"오류가 발생한 요소|오류가 발생했을 때",
        r"오류|경고|실패|불가|사용할 수 없|잘못|수정|알림|누락|필수|빠졌|빠진",
    ),
    (r"로그아웃|로그인 만료|세션 만료", r"로그아웃|로그인.{0,8}만료|세션|자동 로그"),
    (r"로그인 정보 입력", r"로그인|아이디|비밀번호|비밀 번호|인증"),
    (
        r"브레드크럼|breadcrumb",
        r"브레드크럼|breadcrumb|상위 (?:수준|메뉴|단계)|계층 구조|경로 표시",
    ),
    (r"safe area|안전 영역", r"안전 영역|가려|겹쳐|잘리|잘려|노치|safe area|화면 밖"),
    (r"토글 스위치|^switch\b", r"스위치|토글|켜기|끄기|켜고|꺼짐"),
    (r"스피너|loading|progress indicator", r"스피너|로딩|진행 중|기다|대기|처리 중|불러오는"),
    (r"파일 업로드", r"파일|사진|업로드|첨부|이미지"),
    (r"달력|날짜 입력", r"날짜|달력|연월일|생년|월일|캘린더"),
    (r"키보드|스크린 리더|보조 기술", r"접근성|키보드|스크린 리더|보조 기술|초점"),
    (r"LIFF|Haptic|웹뷰", r"LIFF|햅틱|진동|웹뷰|webview"),
    (r"페이지네이션|캐러셀", r"페이지네이션|페이지 번호|다음 페이지|캐러셀|슬라이드"),
    (r"필터링·정렬", r"필터|정렬|검색 조건"),
    (r"유의사항·자격확인", r"신청서|자격|유의사항|신청 절차"),
    (r"아코디언", r"접혀|펼치|펼쳐|확장|접기|아코디언"),
    (r"전화번호.{0,15}레이블", r"전화|휴대|연락처"),
)


def compatible(title: str, context: str) -> bool:
    # 조작 유형이 확인된 경우에만 다른 종류의 입력 지침을 배제한다.
    if (
        "[입력 필드]" in context
        and "[선택 목록]" not in context
        and re.search(r"셀렉트|^Select |Pulldown", title, re.I)
    ):
        return False
    if (
        "[선택 목록]" in context
        and "[입력 필드]" not in context
        and re.search(r"텍스트 입력 필드|^Text Input", title, re.I)
    ):
        return False
    if (
        "[버튼]" in context
        and "[링크]" not in context
        and re.search("링크 레이블|모든 링크", title)
    ):
        return False
    if (
        "[버튼]" in context
        and "[입력 필드]" not in context
        and re.search("텍스트 입력 필드|텍스트 영역", title)
    ):
        return False
    if not title.strip() or title.endswith((" — 구조", " — 유형")):
        return False
    return all(
        not re.search(narrow, title, re.I) or re.search(needed, context, re.I)
        for narrow, needed in SPECIALTIES
    )


def concepts(title: str, element: str, reason: str) -> dict[str, float]:
    """문제 제목과 실제 관찰을 구분한다. 관련 없는 옆 버튼이 주제를 결정하지 않는다."""
    result = {}
    text = f"{title} {element} {reason}"
    for c in CONCEPTS:
        if re.search(c.observation, title, re.I):
            result[c.label] = GUIDE_TITLE_WEIGHT
        elif re.search(c.observation, reason, re.I) or re.search(c.observation, element, re.I):
            result[c.label] = 1.0
    # 선택지와 관찰을 한 문장으로 이어 붙여 생기는 잘못된 연관을 줄인다.
    if "[선택 목록]" in element and not result:
        result["값 선택과 현재 상태"] = 1.0
    if re.search(r"비밀번호.{0,12}(?:확인|입력 요구|입력칸|재입력)", title):
        result["입력 항목 식별"] = GUIDE_TITLE_WEIGHT
    if re.search(r"미선택|선택 전|라벨|레이블|칸별|입력 상태|입력 전|목록이|목록 불일치", title):
        result.pop("작업 전 준비 사항", None)
    if "입력 항목 식별" in result and re.search(r"선택|옵션|고를|골라", text):
        result.setdefault("값 선택과 현재 상태", 1.0)
    if (
        re.search(r"(?:영업|예약|시작|마감|종료)\s*시간.{0,10}미등록", title)
        and "[입력 필드]" not in element
    ):
        result["선택 전 안내"] = GUIDE_TITLE_WEIGHT
        result["값 선택과 현재 상태"] = GUIDE_TITLE_WEIGHT
    if "안내 가독성" in result and re.search(r"크기|작[아게음고]", title):
        return {"안내 가독성": 1.0}
    if "기능 사용 불가와 대체 수단" in result and re.search(
        r"카메라|사진|촬영|마이크|녹음|권한|스캔", title + " " + reason
    ):
        return {"기능 사용 불가와 대체 수단": 1.0}
    result.pop("기능 사용 불가와 대체 수단", None)
    if result.get("펼침 상태") == GUIDE_TITLE_WEIGHT:
        return {"펼침 상태": 1.0}
    if re.search(r"(?:전화번호|연락처|휴대폰 번호).{0,15}(?:입력 칸|레이블|안내|구분)", title):
        return {"전화번호 레이블": 1.0}
    if "값 선택과 현재 상태" in result and re.search("미등록|미선택|입력 전|입력 상태", title):
        result.pop("작업 전 준비 사항", None)
        result.pop("저장 및 처리 결과", None)
    if "목록에서 옵션 찾기" in result and not re.search(
        r"옵션|목록에 없음|선택 목록|고를|고르|골라|드롭다운|셀렉트", text
    ):
        del result["목록에서 옵션 찾기"]
    if "선택 전 안내" in result:
        result["선택 전 안내"] = GUIDE_TITLE_WEIGHT
    if "작업 전 준비 사항" in result and re.search(
        r"등록 전|선행|절차|미리|해야|필요|할 수 없|넣어야|준비", text
    ):
        result["작업 전 준비 사항"] = GUIDE_TITLE_WEIGHT * GUIDE_TITLE_WEIGHT
    return result


def supported(excerpt: str) -> dict[str, float]:
    """같은 UI 개념이라도 본문 예시보다 지침 첫 문장의 근거를 우선한다."""
    vector = {}
    for c in CONCEPTS:
        if hit := re.search(c.directive, excerpt, re.I):
            vector[c.label] = 1.0 if hit.start() < GUIDE_HEAD_CHARS else GUIDE_BODY_WEIGHT
    return vector


def _unit(weights):
    length = math.sqrt(sum(v * v for v in weights.values()))
    return {k: v / length for k, v in weights.items()}


@lru_cache(maxsize=1)
def _concept_index(index):
    # 후보 색인에는 배포된 공개 자료만 넣는다.
    from app.core.config import REVIEW_GUIDE_EXCERPT
    from app.services.uiux_rag import design_material, to_guideline_ref

    entries = []
    for chunk in index.chunks:
        if not design_material(chunk):
            continue
        doc = to_guideline_ref(chunk, REVIEW_GUIDE_EXCERPT)
        vector = supported(doc.excerpt)
        if vector:
            entries.append((doc, _unit(vector), max(vector.values())))
    return entries


def rank(index, vector, context, lexical, limit):
    """개념 벡터의 코사인 유사도와 BM25 순위를 합친다. 관련 후보만 출처 중복을 완화한다."""
    query = _unit(vector)
    positions = {item["id"]: n for n, item in enumerate(lexical, 1)}
    pool = []
    for doc, direction, confidence in _concept_index(index):
        alignment = sum(weight * direction.get(key, 0) for key, weight in query.items())
        if not alignment or not compatible(doc.title, context):
            continue
        position = positions.get(doc.id)
        word_score = GUIDE_LEXICAL_WEIGHT / math.sqrt(position) if position else 0.0
        pool.append((alignment * confidence + word_score, doc))
    chosen = []
    sources = set()
    while pool and len(chosen) < limit:
        winner = max(
            pool,
            key=lambda pair: pair[0] + (0 if pair[1].source in sources else GUIDE_SOURCE_BONUS),
        )
        pool.remove(winner)
        doc = winner[1]
        if any(x.excerpt == doc.excerpt for x in chosen):
            continue
        chosen.append(doc)
        sources.add(doc.source)
    return chosen
