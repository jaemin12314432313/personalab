"""리포트 응답 (계획서 10장 GET /studies/{id}/report).

필드 이름과 모양은 프론트가 이미 쓰는 타입(frontend/src/types.ts 의 AskResult, ActResult,
ActEvent)에 맞췄다. 프론트는 가짜 엔진 대신 이 응답으로 바꾸기만 하면 된다.
실제 참가자 칸은 아직 없다. 참가자 뷰(6단계)가 생기면 필드를 더한다.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, field_validator

from app.core.config import (
    HEURISTIC_COMPLETE,
    HEURISTIC_IMPORTANCE,
    HEURISTIC_LABELS,
)


class AskResultOut(BaseModel):
    usage_intention: int
    willingness_to_pay: int
    concern: str
    needed_features: list[str] = []
    unneeded_features: list[str] = []
    reason: str = ""


class ConcernOut(BaseModel):
    """이탈 없이 지나가면서 남긴 걱정. code는 이탈 사유 8개 중 하나다(분류는 늘리지 않는다)."""

    code: str
    note: str


class ObservationOut(BaseModel):
    """화면에서 눈에 띈 UX 관찰 하나. 문제(issue)와 잘 된 점(good)을 함께 담는다."""

    dimension: str
    polarity: Literal["issue", "good"]
    severity: str | None = None  # issue일 때만: minor / moderate / blocking
    note: str


class ActEventOut(BaseModel):
    turn: int  # 1부터. act_logs.turn 은 0부터라 +1 한다
    screen: str
    action: Literal["click", "abandon", "fill", "scroll"]
    target: str | None = None
    reason: str | None = None
    to: str | None = None  # click 일 때 이동한 화면
    drop_reason: str | None = None
    concern: ConcernOut | None = None  # 예전 기록의 걱정(새 기록은 observations를 쓴다)
    observations: list[ObservationOut] = []  # 이 행동 직전 화면에서 남긴 UX 관찰


class ActEndOut(BaseModel):
    result: Literal["complete", "drop"]
    screen: str | None = None
    drop_reason: str | None = None  # 8개 카테고리 또는 MAX_TURNS


class ActResultOut(BaseModel):
    events: list[ActEventOut]
    path: list[str]  # 지나간 화면 순서
    end: ActEndOut


class PersonaResultOut(BaseModel):
    id: int  # personas.id. 패널 생성 응답(PersonaOut.id)과 맞출 때 쓴다
    persona_id: str  # 화면에 보이는 이름 (P938)
    ask: AskResultOut | None = None  # 아직 Ask 를 돌리지 않았으면 None
    act: ActResultOut | None = None


class RunMetaOut(BaseModel):
    """
    이 실행이 어떤 조건으로 돌았는지. 회차 비교가 같은 조건인지 판단하고, 호출량을 보여 주는 데
    쓴다.
    """

    engine: Literal["rule", "llm"]
    model: str | None = None
    prompt_rev: str | None = None
    usage: dict | None = None  # {calls, input_tokens, output_tokens}. 규칙 기반이면 None
    failed_personas: int = 0


class HeuristicCriterionInfo(BaseModel):
    key: str
    name: str  # 화면에 쓰는 한국어 이름 (닐슨 휴리스틱을 통합한 8개 기준)
    description: str


class HeuristicCriterionOut(BaseModel):
    label: str  # HEURISTIC_LABELS: 좋음 · 보통 · 나쁨 · 판단불가
    evidence: str  # 근거 문장. 화면 id(V1..)나 '전체 흐름'을 짚는다
    importance: str  # HEURISTIC_IMPORTANCE: 이 사람에게 얼마나 중요한 기준인가
    importance_reason: str

    @field_validator("label")
    @classmethod
    def _label(cls, value: str) -> str:
        if value not in HEURISTIC_LABELS:
            raise ValueError("정해진 라벨이 아닙니다")
        return value

    @field_validator("importance")
    @classmethod
    def _importance(cls, value: str) -> str:
        if value not in HEURISTIC_IMPORTANCE:
            raise ValueError("정해진 중요도가 아닙니다")
        return value


class HeuristicScreenRef(BaseModel):
    id: str  # 평가가 쓴 화면 id (V1, V2 ...). 탐색 기록의 화면 id 와 다르다
    label: str  # 화면 이름(페이지 제목)


class HeuristicCommentOut(BaseModel):
    screen: str  # HeuristicScreenRef.id
    comment: str


class HeuristicOpinionsOut(BaseModel):
    screen_comments: list[HeuristicCommentOut]
    liked: str
    disliked: str
    suggestion: str


class HeuristicPersonaOut(BaseModel):
    """한 사람의 휴리스틱 평가. AI 페르소나의 응답(Synthetic User Response)이다."""

    persona_id: int  # personas.id (PersonaResultOut.id 와 같다)
    screens: list[HeuristicScreenRef]
    criteria: dict[str, HeuristicCriterionOut]  # 키는 HeuristicOut.criteria 의 key
    complete: str  # HEURISTIC_COMPLETE: 예 · 아니오 (평가 에이전트의 판단. 탐색 결과와 별개다)
    complete_reason: str
    drop_screen: str = ""
    drop_reason: str = ""  # 8개 이탈 이유 중 하나, 완주하면 빈 문자열
    opinions: HeuristicOpinionsOut

    @field_validator("complete")
    @classmethod
    def _complete(cls, value: str) -> str:
        if value not in HEURISTIC_COMPLETE:
            raise ValueError("예 또는 아니오여야 합니다")
        return value


class HeuristicOut(BaseModel):
    """
    탐색을 마친 사람마다 닐슨 휴리스틱을 통합한 8개 기준으로 매긴 평가. 평가 에이전트가 따로 낸
    결과이며 탐색 에이전트의 관찰과 섞지 않는다. 정확도는 실제 사람과 대조하기 전이다.
    """

    rev: str  # 평가 프롬프트 개정 번호
    criteria: list[HeuristicCriterionInfo]  # 8개 기준 정의(순서 고정)
    results: list[HeuristicPersonaOut]
    # 기준 key -> 라벨 -> 사람 수. 사람이 없어도 모든 칸을 0으로 채운다
    summary: dict[str, dict[str, int]]
    failed_personas: int = 0  # 평가 호출이 끝내 실패한 사람 수(탐색 결과와는 무관)


class ReportOut(BaseModel):
    source: Literal["live", "local-demo"] = "live"
    study_id: int
    ask_run_id: int | None = None  # 가장 최근에 끝난 실행
    act_run_id: int | None = None
    results: list[PersonaResultOut]
    # 저장된 스냅샷이면 종료 구분(done/cancelled/failed), 아직 저장 전이면 None
    outcome: Literal["done", "cancelled", "failed"] | None = None
    # 탐색 판단 엔진: rule=AI 호출 없는 규칙 기반 체험 기록, llm=AI 페르소나 판단, 기록 없으면 None
    engine: Literal["rule", "llm"] | None = None
    saved_at: datetime | None = None
    meta: RunMetaOut | None = None
    # 휴리스틱 평가. 평가하지 않은 실행(규칙 기반, 예전 실행, 기능을 끈 경우)은 None
    heuristic: HeuristicOut | None = None
