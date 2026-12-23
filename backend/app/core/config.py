"""설정과 상수. 매직 넘버는 여기에만 선언한다."""

import os
import sys
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# 저장소 루트의 .env (backend/app/core/config.py 기준 세 단계 위)
ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    database_url: str = "postgresql+asyncpg://personalab:password@localhost:5432/personalab"

    llm_provider: Literal["gemini", "openai"] = "gemini"
    llm_api_key: str = ""
    llm_model: str = ""
    llm_max_retries: int = 3
    llm_timeout: int = 30
    llm_max_output_tokens: int = 900
    allow_persona_transmission: bool = False
    # auto: 모델 키와 카드 전송 허용이 모두 있을 때만 LLM, 아니면 규칙 기반(비용 없음). llm/rule로
    # 고정할 수도 있다
    agent_engine: Literal["auto", "llm", "rule"] = "auto"
    # 규칙 기반 탐색도 실제 에이전트처럼 천천히 보이도록 판단마다 잠깐 "생각하는 시간"을
    # 둔다(밀리초, 0이면 끔)
    rule_step_delay_ms: int = 1800
    # 브라우저 탐색을 동시에 돌리는 사람 수(각자 브라우저를 따로 연다). 1이면 한 명씩
    run_concurrency: int = 4
    browser_run_profile: Literal["standard", "sol-lite1"] = "standard"
    sol_lite_estimate_stop_usd: float = Field(default=8.0, gt=0, allow_inf_nan=False)
    # 기존 HEURISTIC_EVAL 설정은 두 후속 분석 단계의 공통 스위치로 유지한다.
    heuristic_eval: bool = True

    figma_access_token: str = ""

    max_turns: int = 10
    panel_size: int = 100
    dev_panel_size: int = 20
    dev_max_turns: int = 3

    local_tools_enabled: bool = False
    # 운영자가 환경변수로만 지정하는 '샌드박스' 주소(쉼표로 구분, 예: http://127.0.0.1:3000,http://127.0.0.1:8100).
    # 이 주소는 내부 주소 검사를 건너뛰고, 이 주소로 가는 POST 등 데이터 변경 요청도 허용한다.
    # 그 밖의 주소는 지금처럼 모두 차단한다. 테스트 전용 데이터가 있는 자기 앱에만 쓴다
    sandbox_origins: str = ""
    event_export_dir: Path = ENV_FILE.parent / "exports"
    personalab_upload_synthetic_profiles: bool = False
    run_mode: str = "live"
    auth_allowed_origins: list[str] = [
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    ]
    auth_cookie_secure: bool = False

    @model_validator(mode="after")
    def check_browser_provider(self):
        if "llm_provider" not in self.model_fields_set and self.llm_api_key.startswith("sk-"):
            self.llm_provider = "openai"
        if self.browser_run_profile == "sol-lite1" and self.llm_provider != "openai":
            raise ValueError("sol-lite1 requires LLM_PROVIDER=openai")
        return self


SOL_LITE_MODEL = "gpt-6.2-sol"
SOL_LITE_TIMEOUT = 75
SOL_LITE_OUTPUT_FLOOR = 1800
SOL_LITE_REASONING = "low"
# 보관한 실험의 추정식. 단위는 토큰당 백만분의 1달러이며 청구서 금액과 다를 수 있다.
SOL_INPUT, SOL_CACHED, SOL_WRITE, SOL_OUTPUT = 2, 0.1, 2.5, 10

settings = Settings()

EVENT_ENDPOINT = "https://personalab-collector-73742222823.asia-northeast3.run.app/v1/runs"
EVENT_RETRY_SECONDS = 60
EVENT_TIMEOUT_SECONDS = 100
EVENT_MAX_BYTES = 8 * 1024 * 1024
EVENT_KEY_LENGTH = 43

AUTH_COOKIE = "personalab_session"
AUTH_SESSION_SECONDS = 60 * 60 * 24 * 7
AUTH_PASSWORD_MIN = 4
AUTH_PASSWORD_MAX = 128
AUTH_HASH_MEMORY = 19456
AUTH_HASH_TIME = 2
AUTH_HASH_PARALLELISM = 1
AUTH_TOKEN_BYTES = 32
AUTH_RATE_WINDOW_SECONDS = 60
AUTH_RATE_MAX_ATTEMPTS = 10

