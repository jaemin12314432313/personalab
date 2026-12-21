"""공급자와 무관한 JSON 호출. 키·원본 응답을 오류와 로그에 노출하지 않는다."""

import base64
import contextvars
import json
import logging
import threading
import time
from collections.abc import Callable
from contextlib import contextmanager
from copy import deepcopy
from functools import cache

import httpx
from google import genai
from google.genai import errors, types

from app.core.config import (
    LLM_DEFAULT_MODEL,
    LLM_IMAGE_TYPES,
    LLM_RATE_LIMIT_WAIT_SEC,
    LLM_SERVER_BUSY_WAIT_SEC,
    OPENAI_API_BASE,
    OPENAI_DEFAULT_MODEL,
    OPENAI_RETRY_WAIT_SEC,
    OPENAI_TRUNCATION_RETRY_TOKENS,
    PERSONA_TRANSMISSION_BLOCKED,
    SOL_CACHED,
    SOL_INPUT,
    SOL_LITE_MODEL,
    SOL_LITE_OUTPUT_FLOOR,
    SOL_LITE_REASONING,
    SOL_LITE_TIMEOUT,
    SOL_OUTPUT,
    SOL_WRITE,
    settings,
)

Check = Callable[[dict], str | None]
HTTP_TOO_MANY_REQUESTS = 429
log = logging.getLogger("uvicorn.error.llm")


class UsageSink:
    """한 실행 동안의 LLM 호출 횟수와 토큰을 모은다. 재시도도 과금되므로 호출마다 더한다."""

    def __init__(self):
        self._lock = threading.Lock()
        self.sol_lite = False
        self.local_approval = False
        self.estimate_limit = settings.sol_lite_estimate_stop_usd
        self._estimate_micro = 0.0
        self.calls = 0
        self.input_tokens = 0
        self.output_tokens = 0

    def add(self, input_tokens: int, output_tokens: int, *, estimate_micro: float = 0):
        with self._lock:
            self.calls += 1
            self._estimate_micro += estimate_micro
            self.input_tokens += int(input_tokens or 0)
            self.output_tokens += int(output_tokens or 0)

    def check_budget(self):
        with self._lock:
            if self.sol_lite and self._estimate_micro >= self.estimate_limit * 1_000_000:
                raise FatalLLMError("실행의 추정 비용 중단선에 도달해 추가 AI 요청을 중단했습니다.")

    def record_openai(self, usage: dict):
        inputs, outputs = usage.get("input_tokens") or 0, usage.get("output_tokens") or 0
        estimate = 0.0
        if self.sol_lite:
            details = usage.get("input_tokens_details") or {}
            cached = details.get("cached_tokens") or 0
            write = details.get("cache_write_tokens") or 0
            estimate = (
                SOL_INPUT * max(0, inputs - cached - write)
                + SOL_CACHED * cached
                + SOL_WRITE * write
                + SOL_OUTPUT * outputs
            )
        self.add(inputs, outputs, estimate_micro=estimate)

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "calls": self.calls,
                "input_tokens": self.input_tokens,
                "output_tokens": self.output_tokens,
                **(
                    {"estimated_usd": round(self._estimate_micro / 1_000_000, 6)}
                    if self.sol_lite
                    else {}
                ),
            }


# 실행 하나가 시작할 때 설정한다. asyncio 작업과 to_thread 스레드가 같은 수집기를 이어받는다.
_USAGE = contextvars.ContextVar("personalab_llm_usage", default=None)


def start_usage() -> UsageSink:
    sink = UsageSink()
    _USAGE.set(sink)
    return sink


@contextmanager
def run_usage():
    """실행과 하위 작업에만 설정을 적용하고 같은 요청의 다음 작업에는 넘기지 않는다."""
    sink = UsageSink()
    token = _USAGE.set(sink)
    try:
        yield sink
    finally:
        _USAGE.reset(token)


