"""관찰과 인용 문장, 제안한 동작을 독립적으로 대조한다.

후보 검색에 쓴 진단 제목, 같은 화면의 다른 버튼, 모델이 쓴 적용 설명은
실제 관찰의 대용으로 사용할 수 없다. 조건을 확인할 수 없으면 인용을 보류한다.
"""

import re
from dataclasses import dataclass
from functools import lru_cache

from app.core.config import GUIDE_POOL_FACTOR, REVIEW_GUIDE_EXCERPT
from app.services import guide_alignment, guide_matching


@dataclass(frozen=True)
class Rule:
    name: str
    observation: str
    passage: str
    change: str


MISSING = (
    r"(?:필수|누락|빠[뜨진졌져]|덜 된|덜 채).{0,40}"
    r"(?:알기|모르|어디|어떤|무엇|뭐가|입력해|선택해|저장되지|나오|말만|경고|막혔|찾기)|"
    r"(?:어디|무엇|어떤|뭐가|어느).{0,20}(?:누락|빠[진졌져]|잘못|덜 된)|"
    r"(?:오류|경고|실패|잘못).{0,32}(?:어디|무엇|어떤).{0,20}(?:고쳐|수정해야)|"
    r"(?:오류|에러|경고).{0,20}(?:수정 위치|찾지|찾기|위치|입력칸)|"
    r"(?:필수 정보|필수 항목|필수 입력).{0,15}(?:입력|선택).{0,6}(?:주세요|하세요|바랍니다)"
)
RECOVERY = r"오류|에러|실패|잘못 입력|거부|사용할 수 없|카메라 불가|촬영 불가"
REQUIRED = (
    r"필수(?:성|값| 정보| 항목| 입력| 표시|인지)|선택 사항|반드시.{0,8}입력|꼭.{0,8}(?:채워|입력)|"
    + guide_matching.MISSING_MARK
)
LOST = r"(?:적은|쓴|입력|선택|기입|채운).{0,18}(?:사라|초기화|지워|날아|삭제되|없어졌|리셋)"
CHOICE = (
    r"미선택|미등록|선택 전|(?:시간|지역|선택|목록|옵션).{0,20}(?:비어|입력 전|빈칸|"
    r"공란|(?<!다시 )골라야|안 골|선택해야|고를지|고르는|아직.{0,6}선택)"
)
PATH = (
    r"어디서|어디로|어디에|어디부터|어디를|어디에서|다음 단계|다음 화면|다음 순서|"
    r"먼저.{0,20}(?:해야|가는|안내)|이동 경로|진입점|어떤 순서|순서.{0,15}헷갈"
)
FEEDBACK = (
    r"(?:신청|저장|등록|완료|전송|처리|발송|제출|반영|결제|예약).{0,20}(?:완료 여부|"
    r"됐는지|되었는지|반영|성공|끝난 건지|결과|피드백|된 건지)|보냈는지|성공 여부"
)
WHY = (
    r"수집.{0,18}(?:이유|목적|왜|용도)|왜.{0,22}(?:입력|요구|수집|필요|물어|적어|넣)|"
    r"(?:전화번호|번호|연락처|이메일|주소|개인정보).{0,16}(?:이유|용도|어디에 쓰|목적)"
)
RULES = (
    Rule(
        "AI 결과 수정",
        r"(?:(?<![a-z])AI(?![a-z])|인공지능).{0,75}(?:잘못|틀린|미확인|확인 안|확인하지|오류)"
        r".{0,50}(?:고치|수정|바꾸|편집|되돌)",
        r"Make it easy to edit, refine, or recover when the AI system is wrong",
        r"(?:수정|편집|고칠|바꿀).{0,25}(?:버튼|가능|수 있|허용|제공|열어)",
    ),
    Rule(
        "AI 판단 근거",
        r"(?:(?<![a-z])AI(?![a-z])|인공지능).{0,96}(?:어떻게 알|무슨 정보|어떤 근거|"
        r"뭘 보고|출처|무엇을 보고|어떤 정보|무슨 근거)",
        r"Every AI prediction is based on data, so data sources",
        r"(?:출처|어떤 정보|어떤 데이터|사용한 정보|근거가 된).{0,32}(?:표시|설명|알려|제시|보여)",
    ),
    Rule(
        "실행 취소",
        r"(?:삭제|변경|바꿨|지웠|지워|수정|실수로).{0,35}(?:되돌|실행 취소|원래대로|복구)"
        r".{0,20}(?:없|안 보|어렵|모르|힘들|못)",
        r"When a user makes a change to the status of a system",
        r"(?:실행 취소|되돌리기|되돌릴|원상 복구).{0,21}(?:제공|지원|수 있|허용|버튼)",
    ),
    Rule(
        "오류 위치",
        MISSING,
        r"오류가 발생한 요소로 초점이 자동으로 이동",
        r"초점|포커스",
    ),
    Rule(
        "오류 설명",
        MISSING,
        r"오류 메시지는 입력 필드 근처에 배치",
        r"(?:입력\s*(?:칸|필드|란|항목)|(?:해당|빠진|누락된|빈|오류가 난)\s*(?:항목|칸|필드))"
        r"(?:의)?\s*(?:바로\s*)?(?:옆|밑|아래|근처|가까이|위|인라인).{0,38}"
        r"(?:오류|경고|수정 방법|해결 방법|누락|입력해|필수|항목명|빠진|항목이 비었)",
    ),
    Rule(
        "오류 항목 명시",
        MISSING,
        r"어떤 항목에서 오류가 발생했는지에 관한 정확한 정보를 오류 메시지로",
        r"(?:누락|빠진|오류|비어 있).{0,15}(?:항목|칸|필드).{0,10}"
        r"(?:이름|명칭|항목명|표시|명시|알려|나열)",
    ),
    Rule(
        "필수 구분",
        REQUIRED,
        r"필수 입력 항목과 선택 입력 항목을 명확하게 구분",
        r"(?:필수|선택 사항|선택 입력).{0,32}(?:구분|표시|표기|별표|나눠|나누)|"
        r"(?:구분|표시).{0,16}(?:필수 항목|필수 입력)|"
        r"(?:라벨|레이블|항목명).{0,32}(?:필수|선택 사항).{0,20}(?:바꿔|적어|붙여|명시)",
    ),
    Rule(
        "필수 표시",
        REQUIRED,
        r"필수 또는 선택 입력 항목은 일관성",
        r"일관|동일한 방식|같은 방식|같은 위치",
    ),
    Rule(
        "입력 보존",
        LOST,
        r"입력 값이 유지되도록|값을 자동으로 삭제하지|입력값을 자동으로 삭제하지",
        r"유지|보존|지우지|남겨|복원|초기화하지",
    ),
    Rule(
        "첨부 조건",
        r"(?:파일|첨부|업로드).{0,18}(?:형식|용량|유형|확장자|크기|제한|개수)",
        r"파일 유형, 파일 크기, 파일 개수 제한에 대해 안내",
        r"유형|형식|크기|개수|용량|확장자",
    ),
    Rule(
        "첨부 오류",
        r"(?:파일|첨부|업로드).{0,18}(?:에러|오류|실패)",
        r"오류 상태에 대한 구체적인 오류 메시지",
        r"오류|실패|안 되는 이유|해결 방법",
    ),
    Rule(
        "펼침 상태",
        r"접혀|펼쳐|펼[치칠]|아코디언",
        r"아코디언의 확장 상태를 나타내는 아이콘",
        r"화살표|아이콘|펼침|접힘",
    ),
    Rule(
        "진행 단계",
        r"몇 단계|현재 단계|어느 단계|진행 단계|단계 표시",
        r"현재 단계를 명확하게 인지할 수 있도록",
        r"단계|진행률|진행 상황",
    ),
    Rule(
        "비밀번호 표시",
        r"비밀번호.{0,18}(?:가려|표시|볼 수 없|마스킹|숨겨|안 보|보기)",
        r"비밀번호를 표시할 수 있는 옵션",
        r"표시|보이기|보기|숨기기",
    ),
    Rule(
        "검색어 도움",
        r"검색(?:어|창|칸).{0,18}(?:예시|입력|무엇|어떤|뭘|힌트)",
        r"검색어 입력 도움을 제공",
        r"검색어|예시|입력 도움|자동완성",
    ),
    Rule(
        "체크 상태",
        r"(?:체크|선택 상자).{0,16}(?:상태|색상|구분)",
        r"체크박스의 선택 상태를 색상",
        r"상태|표시|아이콘|테두리",
    ),
    Rule(
        "로그인 오류",
        r"로그인.{0,15}(?:오류|에러|실패).{0,16}(?:이유|무엇|명확|헷갈)",
        r"오류 메시지는 명확하고 간결하게",
        r"안내|오류|메시지",
    ),
    Rule(
        "오류 피드백",
        RECOVERY,
        r"오류가 발생했을 때 즉각적인 메시지|오류정보는 단순히",
        r"실패|오류|대안|대신|대체|불가|다시 시도|해결|불러오기|사용할 수 없",
    ),
    Rule(
        "선택 전 단서",
        CHOICE,
        r"선택값이 없을 때 Trigger에 표시되는 Placeholder",
        r"미선택|선택 전|기본 문구|안내 문구|선택.{0,14}(?:명시|표시|알려|보여|입력|적어|"
        r"제공)|플레이스홀더|placeholder|자리표시|"
        r"(?:빈|비어 있|선택 전).{0,36}무엇을 고르는지.{0,10}보이게|"
        r"(?:비어 있|선택값이 없|선택 전).{0,44}선택[’'”].{0,28}(?:보이|드러나|표시)",
    ),
    Rule(
        "선택 항목 이름",
        r"(?:선택|고를|골라|시간|옵션).{0,26}(?:무엇을 선택|뜻|의미|레이블|라벨|구분|"
        r"입력 전|선택인지|무슨 값)|무엇을 선택",
        r"모든 셀렉트에는 레이블|Select는 항상.{0,45}Label과 함께",
        r"레이블|라벨|항목명|필드명|제목|이름",
    ),
    Rule(
        "선택지 길이",
        r"(?:선택 목록|옵션|선택지|드롭다운|셀렉트|목록에서 고르)"
        r".{0,22}(?:잘[리려림]|길어|생략|말줄임)",
        r"옵션 텍스트(?:는|를).{0,65}(?:적절한 길이|간결하게)",
        r"너비|폭|간결|줄여|길이|축약",
    ),
    Rule(
        "선택지 순서",
        r"(?:목록|선택지|옵션).{0,23}(?:순서|찾기 어렵|찾지 못|정렬|뒤섞)",
        r"목록의 순서는 사용자가 옵션을 훑는",
        r"순서|정렬|배열",
    ),
    Rule(
        "입력 목적",
        WHY,
        r"입력이 필요한 이유를 명확하게 설명|입력.{0,10}필요한 이유를 설명",
        r"수집|사용 목적|입력 목적|이용 목적|이유|용도|쓰이는",
    ),
    Rule(
        "전화번호 종류",
        r"(?:연락처|전화번호|휴대폰 번호).{0,20}(?:유형|종류|구분|레이블|라벨|무슨|어떤|"
        r"누구)|(?:무슨|어떤|누구).{0,12}(?:번호|연락처)",
        r"전화번호 입력 필드에 명확한 레이블|입력해야 하는 전화번호의 유형",
        r"전화번호|휴대폰|휴대전화|연락처",
    ),
    Rule(
        "입력 이름",
        r"(?:칸|입력|항목).{0,20}(?:무엇|뜻|구분|예시|혼동|레이블|라벨|조건|필요성|"
        r"안내 부족)|(?:무엇|어떤 값|뭘).{0,12}(?:입력|적어|넣어)|비밀번호.{0,12}재입력",
        r"모든 텍스트 입력 필드에는 레이블|모든 텍스트 영역에는 레이블",
        r"레이블|라벨|항목명|필드명|입력칸.{0,14}이름",
    ),
    Rule(
        "입력 이름 유지",
        r"(?:예시|힌트|플레이스홀더|자리표시|안내 문구).{0,24}"
        r"(?:사라|없어|가려|혼동|헷갈|구분|모르)|"
        r"(?:입력|쓰|적).{0,15}(?:라벨|레이블|항목명|안내).{0,10}(?:사라|없어|가려)",
        r"플레이스홀더가 레이블이나 도움말의 대체",
        r"(?:레이블|라벨|항목명|필드명).{0,26}(?:유지|계속|고정|별도|따로|항상|남겨)|"
        r"(?:별도|따로|고정|항상).{0,16}(?:레이블|라벨|항목명|필드명)",
    ),
    Rule(
        "선택 후 이름 유지",
        r"(?:선택한|선택값|선택 후|고른|선택하고).{0,28}(?:무슨|뜻|무엇|역할|어떤 값|헷갈|구분)",
        r"Trigger의 Placeholder로 Field의 Label을 대체할 수 없",
        r"(?:레이블|라벨|항목명|필드명).{0,22}(?:유지|별도|계속|고정|남겨|항상)",
    ),
    Rule(
        "입력 길이 한도",
        r"(?:글자|글씨|문자|입력).{0,16}(?:몇 자|몇자|자 수|글자수|글자 수|제한|최대 길이)|"
        r"몇 자까지",
        r"입력 가능한 글자 수에 제한이 있는 경우 사용자에게 글자 수 정보를 제공",
        r"(?:글자 수|글자수|최대.{0,6}자|남은 글자|입력 한도).{0,22}(?:표시|제공|알려|보여|안내)",
    ),
    Rule(
        "선택 즉시 제출 방지",
        r"(?:셀렉트|선택|고르|골랐|바꾸).{0,24}(?:자동|바로|곧바로|즉시).{0,10}(?:제출|전송)",
        r"셀렉트의 값을 변경하였을 때 폼이 제출되어서는 안 된다",
        r"(?:별도|따로|명시적|직접|확정).{0,25}(?:제출|전송|확인 버튼)|"
        r"(?:제출|전송|확인) 버튼.{0,15}(?:누른|눌렀|클릭|선택)",
    ),
    Rule(
        "사전 도움",
        r"(?:등록|신청|진행|시작|설정|제출).{0,42}(?:어디서|어디로|어디부터|무엇부터|뭘 먼저|"
        r"먼저 해야|다음 순서|다음에 뭘|뭐를 먼저|순서가|다음 조작).{0,25}"
        r"(?:모르|헷갈|어렵|어려|막혔|보이지 않|불분명|혼란|확실하지 않|한 번 더 눌러)|"
        r"(?:먼저|사전).{0,24}(?:해야|필요).{0,18}(?:알아차|알기 어렵|몰랐|늦게 알|헷갈)",
        r"사용자가 문제에 직면하기 전에 필요한 도움을 받을 수 있도록",
        r"(?:시작|진행|입력|등록|신청|제출|버튼|항목|화면).{0,30}(?:전에|옆|아래|위에|상단|먼저)"
        r".{0,32}(?:도움말|설명|안내|해야 할|알려|보여)|"
        r"(?:위에|아래에|옆에|문구에|상단에).{0,38}(?:먼저|필요|불가한 이유).{0,30}"
        r"(?:보이|보여|안내|알려|드러내)",
    ),
    Rule(
        "진행 상황",
        r"(?:로딩|불러오|처리 중|전송 중|업로드 중).{0,24}"
        r"(?:기다|오래|끝나|언제|멈춘|멈췄|진행률|진행 상황)",
        r"로딩이 진행 중임을 지속적으로 알리고",
        r"(?:진행률|진행 상황|진행 표시|로딩 상태|진행 바).{0,20}(?:보여|제공|표시|알려)",
    ),
    Rule(
        "로딩 실패 복구",
        r"(?:로딩|불러오|불러올).{0,20}(?:실패|오류|에러|수 없)",
        r"로딩에 실패한 경우, 사용자에게 무엇이 잘못되었는지",
        r"(?:실패|오류|원인|이유).{0,42}(?:다시 시도|재시도|해결|다음 행동|대안)",
    ),
    Rule(
        "쉬운 용어",
        r"(?:전문 용어|전문용어|업계 용어|생소한 표현|어려운 용어|낯선 용어)|"
        r"(?:단어|용어|약어).{0,20}(?:생소|어렵|이해가 안|뜻을 모르)",
        r"전문 용어를 최대한 줄여",
        r"(?:쉬운|쉽게|일상|풀어|익숙한).{0,24}(?:바꿔|설명|표현|적어|교체|작성)",
    ),
    Rule(
        "토스트 중요도",
        r"(?:토스트|잠깐 뜨는 알림|잠시 뜨는 안내).{0,26}(?:놓치|놓쳤|사라|지나|못 봤)",
        r"메시지의 중요도에 따라 토스트 타입을 선택",
        r"(?:중요한|놓치면|필수|중요도).{0,28}(?:강조|고정|유지|표시|눈에 띄)",
    ),
    Rule(
        "경로 예고",
        PATH,
        r"다음 화면을 예상할 수 있는 문장",
        r"(?:누르|선택하|클릭|탭하|다음|저장하).{0,32}(?:이동|열[립리어]|넘어|화면|진입)|"
        r"(?:이동|열리는|다음)\s*화면.{0,24}(?:안내|문구|설명|예고|이름|표시)",
    ),
    Rule(
        "입력 예시 구분",
        guide_matching.EXAMPLE_VALUE,
        r"플레이스홀더 텍스트가 인라인 텍스트로 제공되어야",
        r"(?:예시|예제|플레이스홀더).{0,24}(?:아래|밖|옆|인라인|도움말)"
        r".{0,16}(?:옮|표시|제공|배치|보여)",
    ),
    Rule(
        "버튼 이름",
        r"(?:버튼|아이콘|눌러|누르).{0,18}(?:예측|목적|뜻|의미|모호|무엇|어디|결과|동작|"
        r"기능|어떤)|무슨 버튼|어떤 버튼|버튼 이름|" + guide_matching.ACTION_CHOICE,
        r"버튼의 텍스트 레이블은 버튼을 통해 실행되는 기능",
        r"버튼|문구|이름|레이블|라벨",
    ),
    Rule(
        "링크 이름",
        r"자세히\s*보기|링크.{0,15}(?:목적|어디|이동|모호|헷갈)|" + guide_matching.DESTINATION,
        r"링크 레이블은 연결된 목적지",
        r"레이블|링크|이름|목적지|문구",
    ),
    Rule(
        "처리 결과",
        FEEDBACK,
        r"사용자 액션의 결과를 먼저|feedback is used when the user has executed",
        r"결과|성공|처리|완료|메시지|반영|전송|발송|저장됨",
    ),
    Rule(
        "검색 결과 없음",
        r"검색.{0,16}(?:없|0건|안 나|안 뜨)|재검색",
        r"검색 결과가 없는 경우.{0,32}대안",
        r"검색|다시|추천|대안",
    ),
    Rule(
        "탭 구분",
        r"탭.{0,18}(?:헷갈|선택|구분|활성)|선택.{0,10}탭",
        r"탭의 선택 상태를 색상",
        r"색상|밑줄|테두리|굵게|선택 표시",
    ),
    Rule(
        "조작 영역",
        r"잘못 눌|터치.{0,15}(?:작|영역)|버튼.{0,12}(?:작아|작고|작음|좁|누르기)",
        r"버튼을 적절한 크기로|클릭, 터치 영역을 정교하게",
        r"크기|영역|넓혀|확대|키워",
    ),
    Rule(
        "색상 구분",
        r"색상|대비|회색|흐려|흐리|색깔",
        r"색상만으로 정보를 전달하지|텍스트와 배경 간의 명도 대비",
        r"색상|대비|색깔|아이콘|명도",
    ),
    Rule(
        "크기",
        r"글자|글씨|폰트|글꼴|(?:안내|표시|문구).{0,9}작[게아음]",
        r"계층에 맞는 글자 크기|글자 크기.{0,18}작게",
        r"글자|글씨|폰트|글꼴|텍스트 크기|(?:라벨|레이블|문구).{0,10}(?:크게|키워|확대)",
    ),
)