_RELATIVE_TRAIT_GRADES = ("낮음", "중간", "높음")
AUDIENCE_TRAIT_OPTIONS = {
    "learning_ease": _RELATIVE_TRAIT_GRADES,
    "information_verification": _RELATIVE_TRAIT_GRADES,
    "online_transaction_familiarity": _RELATIVE_TRAIT_GRADES,
    "privacy_concern": (1, 2, 3, 4, 5),
    "generative_ai_familiarity": ("이용", "앎", "들어봄", "모름"),
    "digital_skills": ("낮음", "중간", "충분"),
    "help_availability": _RELATIVE_TRAIT_GRADES,
    "novelty": _RELATIVE_TRAIT_GRADES,
}


# ── 이탈 이유 카테고리 (계획서 8-5) ─────────────────────────────
# ⚠️ 6주차 이후 변경 금지. AI 이탈 / 실제 참가자 이탈 / 리뷰 라벨링 세 곳 공용.
DROP_REASONS: tuple[str, ...] = (
    "UNCLEAR_PURPOSE",
    "TOO_MANY_STEPS",
    "PRIVACY",
    "PRICE",
    "TRUST",
    "FEATURE_MISSING",
    "SWITCHING_COST",
    "NAVIGATION_LOST",
)

# Agent Loop 강제 종료 표시 (계획서 8-2). 카테고리가 아니므로 이탈 이유 집계에서 제외한다.
DROP_REASON_MAX_TURNS = "MAX_TURNS"

# 리뷰 라벨링 전용 '해당 없음' (계획서 11-3). 순위 대조에서 제외한다.
LABEL_OTHER = "OTHER"

ACT_LOG_DROP_REASONS: tuple[str, ...] = (*DROP_REASONS, DROP_REASON_MAX_TURNS)
BENCHMARK_CATEGORIES: tuple[str, ...] = (*DROP_REASONS, LABEL_OTHER)

# ── 열거값 ────────────────────────────────────────────────────
RUN_MODES: tuple[str, ...] = ("ask", "act")
PARTICIPANT_TYPES: tuple[str, ...] = ("ai", "real")
PARTICIPANT_AI = PARTICIPANT_TYPES[0]
BENCHMARK_GROUPS: tuple[str, ...] = ("calib", "eval")

STUDY_STATUS_DEFAULT = "draft"
RUN_STATUS_DEFAULT = "pending"
RUN_STATUS_RUNNING = "running"
RUN_STATUS_DONE = "done"
RUN_STATUS_FAILED = "failed"

# 결과 스냅샷 (models/run.py RunReport)
REPORT_OUTCOMES = ("done", "cancelled", "failed")
# build_results 의 묶음 규칙이 바뀌면 올린다. 저장된 보고서는 당시 버전 그대로 보존한다
REPORT_RULES_VERSION = 1
# 규칙 기반 탐색이 남기는 이유 문장의 머리말. 보고서가 판단 엔진을 구분할 때 쓴다(DB 스키마를 바꾸지
# 않기 위해)
RULE_REASON_PREFIX = "규칙 기반 탐색"
RULE_ENGINE_INTERVIEW_NOTICE = (
    "지금은 AI 호출 없이 동작하는 모드라 인터뷰는 저장된 기록 조회만 제공합니다."
)
INVITE_STATUS_DEFAULT = "pending"

# ── Ask 응답 범위 (계획서 7-2) ───────────────────────────────
USAGE_INTENTION_RANGE = (1, 5)
MAX_WTP = 1_000_000  # Q6 월 지불 의향 상한 (원). 이상치 차단용

# ── LLM 호출 (services/llm.py) ─────────────────────────────────
# 무료 티어 모델. 한도는 https://aistudio.google.com/rate-limit. .env 의 LLM_MODEL 로 교체
LLM_DEFAULT_MODEL = "gemini-3.5-flash-lite"
OPENAI_DEFAULT_MODEL = SOL_LITE_MODEL
OPENAI_API_BASE = "https://api.openai.com/v1"
OPENAI_RETRY_WAIT_SEC = 2
OPENAI_TRUNCATION_RETRY_TOKENS = 1800  # 기본 한도에서 잘렸을 때만 재시도 여유를 준다.
LLM_RATE_LIMIT_WAIT_SEC = 30  # 429 면 쉬었다 재시도. 재시도 2번이면 분당 한도 창을 넘긴다
LLM_SERVER_BUSY_WAIT_SEC = 10  # 503 과부하 등 서버 쪽 오류
LLM_IMAGE_TYPES: tuple[str, ...] = ("image/png", "image/jpeg", "image/webp", "image/gif")