def sol_lite_active() -> bool:
    sink = _USAGE.get()
    return sink is not None and sink.sol_lite


class LLMError(RuntimeError):
    """비밀정보를 포함하지 않는 실행 실패."""


class RetryableLLMError(LLMError):
    def __init__(self, message: str, retry_after: str = ""):
        super().__init__(message)
        self.delay = int(retry_after) if retry_after.isdecimal() and len(retry_after) <= 4 else 0


class InvalidBatch(LLMError):
    """구조 검증 실패에 한해 남은 마지막 시도를 더 작은 단위에 사용한다."""


class TruncatedOutput(LLMError):
    """응답이 출력 한도에서 끊겨 행동을 확정할 수 없음."""


class FatalLLMError(LLMError):
    """키·결제·권한·전송 허용처럼 모든 페르소나에게 똑같이 일어나는 오류. 실행 전체를 멈춘다."""


def require_persona_transmission() -> None:
    sink = _USAGE.get()
    if not settings.allow_persona_transmission and not (sink and sink.local_approval):
        raise FatalLLMError(PERSONA_TRANSMISSION_BLOCKED)


@cache
def get_client() -> genai.Client:
    if not settings.llm_api_key:
        raise FatalLLMError("서버에 LLM_API_KEY를 설정해 주세요.")
    return genai.Client(
        api_key=settings.llm_api_key,
        http_options=types.HttpOptions(timeout=settings.llm_timeout * 1000),
    )


@cache
def get_openai_client() -> httpx.Client:
    return httpx.Client(
        base_url=OPENAI_API_BASE + "/", timeout=settings.llm_timeout, follow_redirects=False
    )


def strict_schema(schema: dict) -> dict:
    result = deepcopy(schema)

    def visit(node):
        if isinstance(node, dict):
            if node.get("type") == "object":
                node.setdefault("properties", {})
                node["required"] = list(node["properties"])
                node["additionalProperties"] = False
            for value in node.values():
                visit(value)
        elif isinstance(node, list):
            for value in node:
                visit(value)

    visit(result)
    return result