def intents(note: str) -> tuple[str, ...]:
    """진단 문장과 개선안이 개입하기 전에 한 관찰의 근거 범위를 정한다."""
    found = tuple(r.name for r in RULES if re.search(r.observation, note, re.I))
    # 회색 입력칸은 관찰 단서다. 수정 방법을 찾는 발언만으로 대비나 이동 문제를 단정하지 않는다.
    if re.search(r"(?:어디(?:서|에서|를).{0,12}|못\s*)(?:고치|수정|바꾸|편집)", note):
        if not re.search(r"대비|읽기|잘 안 보|구분|색상만|흐려", note):
            found = tuple(n for n in found if n != "색상 구분")
        if not re.search(r"다음 화면|어디로|이동|열리", note):
            found = tuple(n for n in found if n != "경로 예고")
    if "입력 예시 구분" in found:
        return ("입력 예시 구분",)
    if "필수 구분" in found and re.search(r"별표|필수\s*표시|\* 표시", note):
        return ("필수 구분", "필수 표시")
    if re.search(r"안 채운 표시|미입력 표시|비어 있.{0,6}표시", note):
        found = tuple(n for n in found if n != "비밀번호 표시")
    if "미등록" in note and not re.search(r"선택|고르|고를|옵션|목록", note):
        found = tuple(n for n in found if n != "선택 전 단서")
    # 실패가 명시된 제출이나 최초 빈 목록에 성공 알림 가이드를 붙이지 않는다.
    if re.search("다시 골라|초기값|기본값|다르게 선택|맞지 않|안 맞", note):
        found = tuple(n for n in found if n not in {"선택 전 단서", "선택 항목 이름"})
    if "다음 단계" in note and not re.search(
        r"헷갈|어렵|모르|모호|어디|안 보|보이지 않|혼동|불분명", note
    ):
        found = tuple(n for n in found if n != "경로 예고")
    if re.search(r"지도|위치|좌표", note) and not re.search(
        r"다음 화면|어디로 이동|열리|화면으로|메뉴|누르면", note
    ):
        # 현재 지도에서 찍을 지점이 모호한 것은 다음 화면의 목적지 혼동과 다르다.
        found = tuple(n for n in found if n != "경로 예고")
    if re.search(r"미등록|미선택|기본값", note):
        found = tuple(n for n in found if n not in {"처리 결과", "입력 이름"})
    if "키보드" in note and "초점" in note:
        return ()
    if "오류 위치" in found:
        return tuple(
            n
            for n in found
            if n
            in {"오류 위치", "오류 설명", "오류 항목 명시", "필수 구분", "필수 표시", "입력 보존"}
        )
    if re.search(r"(?<!\d)0(?:개|건|명|으로|이|인|만|\))|빈 목록|아직.{0,8}(?:전|안 된)", note):
        found = tuple(n for n in found if n != "처리 결과")
    if "로딩 실패 복구" in found:
        return ("로딩 실패 복구",)
    if "오류 피드백" in found:
        found = tuple(n for n in found if n != "처리 결과")
    if (
        re.search(r"글자|글씨|글꼴|폰트|(?:안내|표시|문구).{0,6}작[게아음]", note)
        and "크기" in found
    ):
        if "입력 길이 한도" in found:
            return ("입력 길이 한도",)
        return tuple(n for n in found if n in {"색상 구분", "크기"})
    if "입력 목적" in found:
        return ("입력 목적",)
    if "검색 결과 없음" in found:
        return ("검색 결과 없음",)
    return found