# ── 휴리스틱 평가 (services/heuristic.py) ──────────────────────
# 닐슨 10대 사용성 휴리스틱(NN/G, 1994)을 이 서비스의 입력(화면 문구·요소·행동 기록)에 맞게 8개로
# 통합했다(팀 결정). 5(오류 예방)+9(오류 인식·복구), 7(유연성·효율성)+10(도움말). 키의 번호는 닐슨
# 원본 번호다. 한국어 이름과 설명은 팀의 풀이이며, 설명은 평가 프롬프트에 그대로 들어간다.
# 이탈 이유 8개(DROP_REASONS)는 이 기준과 별개이며 바꾸지 않는다.
HEURISTIC_PROMPT_REV = "log-nn-v0.3"  # 프롬프트·기준 문구·기록 표기를 바꾸면 올린다
HEURISTIC_CRITERIA: dict[str, tuple[str, str]] = {
    "h1": (
        "현재 상태 안내",
        "지금 어디까지 왔는지, 내가 한 일이 어떻게 됐는지 화면이 알려 주는가. "
        "확인할 것: 진행 단계 표시(예: 2/4), 누른 뒤의 완료·저장 문구. 이런 안내가 없으면 나쁨.",
    ),
    "h2": (
        "익숙한 표현 사용",
        "화면의 말이 이 사람에게 익숙한 말인가. "
        "확인할 것: 어려운 전문용어, 영어, 줄임말, 이 사람이 모를 만한 표현. 쉬운 말이면 좋음.",
    ),
    "h3": (
        "자유로운 되돌리기",
        "잘못 눌러도 빠져나오거나 되돌릴 수 있는가. "
        "확인할 것: 뒤로·이전·취소 버튼, 건너뛰기, 다른 길로 나가는 링크.",
    ),
    "h4": (
        "일관성과 표준 준수",
        "같은 것은 같은 모양과 말로 되어 있고, 흔한 앱처럼 쓰는가. "
        "확인할 것: 다음·완료 같은 흔한 버튼 문구, 필수·선택 표시 방식이 화면마다 같은지, "
        "가입 뒤 완료 화면.",
    ),
    "h5_9": (
        "오류 예방과 복구 지원",
        "실수하기 전에 막아 주고, 실수하면 고치는 법을 알려 주는가. "
        "확인할 것: 필수·선택 표시, 제출 전 확인 단계, 입력 예시. 오류 안내 문구는 기록에 오류 "
        "화면이 있을 때만 판단하고, 없으면 그 부분은 판단하지 않는다(나쁨으로 쓰지 않는다).",
    ),
    "h6": (
        "기억보다 인식",
        "외우지 않고 화면만 봐도 할 수 있는가. "
        "확인할 것: 입력칸마다 이름·안내·예시가 있는지, 글 없이 아이콘만 있는 버튼이 없는지.",
    ),
    "h7_10": (
        "빠른 경로와 도움말 제공",
        "익숙한 사람을 위한 빠른 길과, 막혔을 때 도움받을 길이 있는가. "
        "확인할 것: 간편 로그인, 건너뛰기, 도움말·문의·FAQ 링크.",
    ),
    "h8": (
        "간결한 화면 구성",
        "지금 필요한 것만 보여 주는가. "
        "확인할 것: 한 화면의 입력칸·선택지 수, 목표와 상관없는 문구나 입력. "
        "색·배치·글자 크기는 입력에 없으면 판단불가.",
    ),
}
HEURISTIC_LABELS: tuple[str, ...] = ("좋음", "보통", "나쁨", "판단불가")
HEURISTIC_NOT_JUDGED = HEURISTIC_LABELS[3]
HEURISTIC_IMPORTANCE: tuple[str, ...] = ("높음", "중간", "낮음")
HEURISTIC_COMPLETE: tuple[str, ...] = ("예", "아니오")
HEURISTIC_SCREEN_COMMENTS = (1, 3)  # 화면별 한마디 개수 (최소, 최대)
HEURISTIC_MIN_REASON_CHARS = 8  # 완주 이유 최소 글자 수. 코드만 쓴 응답은 한글 여부로 따로 거른다
HEURISTIC_MAX_OUTPUT_TOKENS = 4000  # 기준 8개 × 4항목 + 완주 + 의견이라 기본 한도(900)보다 길다
HEURISTIC_DESCRIPTION_CHARS = 300  # 화면 문구를 프롬프트에 넣는 최대 글자 수
HEURISTIC_REASON_CHARS = 140  # 행동 이유를 프롬프트에 넣는 최대 글자 수
# 특정 화면이 아니라 흐름 전체를 근거로 댈 때 인정하는 표현
HEURISTIC_FLOW_REFS: tuple[str, ...] = ("전체", "모든 화면", "어느 화면", "자동 집계")
HEURISTIC_ABSENCE_PATTERN = (
    r"없|부족|않|모호|불명확"  # '나쁨'의 근거가 '없다'는 말이면 화면 id 없이 인정
)
# [자동 집계] 줄을 코드로 세기 위한 단어 목록. 버튼·문구에 들어 있으면 해당 요소가 '있다'고 센다
HEURISTIC_EXIT_WORDS: tuple[str, ...] = ("뒤로", "이전", "취소", "닫기", "나가기", "돌아가기")
HEURISTIC_SKIP_WORDS: tuple[str, ...] = ("건너뛰기", "나중에", "다음에 하기", "skip")
HEURISTIC_SOCIAL_WORDS: tuple[str, ...] = (
    "카카오", "네이버", "구글", "Google", "애플", "Apple", "소셜", "간편 로그인", "간편가입",
)  # fmt: skip
HEURISTIC_HELP_WORDS: tuple[str, ...] = ("도움말", "문의", "고객센터", "FAQ", "help", "자주 묻는")
HEURISTIC_PROGRESS_PATTERN = r"\d+\s*/\s*\d+|\d+\s*단계|STEP\s*\d+"  # '2/4', '2단계'
HEURISTIC_INPUT_KINDS: tuple[str, ...] = ("input", "textarea", "select")
# 프롬프트에 이탈 이유의 뜻을 알려 주는 한국어 설명. 키는 DROP_REASONS 와 같아야 한다(테스트로 검사)
HEURISTIC_DROP_REASON_KO: dict[str, str] = {
    "UNCLEAR_PURPOSE": "무슨 앱인지 모르겠다",
    "TOO_MANY_STEPS": "단계·입력 항목이 너무 많다",
    "PRIVACY": "개인정보를 과하게 요구한다",
    "PRICE": "가격이 부담된다",
    "TRUST": "믿기 어렵다",
    "FEATURE_MISSING": "필요한 기능이 없다",
    "SWITCHING_COST": "쓰던 것을 옮기기 번거롭다",
    "NAVIGATION_LOST": "어디로 가야 할지 모르겠다",
}