def openai_text(
    system: str,
    contents: list,
    schema: dict,
    max_output_tokens: int | None = None,
    *,
    deliberate: bool = False,
) -> str:
    if not settings.llm_api_key:
        raise FatalLLMError("서버에 LLM_API_KEY를 설정해 주세요.")
    user_content = []
    for part in contents:
        if isinstance(part, str):
            user_content.append({"type": "input_text", "text": part})
        elif isinstance(part, dict) and part.get("type") == "input_image":
            user_content.append(part)
        else:
            raise LLMError("지원하지 않는 LLM 입력 형식입니다.")
    sink = _USAGE.get()
    lite = sol_lite_active()
    model = SOL_LITE_MODEL if lite else settings.llm_model or OPENAI_DEFAULT_MODEL
    payload = {
        "model": model,
        "instructions": system,
        "input": [{"role": "user", "content": user_content}],
        "text": {
            "format": {
                "type": "json_schema",
                "name": "personalab_response",
                "strict": True,
                "schema": strict_schema(schema),
            }
        },
        "max_output_tokens": max_output_tokens or settings.llm_max_output_tokens,
        "store": False,
    }
    if model == SOL_LITE_MODEL:
        payload["reasoning"] = {"effort": SOL_LITE_REASONING}
        payload["max_output_tokens"] = max(max_output_tokens or 0, SOL_LITE_OUTPUT_FLOOR)
        if lite:
            sink.check_budget()
    elif model.startswith("gpt-5.4") or model == "gpt-6-luna":
        payload["reasoning"] = {"effort": "low" if deliberate else "none"}
    response = get_openai_client().post(
        "responses",
        json=payload,
        headers={"Authorization": "Bearer " + settings.llm_api_key},
        **({"timeout": SOL_LITE_TIMEOUT} if model == SOL_LITE_MODEL else {}),
    )
    try:
        body = response.json()
    except ValueError:
        body = {}
    if isinstance(body, dict) and isinstance(body.get("usage"), dict):
        usage = body.get("usage") or {}
        log.info(
            "LLM provider=openai model=%s input_tokens=%s output_tokens=%s",
            model,
            usage.get("input_tokens", 0),
            usage.get("output_tokens", 0),
        )
        if sink is not None:
            sink.record_openai(usage)
    status = response.status_code
    if status >= 400:
        error = body.get("error", {}) if isinstance(body, dict) else {}
        code = error.get("code") if isinstance(error, dict) else None
        if status == 429 and code == "insufficient_quota":
            raise FatalLLMError(
                "OpenAI API 크레딧 또는 결제 한도를 확인해 주세요. (insufficient_quota)"
            )
        if status in (401, 403):
            raise FatalLLMError(
                f"OpenAI 키 또는 프로젝트의 모델 접근 권한을 확인해 주세요. (HTTP {status})"
            )
        if status == 429 or status >= 500:
            raise RetryableLLMError(
                f"OpenAI 일시적 호출 제한 또는 서버 오류 (HTTP {status})",
                response.headers.get("retry-after", ""),
            )
        raise LLMError(f"OpenAI 요청 형식 또는 모델 설정을 확인해 주세요. (HTTP {status})")
    if isinstance(body, dict) and body.get("status") == "incomplete":
        details = body.get("incomplete_details")
        reason = details.get("reason") if isinstance(details, dict) else None
        if reason == "max_output_tokens":
            log.warning("OpenAI incomplete: max_output_tokens=%s", payload["max_output_tokens"])
            raise TruncatedOutput("AI 응답이 출력 한도에 도달해 중간에 끊겼어요.")
        if reason == "content_filter":
            raise LLMError("모델의 콘텐츠 필터로 응답이 중단됐어요.")
    if not isinstance(body, dict) or body.get("status") != "completed":
        raise LLMError("OpenAI 응답이 완료되지 않았습니다. 출력 한도와 모델 상태를 확인해 주세요.")
    texts = []
    final_texts = []
    for item in body.get("output", []):
        if item.get("type") != "message":
            continue
        for content in item.get("content", []):
            if content.get("type") == "refusal":
                raise LLMError("모델이 이 요청에 응답하지 못했습니다.")
            if content.get("type") == "output_text":
                # 명시적으로 구분된 중간 설명을 구조화된 최종 응답에 붙이지 않는다.
                if item.get("phase") == "commentary":
                    continue
                parts = final_texts if item.get("phase") == "final_answer" else texts
                parts.append(content.get("text", ""))
    return "".join(final_texts or texts)