def _control_intents(note: str, element: str) -> tuple[str, ...]:
    """실제 조작 대상의 문구를 인용하며 동작을 오해한 경우만 버튼 이름으로 연결한다."""
    topics = intents(note)
    if topics and set(topics) != {"처리 결과"}:
        return topics
    match = re.search(
        r"""[‘“'"]([^’”'"\n]{2,45})[’”'"](?:이?라고|라서|라니)"""
        r".{0,36}(?:(?:이미|벌써).{0,10}(?:끝난|된|완료된)\s*줄|"
        r"(?:고를|선택할|불러올|열|첨부할|저장할)\s*수\s*있는(?:\s*건)?지.{0,14}(?:헷갈|모르|애매))",
        note,
    )
    if not match:
        return topics
    label = " ".join(match[1].split())
    if any(
        label in " ".join(line.split()) and re.search(r"\[버튼\]|\[클릭\]|클릭하여|누르기", line)
        for line in element.splitlines()
    ):
        return ("버튼 이름",)
    return topics


@lru_cache(maxsize=1)
def catalogue(index):
    """공개 문서만 색인한다. 인용 단위는 사용자에게 제공할 수 있는 지침 문장이다."""
    from app.services import uiux_rag

    groups = {r.name: [] for r in RULES}
    originals = {}
    for chunk in index.chunks:
        if not uiux_rag.design_material(chunk):
            continue
        doc = uiux_rag.to_guideline_ref(chunk, REVIEW_GUIDE_EXCERPT)
        originals[doc.id] = doc
        for rule in RULES:
            match = re.search(rule.passage, doc.excerpt, re.I)
            if not match:
                continue
            # PDF의 항목 번호와 마크다운 불릿만 제외하고 실제 한 문장을 그대로 보존한다.
            start = max(doc.excerpt.rfind(mark, 0, match.start()) for mark in (". ", "? ", "! "))
            start = start + 2 if start >= 0 else 0
            stop = re.search(r"[.?!](?:\s|$)", doc.excerpt[match.end() :])
            if not stop:
                continue
            sentence = doc.excerpt[start : match.end() + stop.start() + 1]
            sentence = re.sub(r"^(?:\d{2}\s+|[-*]\s+|(?:상호작용 가이드라인\s+)+)", "", sentence)
            if rule.name == "입력 예시 구분":
                sentence = sentence.removeprefix("그러나 이 경우에도 ")
            if rule.name == "크기" and "글자 스케일(" in sentence:
                sentence = sentence[sentence.index("글자 스케일(") :]
            groups[rule.name].append(doc.model_copy(update={"excerpt": sentence}))
    return originals, groups