# ── 리포트 표기 (services/report.py) ───────────────────────────
# 페르소나 표시 ID. 페르소나 데이터에 persona_id 가 없으면 DB 번호로 만든다 (P007)
PERSONA_ID_PREFIX = "P"
PERSONA_ID_WIDTH = 3
# act_logs.turn 은 0부터, 사람이 읽는 턴 번호는 1부터
TURN_NUMBER_OFFSET = 1

# ── act_logs.action 값 ────────────────────────────────────────
# complete / stop은 실행 규칙이, abandon / explored / limited는 조건을 통과한 판단이 남긴다.
ACT_CLICK = "click"
ACT_ABANDON = "abandon"
ACT_COMPLETE = "complete"
ACT_STOP = "stop"
ACT_EXPLORED = "explored"  # 전반 탐색에서 필요한 확인을 마침
ACT_LIMITED = "limited"  # 실행 도구나 환경의 제약으로 중단


PERSONA_TRANSMISSION_BLOCKED = "실제 페르소나 카드의 외부 전송이 보류되어 있습니다."

FIGMA_API_BASE = "https://api.figma.com/v1"
FIGMA_TIMEOUT_SEC = 20
FIGMA_MAX_ATTEMPTS = 3
FIGMA_MAX_SCREENS = 20
FIGMA_MAX_NODES = 50000
FIGMA_MAX_BYTES = 15 * 1024 * 1024
FIGMA_MAX_DESCRIPTION = 6000