def call_llm(
    system: str,
    contents: list,
    schema: dict,
    check: Check | None = None,
    max_output_tokens: int | None = None,
    *,
    feedback_on_retry: bool = False,
    split_on_invalid: bool = False,
    last_attempt: bool = False,
    deliberate: bool = False,
) -> dict:
    """max_output_tokens: 응답이 긴 호출(휴리스틱 평가 등)만 기본 한도보다 크게 줄 때 쓴다."""
    last_error = "사용할 수 있는 JSON 응답이 없습니다."
    last_validation_error = ""
    default_limit = SOL_LITE_OUTPUT_FLOOR if sol_lite_active() else settings.llm_max_output_tokens
    output_limit = max_output_tokens
    attempts = 1 if last_attempt else settings.llm_max_retries
    for attempt in range(attempts):
        if split_on_invalid and attempt == attempts - 1 and last_validation_error:
            raise InvalidBatch(last_validation_error)
        request_contents = contents
        if feedback_on_retry and last_validation_error:
            request_contents = [
                *contents,
                f"직전 응답 검증 결과: {last_validation_error}. "
                "현재 화면의 선택지와 응답 형식에 맞춰 다시 답하세요.",
            ]
        last_validation_error = ""
        try:
            if settings.llm_provider == "openai":
                # 지정하지 않으면 기존과 똑같이 호출한다(인자를 넘기지 않는다)
                extra = {"max_output_tokens": output_limit} if output_limit else {}
                if deliberate:
                    extra["deliberate"] = True
                text = openai_text(system, request_contents, schema, **extra)
            else:
                config = types.GenerateContentConfig(
                    system_instruction=system,
                    response_mime_type="application/json",
                    response_json_schema=schema,
                    max_output_tokens=max_output_tokens or settings.llm_max_output_tokens,
                )
                response = get_client().models.generate_content(
                    model=settings.llm_model or LLM_DEFAULT_MODEL,
                    contents=request_contents,
                    config=config,
                )
                text = response.text or "null"
            out = json.loads(text)
            if not isinstance(out, dict):
                last_error = last_validation_error = "JSON 객체가 아닌 응답"
                continue
            problem = check(out) if check else None
            if problem is None:
                return out
            last_error = last_validation_error = problem
        except json.JSONDecodeError:
            last_error = "JSON 형식이 아닌 응답"
            last_validation_error = (
                f"{attempt + 1}번째 응답을 읽을 수 없습니다. 설명이나 코드 블록 없이 "
                "현재 화면에서 선택한 한 행동을 스키마에 맞는 JSON 객체 하나로만 답하세요"
                if feedback_on_retry and "action" in schema.get("properties", {})
                else last_error
            )
            if feedback_on_retry and settings.llm_provider == "openai":
                deliberate = True
                if max_output_tokens is None:
                    output_limit = max(default_limit, OPENAI_TRUNCATION_RETRY_TOKENS)
        except TruncatedOutput as exc:
            # 같은 화면에서 다시 판단한다. 잘린 JSON으로 브라우저 동작을 실행하지 않는다.
            last_error = str(exc)
            last_validation_error = "설명을 짧게 줄이고 JSON을 끝까지 작성하세요"
            if max_output_tokens is None:
                output_limit = max(default_limit, OPENAI_TRUNCATION_RETRY_TOKENS)
        except RetryableLLMError as exc:
            last_error = str(exc)
            if attempt + 1 < attempts:
                # 일시적 장애에서 같은 화면을 즉시 재요청하지 않는다. 시도 횟수는 그대로 둔다.
                wait = OPENAI_RETRY_WAIT_SEC * (2 if attempt == 0 else 6)
                time.sleep(min(30, max(wait, exc.delay)))
        except httpx.RequestError:
            last_error = "OpenAI 연결 시간이 초과됐거나 연결할 수 없습니다."
            if attempt + 1 < attempts:
                time.sleep(OPENAI_RETRY_WAIT_SEC)
        except errors.ServerError:
            last_error = "Gemini 서버가 일시적으로 응답하지 않습니다."
            time.sleep(LLM_SERVER_BUSY_WAIT_SEC)
        except errors.ClientError as exc:
            if exc.code != HTTP_TOO_MANY_REQUESTS:
                raise LLMError(f"LLM 호출 오류: 공급자 요청 확인 필요 (HTTP {exc.code})") from None
            last_error = "Gemini 호출 한도에 도달했습니다."
            time.sleep(LLM_RATE_LIMIT_WAIT_SEC)
    raise LLMError(f"LLM 응답 실패 ({attempts}회 시도): {last_error}")


def image_part(data_url: str):
    head, _, data = data_url.partition(",")
    media = head.removeprefix("data:").removesuffix(";base64")
    if media not in LLM_IMAGE_TYPES or not data:
        return None
    try:
        decoded = base64.b64decode(data, validate=True)
    except (ValueError, base64.binascii.Error):
        return None
    if settings.llm_provider == "openai":
        return {"type": "input_image", "image_url": data_url}
    return types.Part.from_bytes(data=decoded, mime_type=media)
