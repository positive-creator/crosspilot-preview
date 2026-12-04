"""Bailian contract tests use HTTP substitutes only, never real credentials."""
import asyncio
import json
import httpx
import pytest
from backend.app.config import Settings
from backend.app.engine import ConfigurableModel, EvidenceAnalyzer
from backend.app.errors import PipelineError
from backend.app.prompts import SYSTEM_PROMPT
from .test_engine import prepare
from .conftest import TEXTS


def test_bailian_request_and_semantic_validation(settings, request_data):
    req, reviews, expected = prepare(request_data, TEXTS)
    settings.model_base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    settings.model_name = "qwen3.8-max-0902"
    settings.model_enable_thinking = False
    settings.model_temperature = 0.1
    calls = []
    def respond(request):
        calls.append(request)
        assert str(request.url) == settings.model_base_url + "/chat/completions"
        body = json.loads(request.content)
        assert body["model"] == "qwen3.8-max-0902"
        assert body["enable_thinking"] is False and body["stream"] is False
        assert body["temperature"] == 0.1 and body["max_tokens"] == 12000
        assert body["response_format"] == {"type": "json_object"}
        assert "extra_body" not in body
        assert body["messages"][0]["content"] == SYSTEM_PROMPT
        return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": expected.model_dump_json()}}]})
    output = asyncio.run(ConfigurableModel(settings, httpx.MockTransport(respond)).analyze({"synthetic_test": True}))
    results = EvidenceAnalyzer().analyze(req.hypotheses, reviews, output)
    assert len(results) == 3 and len(calls) == 1
    assert results[0].counts["SUPPORT"] == 1 and results[0].counts["OPPOSE"] == 1


@pytest.mark.parametrize("finish,code", [("length", "MODEL_OUTPUT_TRUNCATED"), ("content_filter", "MODEL_OUTPUT_INVALID")])
def test_incomplete_bailian_output_rejected_without_retry(settings, finish, code):
    calls = []
    def respond(request):
        calls.append(request)
        return httpx.Response(200, json={"choices":[{"finish_reason":finish,"message":{"content":'{"hypotheses":[]}'}}]})
    with pytest.raises(PipelineError) as error:
        asyncio.run(ConfigurableModel(settings,httpx.MockTransport(respond)).analyze({}))
    assert error.value.code == code and len(calls) == 1


def test_generic_provider_does_not_receive_bailian_specific_fields(settings):
    def respond(request):
        data = json.loads(request.content)
        assert "enable_thinking" not in data and "temperature" not in data
        return httpx.Response(200, json={"choices":[{"message":{"content":'{"hypotheses":[]}'}}]})
    asyncio.run(ConfigurableModel(settings,httpx.MockTransport(respond)).analyze({}))


def test_dashscope_key_alias(monkeypatch):
    monkeypatch.setenv("DASHSCOPE_API_KEY", "SYNTHETIC-BAILIAN-KEY")
    assert Settings(_env_file=None).model_api_key.get_secret_value() == "SYNTHETIC-BAILIAN-KEY"


def test_qwen4_uses_strict_schema_and_still_validates_quotes(settings, request_data):
    req, reviews, expected = prepare(request_data, TEXTS)
    settings.model_name = 'qwen4-max'
    settings.model_base_url = 'https://dashscope.aliyuncs.com/compatible-mode/v1'
    settings.model_token_limit_field = 'max_completion_tokens'
    payload = {'hypotheses': [h.model_dump() for h in req.hypotheses],
               'reviews': [{'evidence_id': r.evidence_id, 'text': r.text} for r in reviews]}
    def respond(request):
        body = json.loads(request.content)
        assert 'max_tokens' not in body and body['max_completion_tokens'] == 12000
        mode = body['response_format']
        assert mode['type'] == 'json_schema' and mode['json_schema']['strict'] is True
        schema = mode['json_schema']['schema']
        assert schema['properties']['hypotheses']['minItems'] == 3
        assert schema['$defs']['ModelHypothesis']['properties']['hypothesis_id']['enum'] == [h.id for h in req.hypotheses]
        assert schema['$defs']['ModelHypothesis']['properties']['judgments']['maxItems'] == len(reviews)
        assert schema['$defs']['Judgment']['properties']['evidence_id']['enum'] == [r.evidence_id for r in reviews]
        wire = expected.model_copy(deep=True)
        wire_reviews = json.loads(body['messages'][1]['content'])['data']['reviews']
        choices = {r['evidence_id']: r['quote_choices'] for r in wire_reviews}
        for h in wire.hypotheses:
            for j in h.judgments:
                if j.quote:
                    j.quote = choices[j.evidence_id][0]['id']
        return httpx.Response(200, json={'choices': [{'finish_reason': 'stop', 'message': {'content': wire.model_dump_json()}}]})
    output = asyncio.run(ConfigurableModel(settings, httpx.MockTransport(respond)).analyze(payload))
    assert len(EvidenceAnalyzer().analyze(req.hypotheses, reviews, output)) == 3


@pytest.mark.parametrize("body,expected", [
    ({"error": {"code": "AccessDenied.Unpurchased", "message": "SECRET-DO-NOT-ECHO"}}, "AccessDenied.Unpurchased"),
    ({"code": "Arrearage", "message": "SECRET-DO-NOT-ECHO"}, "Arrearage"),
    ({"error": {"code": "SECRET-DO-NOT-ECHO", "message": "SECRET-DO-NOT-ECHO"}}, "请核对业务空间"),
    ({"error": "SECRET-DO-NOT-ECHO"}, "请核对业务空间"),
    (["SECRET-DO-NOT-ECHO"], "请核对业务空间"),
    ({"error": {"code": None, "type": "AccessDenied", "message": "Access denied, please make sure your account is in good standing."}}, "账户余额"),
    ({"error": {"code": None, "message": "Free quota exhausted."}}, "免费额度已耗尽"),
    ({"error": {"code": "AllocationQuota.FreeTierOnly", "message": "SECRET-DO-NOT-ECHO"}}, "免费额度用完即停"),
])
def test_provider_errors_are_actionable_without_echoing_secrets(settings, body, expected):
    calls = []
    def respond(request):
        calls.append(request)
        return httpx.Response(403, json=body)
    with pytest.raises(PipelineError) as error:
        asyncio.run(ConfigurableModel(settings, httpx.MockTransport(respond)).analyze({}))
    assert error.value.code == 'MODEL_HTTP_ERROR'
    assert expected in error.value.message
    assert 'SECRET-DO-NOT-ECHO' not in error.value.message
    assert len(calls) == 1