INTERVIEW_QUESTION_MAX = 500
INTERVIEW_ANSWER_MAX = 4000
INTERVIEW_HISTORY_LIMIT = 50
INTERVIEW_CONTEXT_LIMIT = 8
LOCAL_CHECK_MAX_TURNS = 3

# 브라우저 기반 UX 탐색의 비용·입력 상한
BROWSER_TIMEOUT_MS = 15000
BROWSER_CONFIRMATION_TIMEOUT_SEC = 12
BROWSER_CONFIRMATION_MAX_CHARS = 240
BROWSER_SCROLL_PX = 600
BROWSER_SCROLL_SETTLE_MS = 200
BROWSER_NOTICE_LIMIT = 4
BROWSER_REMEMBERED_CONTROLS = 6
BROWSER_RECENT_OBSERVATIONS = 3
BROWSER_RUN_MAX_TURNS = 80
# 한 화면에서 AI에게 넘기는 요소 수. 요소 하나가 약 470자라 늘릴수록 호출당 입력이 커진다.
# 60은 근거 없이 정한 값이라 실제 서비스(네이버 168개, Duolingo 86개)를 재 보고 150으로 올렸다
BROWSER_MAX_ELEMENTS = 150
BROWSER_MAX_SELECT_OPTIONS = 80
BROWSER_MAX_TEXT = 6000
BROWSER_MAX_FILES = 100
BROWSER_UPLOAD_BYTES = 8 * 1024 * 1024
BROWSER_LOCAL_PORTS = (3000, 4173, 5173, 8080)
# 로그인한 브라우저 세션을 서버 메모리에 두는 시간(초). DB·디스크에는 저장하지 않는다
BROWSER_SESSION_TTL_S = 3600
BROWSER_LOGIN_SETTLE_MS = 2500


def browser_runtime():
    configured = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if configured:
        return Path(configured)
    bundled = ENV_FILE.parent / ".localtools" / "personalab" / "browsers"
    if any(bundled.glob("chromium*/*/chrome*")):
        return bundled
    if sys.platform == "win32":
        return Path(os.getenv("LOCALAPPDATA", Path.home() / "AppData/Local")) / "ms-playwright"
    if sys.platform == "darwin":
        return Path.home() / "Library/Caches/ms-playwright"
    return Path(os.getenv("XDG_CACHE_HOME", Path.home() / ".cache")) / "ms-playwright"


BROWSER_RUNTIME = browser_runtime()