# 명시적인 UI 제어와 속성이 함께 관찰된 경우에는 개별 지침 문구를 미리 알지 못해도
# 검색할 수 있다. 예를 들어 라디오 버튼의 키보드 초점과 색상 표현은 별개다.
COMPONENTS = (
    "라디오 버튼",
    "체크박스",
    "토글 스위치",
    "페이지네이션",
    "캐러셀",
    "아코디언",
    "탭",
    "모달",
    "팝오버",
    "툴팁",
    "메인 메뉴",
    "사이드 메뉴",
    "링크",
    "스크린 리더",
    "검색어",
    "첨부파일",
    "파일 업로드",
    "슬라이더",
    "날짜 입력",
    "표",
    "본문",
    "배너",
)
FACETS = (
    "키보드 초점",
    "키보드",
    "자동 재생",
    "이전 화면",
    "현재 화면",
    "탐색 순서",
    "선택 상태",
    "접근 가능한 이름",
    "확장 상태",
    "텍스트 레이블",
    "스크롤",
    "재생 시간",
    "일시 정지",
    "대체 텍스트",
    "명도 대비",
    "줄 간격",
    "글자 크기",
    "닫기 버튼",
    "최대 개수",
    "파일 크기",
    "검색 범위",
    "정렬 순서",
    "진행 상태",
)
INSTRUCTION = re.compile(r"(?:한다|않는다|있도록 한다|해야 한다|합니다|하세요|주세요)\.$")


