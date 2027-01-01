"""OpenAI payload, retry bounds, refusal and credential-safe errors."""

import json

import httpx
import pytest

from app.services import llm


@pytest.fixture
def transport(monkeypatch):
    monkeypatch.setattr(llm.settings, "llm_provider", "openai")
    monkeypatch.setattr(llm.settings, "llm_model", "gpt-5.4-mini")
    monkeypatch.setattr(llm.settings, "llm_api_key", "test-secret-not-real")
    monkeypatch.setattr(llm.time, "sleep", lambda _: None)
    calls = []
    responses = []

    def handle(request):
        calls.append(request)
        return responses.pop(0)

    client = httpx.Client(
        transport=httpx.MockTransport(handle), base_url="https://api.openai.com/v1/"
    )
    monkeypatch.setattr(llm, "get_openai_client", lambda: client)
    yield calls, responses
    client.close()


def success(value):
    return httpx.Response(
        200,
        json={
            "status": "completed",
            "output": [
                {"type": "message", "content": [{"type": "output_text", "text": json.dumps(value)}]}
            ],
            "usage": {"input_tokens": 10, "output_tokens": 5},
        },
    )


def test_default_openai_sol_without_run_context(transport, monkeypatch):
    calls, responses = transport
    monkeypatch.setattr(llm.settings, "llm_model", "")
    responses.append(success({"ok": True}))
    llm.call_llm("features", ["menu"], {"type": "object", "properties": {}})
    body = json.loads(calls[0].content)
    assert body["model"] == "gpt-6.2-sol" and body["reasoning"]["effort"] == "low"


def test_openai_sends_strict_server_only_payload(transport):
    calls, responses = transport
    responses.append(success({"ok": True}))
    assert llm.call_llm(
        "rules", ["persona"], {"type": "object", "properties": {"ok": {"type": "boolean"}}}
    ) == {"ok": True}
    body = json.loads(calls[0].content)
    assert calls[0].url == "https://api.openai.com/v1/responses"
    assert body["text"]["format"]["strict"] is True
    assert body["text"]["format"]["schema"]["additionalProperties"] is False
    assert body["text"]["format"]["schema"]["required"] == ["ok"]
    assert body["store"] is False
    assert body["max_output_tokens"] == llm.settings.llm_max_output_tokens
    assert body["reasoning"] == {"effort": "none"}
    assert "test-secret-not-real" not in calls[0].content.decode()


def test_sol_lite_request_and_budget_are_local_to_one_run(transport, monkeypatch):
    calls, responses = transport
    monkeypatch.setattr(llm.settings, "sol_lite_estimate_stop_usd", 0.00014)
    responses.extend(success({"ok": True}) for _ in range(3))
    schema = {"type": "object", "properties": {"ok": {"type": "boolean"}}}
    with llm.run_usage() as sink:
        sink.sol_lite = True
        for limit in (1500, 4000):
            llm.call_llm("rules", ["screen"], schema, max_output_tokens=limit)
        assert sink.snapshot()["estimated_usd"] == 0.00014
        with pytest.raises(llm.FatalLLMError, match="추정 비용"):
            llm.call_llm("rules", ["screen"], schema)
    assert len(calls) == 2
    for req, limit in zip(calls, [1800, 4000], strict=True):
        body = json.loads(req.content)
        assert body["model"] == "gpt-6.2-sol"
        assert body["reasoning"] == {"effort": "low"}
        assert body["max_output_tokens"] == limit
        assert body["store"] is False
        assert req.extensions["timeout"]["read"] == 75
    llm.call_llm("rules", ["interview"], schema)
    assert json.loads(calls[-1].content)["model"] == "gpt-5.4-mini"


def incomplete(reason):
    return httpx.Response(
        200,
        json={
            "status": "incomplete",
            "incomplete_details": {"reason": reason},
            "usage": {"input_tokens": 20, "output_tokens": 900},
        },
    )


def test_truncated_decision_retries_same_input_and_resets_budget(transport):
    calls, responses = transport
    responses.extend([incomplete("max_output_tokens"), success({"ok": True}), success({})])
    result = llm.call_llm("rules", ["screen"], {"type": "object"}, feedback_on_retry=True)
    assert result == {"ok": True}
    llm.call_llm("rules", ["next"], {"type": "object"})
    first, retry, following = [json.loads(c.content) for c in calls]
    assert first["max_output_tokens"] == following["max_output_tokens"]
    assert retry["max_output_tokens"] > first["max_output_tokens"]
    assert retry["input"][0]["content"][0]["text"] == "screen"
    assert "짧게" in retry["input"][0]["content"][-1]["text"]


def test_truncation_respects_explicit_budget_and_retry_count(transport):
    calls, responses = transport
    responses.extend(incomplete("max_output_tokens") for _ in range(llm.settings.llm_max_retries))
    with pytest.raises(llm.LLMError, match="출력 한도"):
        llm.call_llm("rules", ["screen"], {"type": "object"}, max_output_tokens=900)
    assert len(calls) == llm.settings.llm_max_retries
    assert all(json.loads(c.content)["max_output_tokens"] == 900 for c in calls)


