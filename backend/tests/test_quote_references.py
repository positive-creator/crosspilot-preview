import asyncio
import json
import httpx
import pytest
from backend.app.engine import ConfigurableModel, quote_reference_payload
from backend.app.errors import PipelineError
from .conftest import output_for

def test_quote_choices_cover_source_without_modifying_text():
    text = 'SYNTHETIC source with apostrophe\u2019 and newline\n' * 30
    payload = {'reviews': [{'evidence_id': 'r1', 'text': text}]}
    wired, lookup = quote_reference_payload(payload)
    assert payload['reviews'][0].keys() == {'evidence_id', 'text'}
    assert wired['reviews'][0]['text'] == text
    assert len(lookup) > 1
    for evidence_id, quote in lookup.values():
        assert evidence_id == 'r1' and quote in text and len(quote) <= 320
    assert text.rstrip().endswith(list(lookup.values())[-1][1][-30:])

@pytest.mark.parametrize('bad', ['unknown', 'other_review'])
def test_quote_reference_must_exist_and_belong_to_review(settings, bad):
    settings.model_name = 'qwen4-max'
    settings.model_base_url = 'https://dashscope.aliyuncs.com/compatible-mode/v1'
    payload = {'hypotheses':[{'id':'capacity','text':'Capacity'}], 'reviews':[
        {'evidence_id':'r1','text':'More capacity is better for my trips.'},
        {'evidence_id':'r2','text':'More capacity is bulky; I prefer smaller.'}]}
    calls = []
    def respond(request):
        calls.append(request)
        data = json.loads(request.content)
        allowed = data['response_format']['json_schema']['schema']['$defs']['Judgment']['properties']['quote']['enum']
        assert allowed == ['', 'q0_0', 'q1_0']
        output = output_for(payload)
        output.hypotheses[0].judgments[0].quote = 'unknown' if bad == 'unknown' else 'q1_0'
        return httpx.Response(200,json={'choices':[{'finish_reason':'stop','message':{'content':output.model_dump_json()}}]})
    with pytest.raises(PipelineError) as error:
        asyncio.run(ConfigurableModel(settings,httpx.MockTransport(respond)).analyze(payload))
    assert error.value.code == 'MODEL_QUOTE_INVALID'
    assert len(calls) == 1