def _traits(text, terms):
    return {word for word in terms if re.search(r"(?<![가-힣])" + re.escape(word), text)}


def explicit_topic(doc):
    components = _traits(doc.title, COMPONENTS)
    facets = _traits(doc.excerpt, FACETS)
    if components and facets:
        return " · ".join(sorted(components) + sorted(facets))
    return doc.title


def align(docs):
    return guide_alignment.plan(docs, RULES, explicit_topic)


def _parallel(doc, note, steps=()):
    """순위만으로 인용하지 않고 한 문장에서 제어 종류와 쟁점을 모두 확인한다."""
    if not INSTRUCTION.search(doc.excerpt) or "피해야 할 사례" in doc.excerpt:
        return False
    components = _traits(note, COMPONENTS) & _traits(doc.title, COMPONENTS)
    facets = _traits(note, FACETS) & _traits(doc.excerpt, FACETS)
    if not components or not facets:
        return False
    if "키보드 초점" in note and "키보드 초점" not in facets:
        return False
    return not steps or any(
        components & _traits(step, COMPONENTS) and facets & _traits(step, FACETS) for step in steps
    )


def explicit_candidates(index, note, element, limit):
    if not _traits(note, COMPONENTS) or not _traits(note, FACETS):
        return []
    originals, _ = catalogue(index)
    result = []
    for chunk in index.search(note, top_k=limit * GUIDE_POOL_FACTOR, diversify_sources=False):
        doc = originals.get(chunk["id"])
        if doc is None or not guide_matching.compatible(doc.title, f"{element} {note}"):
            continue
        # 첫 지침만 허용한다. 본문 예시나 스크린샷 설명을 단독 규칙으로 끌어오지 않는다.
        first = re.split(r"(?<=[.!?])\s+", doc.excerpt, maxsplit=1)[0]
        ref = doc.model_copy(update={"excerpt": re.sub(r"^\d{2}\s+", "", first)})
        if _parallel(ref, note):
            result.append(ref)
    return result