def test_content_filter_does_not_trigger_retry(transport):
    calls, responses = transport
    responses.append(incomplete("content_filter"))
    with pytest.raises(llm.LLMError, match="필터"):
        llm.call_llm("rules", ["screen"], {"type": "object"})
    assert len(calls) == 1


def test_output_token_limit_can_be_raised_per_call_only(transport):
    """응답이 긴 호출(휴리스틱 평가)만 한도를 올린다. 지정하지 않은 호출은 기본 한도 그대로다."""
    calls, responses = transport
    schema = {"type": "object", "properties": {"ok": {"type": "boolean"}}}
    responses.extend([success({"ok": True}), success({"ok": True})])
    llm.call_llm("rules", ["persona"], schema, max_output_tokens=4000)
    llm.call_llm("rules", ["persona"], schema)
    assert json.loads(calls[0].content)["max_output_tokens"] == 4000
    assert json.loads(calls[1].content)["max_output_tokens"] == llm.settings.llm_max_output_tokens


@pytest.mark.parametrize(
    "status,code",
    [
        (401, "invalid_api_key"),
        (403, "permission_denied"),
        (429, "insufficient_quota"),
        (400, "bad_request"),
    ],
)
def test_permanent_errors_never_retry_or_echo_secrets(transport, status, code):
    calls, responses = transport
    responses.append(
        httpx.Response(
            status,
            json={
                "error": {"code": code, "message": "test-secret-not-real should never be exposed"}
            },
        )
    )
    with pytest.raises(llm.LLMError) as error:
        llm.call_llm("rules", ["persona"], {"type": "object"})
    assert len(calls) == 1
    assert "test-secret-not-real" not in str(error.value)


def test_transient_error_then_schema_rejection_are_bounded(transport):
    calls, responses = transport
    responses.extend(
        [
            httpx.Response(503, json={"error": {}}),
            success({"target": "invented"}),
            success({"target": "다음"}),
        ]
    )
    value = llm.call_llm(
        "rules",
        ["persona"],
        {"type": "object"},
        lambda out: None if out["target"] == "다음" else "목록 밖",
        feedback_on_retry=True,
    )
    assert value["target"] == "다음"
    assert len(calls) == llm.settings.llm_max_retries
    second_input = json.loads(calls[1].content)["input"][0]["content"]
    third_input = json.loads(calls[2].content)["input"][0]["content"]
    assert second_input == [{"type": "input_text", "text": "persona"}]
    assert "목록 밖" in third_input[-1]["text"]


def test_refusal_is_not_parsed_as_a_persona_response(transport):
    calls, responses = transport
    responses.append(
        httpx.Response(
            200,
            json={
                "status": "completed",
                "output": [
                    {"type": "message", "content": [{"type": "refusal", "refusal": "private"}]}
                ],
            },
        )
    )
    with pytest.raises(llm.LLMError, match="응답하지 못"):
        llm.call_llm("rules", ["persona"], {"type": "object"})
    assert len(calls) == 1


def test_reasoning_only_when_requested(transport):
    calls, responses = transport
    responses.append(success({"ok": True}))
    llm.call_llm(
        "rules",
        ["persona"],
        {"type": "object", "properties": {"ok": {"type": "boolean"}}},
        deliberate=True,
    )
    assert json.loads(calls[0].content)["reasoning"] == {"effort": "low"}


def test_only_structured_final_message_is_parsed(transport):
    calls, responses = transport
    body = success({"ok": True}).json()
    body["output"][0]["phase"] = "final_answer"
    body["output"].insert(
        0,
        {
            "type": "message",
            "phase": "commentary",
            "content": [{"type": "output_text", "text": "intermediate"}],
        },
    )
    responses.append(httpx.Response(200, json=body))
    assert llm.call_llm("rules", ["persona"], {"type": "object"}) == {"ok": True}
    assert len(calls) == 1


def test_invalid_action_json_reprompts_without_executing_or_disclosing_it(transport):
    calls, responses = transport
    bad = success({}).json()
    bad["output"][0]["content"][0]["text"] = "private and incomplete"
    responses.extend([httpx.Response(200, json=bad), success({"action": "scroll"})])
    checked = []
    result = llm.call_llm(
        "rules",
        ["persona"],
        {"type": "object", "properties": {"action": {"type": "string"}}},
        checked.append,
        feedback_on_retry=True,
    )
    assert result == {"action": "scroll"} and checked == [result]
    assert len(calls) == 2 and b"private" not in calls[1].content
    assert json.loads(calls[1].content)["reasoning"]["effort"] == "low"


def test_service_unavailable_respects_wait_and_retry_limit(transport, monkeypatch):
    calls, responses = transport
    sleeps = []
    monkeypatch.setattr(llm.time, "sleep", sleeps.append)
    responses.extend(
        [
            httpx.Response(503, json={}),
            httpx.Response(503, headers={"Retry-After": "17"}, json={}),
            success({"ok": True}),
        ]
    )
    assert llm.call_llm("rules", ["screen"], {"type": "object"}) == {"ok": True}
    assert sleeps == [4, 17] and len(calls) == 3