SITE_SCAN_MAX_PAGES = 20
SITE_SCAN_MAX_DISCOVERED = 200
SITE_SCAN_TIMEOUT_SECONDS = 40
SITE_SCAN_PAGE_TIMEOUT_MS = 5000
# 꼭 확인할 것(한 줄에 하나)과 추가로 알려줄 내용은 페르소나 지시문에 들어간다. 사용자가 자유롭게
# 쓰되 터무니없이 길어지지는 않게 한다
SITE_SCAN_MAX_PRIORITIES = 50
SITE_SCAN_PRIORITY_MAX_CHARS = 300
SCOPE_FOCUS_MAX_CHARS = 4000
SITE_DEFAULT_MAX_TURNS = BROWSER_RUN_MAX_TURNS
# LLM 모드에서 한 화면을 판단할 수 있는 최대 횟수. 되돌아가기·스크롤은 허용하되 같은 화면을 맴도는
# 무한 반복과 비용을 막는다.
BROWSER_MAX_VISITS_PER_SCREEN = 3
SITE_MIN_DISTINCT_TRANSITIONS = 2
# 모델에 보내는 프롬프트·응답 형식을 바꿀 때마다 올린다. 실행 기록에 남겨 회차 비교가 같은 조건인지
# 판단하는 데 쓴다.
# UX 관찰의 차원·방향·심각도. 이탈 사유 8개(DROP_REASONS)와 별개이며, 그 8개는 그대로 둔다.
# 차원: 이해(목적·문구·정보) / 길찾기(메뉴·이동·현재 위치) / 시각(위계·가독성·대비·일관성) /
# 입력·피드백(폼·오류·상태)
# / 신뢰(요구 정보의 근거·안심) / 조작성(터치 크기·라벨) / 인상(첫인상·세련됨; AI 인상이라 신뢰가
# 낮다)
OBS_DIMENSIONS: tuple[str, ...] = (
    "이해",
    "길찾기",
    "시각",
    "입력·피드백",
    "신뢰",
    "조작성",
    "인상",
)
OBS_POLARITIES: tuple[str, ...] = ("issue", "good")
OBS_SEVERITIES: tuple[str, ...] = (
    "minor",
    "moderate",
    "blocking",
)  # blocking: 이 사람이라면 여기서 그만둘 만한 수준
PROMPT_REVISION = "act-2026-12-18.22"
REVIEW_REVISION = "ux-review-35"
# 가상 위치가 있는 한국 시장 방문에서 멀리 떨어진 지도 선택을 구분하는 범위.
MARKET_LOCATION_RADIUS_KM = 5
EARTH_RADIUS_KM = 6371
REPEATED_ALERT_LIMIT = 2
REVIEW_JOURNEY_BATCH = 4
REVIEW_GUIDE_LIMIT = 12
REVIEW_GUIDE_QUERIES = 24
GUIDE_POOL_FACTOR = 8
REVIEW_GUIDE_ALTERNATIVES = 2
REVIEW_GUIDE_EXCERPT = 600
REVIEW_GUIDE_CONTEXTS = 4
REVIEW_MAX_ISSUES = 8
REVIEW_AUDIT_LIMIT = 50
REVIEW_AUDIT_IMAGES = 20
REVIEW_FRAME_CHARS = 8_000_000
REVIEW_MIN_GROUP = 3
REVIEW_MAX_TOKENS = 6400
REVIEW_MAX_IMAGES = 3
REVIEW_BATCH_CHARS = 44000
REVIEW_TEXT_LIMIT = 160
REVIEW_MAX_ELEMENTS = 24
REVIEW_MIN_QUOTE = 10
REVIEW_CANDIDATES = 4
GUIDE_HEAD_CHARS = 110
GUIDE_BODY_WEIGHT = 0.65
GUIDE_TITLE_WEIGHT = 2.0
GUIDE_LEXICAL_WEIGHT = 0.48
GUIDE_SOURCE_BONUS = 0.08
REVIEW_PRINCIPLES = {
    "5.1": "과제 적합성",
    "5.2": "정보 명확성",
    "5.3": "예측 가능성",
    "5.4": "학습 용이성",
    "5.5": "사용자 통제성",
    "5.6": "오류 대응성",
    "5.7": "사용자 참여와 신뢰",
}
# 같은 질문을 이 시간 안에 다시 보내면 유료 호출을 반복하지 않고 직전 답을 돌려준다(더블 클릭·응답
# 유실 뒤 재시도 방어).
INTERVIEW_DEDUPE_SECONDS = 120

# 연결 시 익명 브라우저에서 수행하는 모델 없는 사전 탐색
PREFLIGHT_MAX_STATES = 20
PREFLIGHT_MAX_ATTEMPTS = 40
PREFLIGHT_MAX_DEPTH = 20
PREFLIGHT_TIMEOUT_SECONDS = 40
PREFLIGHT_ACTION_TIMEOUT_MS = 1800
PREFLIGHT_MAX_ELEMENTS = 120
PREFLIGHT_MAX_IMAGES = 6
PREFLIGHT_MAX_INPUTS = 5
PREFLIGHT_MAX_CLICKS = 120

PREFLIGHT_NAV_STATE_RESERVE = 12
PREFLIGHT_NAV_IMAGE_RESERVE = 5

# 모델 없는 구조 탐색 작업의 누적 예산과 저장/동시성 한도
EXPLORATION_STATE_STEP = 200
EXPLORATION_ATTEMPT_STEP = 400
EXPLORATION_CLICK_STEP = 1200
EXPLORATION_TIME_STEP = 300
EXPLORATION_MAX_STATES = 1000
EXPLORATION_MAX_ATTEMPTS = 2000
EXPLORATION_MAX_CLICKS = 6000
EXPLORATION_MAX_SECONDS = 1800
EXPLORATION_MAX_PENDING = 5000
EXPLORATION_MAX_IMAGES = 24
EXPLORATION_MAX_DEPTH = 40
EXPLORATION_MAX_PAGES = 100
EXPLORATION_MAX_DISCOVERED = 1000
EXPLORATION_CONCURRENCY = 2
EXPLORATION_POLL_SECONDS = 2

