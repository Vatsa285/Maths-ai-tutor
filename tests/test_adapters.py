"""Verify pinned SDK request shapes on an in-process HTTP transport without a provider key."""

import json
import httpx
import pytest
from google.genai import types
from app.llm import anthropic, gemini, openai
from pydantic import ValidationError
from app.schemas import ReadResult, Wording


def test_gemini_notebook_schema_and_local_validation():
    schema = gemini.generation_schema(ReadResult)
    assert schema["properties"]["steps"]["items"] == {"$ref": "#/$defs/Step"}
    assert schema["$defs"]["Step"]["properties"]["kind"]["enum"]
    for constraint in ("maxItems", "maxLength", "minimum", "maximum"):
        assert f'"{constraint}"' not in json.dumps(schema)
    with pytest.raises(ValidationError):
        ReadResult(is_maths=True, legible=True, steps=[{"id": 1, "text": "x", "confidence": 2}])


@pytest.mark.parametrize("name", ["gemini", "openai", "anthropic"])
async def test_sdk_contract(name, monkeypatch):
    captured = []
    message = json.dumps({"message": "Which line?"})

    def handle(request):
        captured.append(json.loads(request.content))
        if name == "gemini":
            body = {
                "candidates": [
                    {"content": {"role": "model", "parts": [{"text": message}]}, "finishReason": "STOP"}
                ],
                "usageMetadata": {"totalTokenCount": 8},
            }
        elif name == "openai":
            body = {
                "id": "resp_unit",
                "object": "response",
                "created_at": 0,
                "model": "unit",
                "status": "completed",
                "output": [
                    {
                        "id": "msg_unit",
                        "type": "message",
                        "role": "assistant",
                        "status": "completed",
                        "content": [{"type": "output_text", "text": message, "annotations": []}],
                    }
                ],
                "usage": {"input_tokens": 2, "output_tokens": 6, "total_tokens": 8},
            }
        else:
            body = {
                "id": "msg_unit",
                "type": "message",
                "role": "assistant",
                "model": "unit",
                "content": [{"type": "text", "text": message}],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 2, "output_tokens": 6},
            }
        return httpx.Response(200, json=body)

    transport = httpx.MockTransport(handle)
    if name == "gemini":
        constructor = gemini.genai.Client
        monkeypatch.setattr(
            gemini.genai,
            "Client",
            lambda **opts: constructor(
                **opts, http_options=types.HttpOptions(async_client_args={"transport": transport})
            ),
        )
        adapter = gemini
    else:
        adapter = openai if name == "openai" else anthropic
        cls = "AsyncOpenAI" if name == "openai" else "AsyncAnthropic"
        constructor = getattr(adapter, cls)
        monkeypatch.setattr(
            adapter,
            cls,
            lambda **opts: constructor(**opts, http_client=httpx.AsyncClient(transport=transport)),
        )
    raw, _ = await adapter.request(
        "unit", "unit", "Return one question.", "Read.", [b"fixture image"], Wording, 0
    )
    assert Wording.model_validate_json(raw).message == "Which line?"
    body = captured[0]
    if name == "gemini":
        assert body["generationConfig"]["responseJsonSchema"]["properties"]["message"]
    elif name == "openai":
        assert body["text"]["format"]["type"] == "json_schema" and body["store"] is False
    else:
        assert body["output_config"]["format"]["type"] == "json_schema"