def retrieve(index, ranked, element, notes, limit, *, include_alternatives=False):
    """공통 주제의 원문을 먼저 찾고, 동일 적용 조건 안에서 검색 순위를 활용한다."""
    if limit <= 0:
        return []
    _, groups = catalogue(index)
    # 발언 경계를 가로질러 문맥이 합성되지 않게 한다.
    texts = notes.splitlines()
    observed = {line: _control_intents(line, element) for line in texts}
    names = {name for topics in observed.values() for name in topics}
    positions = {d.id: i for i, d in enumerate(ranked)}
    selected = []
    for line in texts:
        if "오류 위치" in observed[line]:
            continue
        for candidate in explicit_candidates(index, line, element, limit):
            if guide_alignment.in_scope(candidate, f"{element} {line}"):
                selected.append(candidate)
    for rule in RULES:
        if rule.name not in names:
            continue
        pool = sorted(groups[rule.name], key=lambda d: positions.get(d.id, len(positions)))
        for doc in pool:
            if not any(
                rule.name in observed[line]
                and guide_matching.compatible(doc.title, f"{element} {line}")
                and guide_alignment.in_scope(doc, f"{element} {line}")
                for line in texts
            ):
                continue
            selected.append(doc)
    # 먼저 상충 여부를 확인한다. 한 회사의 문서가 먼저 검색됐다는 이유로 채택하지 않는다.
    if include_alternatives:
        return selected
    plans = [p for p in align(selected) if not p.conflict]
    return [p.sources[0] for p in plans][:limit]