BROWSER_PREVIEW_READY_MS = 5000
BROWSER_PREVIEW_FONT_MS = 1000

# 대상 사용자 구성의 연령대 구간(개별 적합성/모집단 분포를 의미하지 않음).
AUDIENCE_AGE_BAND_YEARS = 10

# 사전 탐색 한 묶음에서 동일 실패 경로를 재확인하는 상한. 남은 경로는 체크포인트에 보존한다.
PREFLIGHT_FAILURE_RETRIES = 2
PREFLIGHT_HOVER_SETTLE_MS = 120

# 연결 단계의 주소, 버튼 경로 및 스크롤 이미지 수집
SNAPSHOT_PAGE_STEP = 48
SNAPSHOT_TIME_STEP = 45
SNAPSHOT_CONCURRENCY = 4
SNAPSHOT_NAVIGATION_MS = 4000
SNAPSHOT_READY_MS = 600
SNAPSHOT_CAPTURE_MS = 1500
# 찍은 이미지가 이보다 작으면 아직 안 그려진 빈 화면으로 보고, 잠시 기다렸다가 다시 찍는다
# (실제 측정: 빈 화면 약 7KB, 정상 화면 26~28KB)
# 로그인했거나 샌드박스로 지정한 앱에서만 주소가 안 바뀌는 화면(탭·메뉴)을 눌러 모은다(개수·대기)
SNAPSHOT_STATE_LIMIT = 64
SNAPSHOT_STATE_DEPTH = 6
SNAPSHOT_STATE_SETTLE_MS = 350
SNAPSHOT_MISSING_WAITS_MS = (150, 300, 450)
SELLER_MENU_RETRIES = 2
SELLER_STABLE_MS = 200
SELLER_PATH_CONCURRENCY = 2
SNAPSHOT_SCROLL_PARTS = 3
SNAPSHOT_SCROLL_WAIT_MS = 180
SNAPSHOT_SCROLL_MIN_PX = 64
SNAPSHOT_BLANK_IMAGE_BYTES = 12 * 1024
SNAPSHOT_BLANK_RETRIES = 2
SNAPSHOT_BLANK_RETRY_WAIT_MS = 900
# 다시 찍은 이미지가 이 배수보다 커지지 않으면 화면이 더 변하지 않는 것으로 본다
SNAPSHOT_BLANK_CHANGE_RATIO = 1.2
# 주소 모양(첫 경로 + 깊이)이 같은 화면(예: 언어만 다른 학습 페이지)은 이만큼만 수집한다
SNAPSHOT_SAME_PATTERN_LIMIT = 2
FEATURE_REVIEW_MAX_ITEMS = 24
FEATURE_REVIEW_MAX_LABELS = 100
FEATURE_REVIEW_LABEL_LENGTH = 64
FEATURE_REVIEW_MESSAGE_LENGTH = 500
FEATURE_REVIEW_CATEGORY_LENGTH = 12
FEATURE_REVIEW_DESCRIPTION_LENGTH = 48
# 기능마다 근거 번호, 카테고리, 한국어 한 줄 설명까지 한 번에 생성한다.
FEATURE_REVIEW_MAX_TOKENS = 3200
FEATURE_RECHECK_PAGES = 12
FEATURE_RECHECK_SECONDS = 18
FEATURE_RECHECK_ACTIONS = 16

# 실행 중 진입 페이드가 끝나기 전 흰 화면을 저장하지 않도록 유한하게 기다린다.
BROWSER_ACTION_READY_MS = 1200
# 자바스크립트로 그려지는 앱은 페이지가 열린 직후 비어 있다. 관찰 전에 네트워크가 잠잠해지고 누를 수
# 있는 요소가 보일 때까지 최대 이만큼 기다린다
BROWSER_SETTLE_MS = 3500
# 첫 캡처가 비어 있으면(자바스크립트 앱이 아직 안 그려진 경우) 한 번 더 기다렸다가 다시 찍는다
BROWSER_RECAPTURE_WAIT_MS = 2000
BROWSER_INTERACTIVE_SELECTOR = "a[href],button,input,textarea,select,summary,[role=button],[role=link],[role=tab],[role=menuitem],[onclick]"  # noqa: E501