RENAME = re.compile(
    r"""[‘“'"]([^’”'"]{2,60})[’”'"](?:을|를).{0,28}?[‘“'"]([^’”'"]{2,60})[’”'"]"""
    r"으?로\s*(?:바꾸|바꿔|변경|교체)"
)


def button_rename(step, element):
    """실제 버튼의 이전·이후 문구만 추출한다. 이어지는 아이콘·저장 방식 변경은 인용 범위 밖이다."""
    change = RENAME.search(step)
    if not change or re.match(r"\s*하?지\s*(?:않|말|마)", step[change.end() :]):
        return ""
    old = " ".join(change[1].split())
    new = " ".join(change[2].split())
    visible = re.sub(r"^\[(?:버튼|클릭)\]\s*", "", element).splitlines()
    if not visible or not new or old == new or old != " ".join(visible[0].split()):
        return ""
    return f"버튼 이름 · ‘{old}’ → ‘{new}’"


def verified(ref, note: str, element: str = "", steps=()) -> bool:
    """문서의 동일성, 원문 범위, 관찰 맥락, 실제 변경 지시를 모두 요구한다."""
    from app.services import uiux_rag

    if not getattr(ref, "id", None) or not ref.excerpt or ref.excerpt.endswith("…"):
        return False
    try:
        originals, groups = catalogue(uiux_rag.get_index())
    except (OSError, ValueError, KeyError, TypeError):
        return False
    doc = originals.get(ref.id)
    if doc is None or ref != doc.model_copy(update={"excerpt": ref.excerpt}):
        return False
    if not guide_matching.compatible(doc.title, f"{element} {note}"):
        return False
    if not guide_alignment.in_scope(ref, f"{element} {note}"):
        return False
    if not guide_alignment.supported_terms(ref, steps):
        return False
    names = _control_intents(note, element)
    if "오류 위치" not in names and _parallel(ref, note, steps):
        first = re.split(r"(?<=[.!?])\s+", doc.excerpt, maxsplit=1)[0]
        if ref.excerpt == re.sub(r"^\d{2}\s+", "", first):
            return True
    for rule in RULES:
        if rule.name not in names or not re.search(rule.passage, ref.excerpt, re.I):
            continue
        if not any(
            d.id == ref.id
            and (d.excerpt.endswith(ref.excerpt) or d.excerpt in ref.excerpt)
            and ref.excerpt in doc.excerpt
            for d in groups[rule.name]
        ):
            continue
        if guide_alignment.contradicts(rule.name, steps):
            return False
        if not steps:
            return True
        if rule.name == "오류 위치":
            return guide_alignment.error_focus_matches(steps)
        for step in steps:
            if rule.name == "버튼 이름" and RENAME.search(step):
                if button_rename(step, element):
                    return True
                continue
            if rule.name == "입력 목적" and not re.search(
                r"이유|목적|용도|쓰이는|사용처|필요성.{0,12}(?:설명|안내)", step
            ):
                continue
            change = re.search(rule.change, step, re.I)
            if not change:
                continue
            if rule.name == "버튼 이름" and not re.search(
                r"동사형|이름|문구|레이블|라벨|명칭|텍스트|"
                r"""[‘“'"][^’”'"]+[’”'"]으?로\s*(?:변경|교체|바꾸|바꿔)|"""
                r"""[‘“'"][^’”'"]+(?:기|세요)[’”'"]\s*버튼을?\s*(?:제공|표시|배치|추가)""",
                step,
            ):
                continue
            if rule.name == "링크 이름" and not re.search(
                r"이름|제목|텍스트|레이블|라벨|문구|표현|명칭|[‘“'\"][^’”'\"]+[’”'\"]", step
            ):
                continue
            # 동일한 낱말을 포함해도 지침을 반대로 적용하는 변경은 기각한다.
            if rule.name != "입력 보존" and re.search(
                r"하지\s*(?:않|말|마)|없애|제거|삭제|숨기|생략", step[change.start() :]
            ):
                continue
            return True
    return False
