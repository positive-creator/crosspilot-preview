"""SYNTHETIC outline responses; no external model requests."""
import asyncio
import json
import httpx
import pytest
from fastapi.testclient import TestClient
from backend.app.outline import OutlineService, OutlineRequest
from backend.app.storage import Store
from backend.app.errors import PipelineError
from backend.app.main import create_app
from .test_zhihu import CONTEXT
from .conftest import SyntheticProvider, SyntheticModel


def outline_request():
    return OutlineRequest(sources=[{'key': 'source-1234', 'context': CONTEXT}])


def output():
    return {'items': [{'key': 'source-1234', 'summary': '合成测试：短途出行更重视便携与取物。', 'points': ['合成：容量与便携存在取舍。'], 'conditions': '合成：短途场景。', 'caveats': '合成：未取得全文。', 'question': '合成测试：轻巧与取物方便是否比容量更重要？', 'search_keyword': 'travel bags'}]}


def test_outline_reads_tail_of_full_source_and_rejects_oversize_batch(settings):
    from pydantic import ValidationError
    long = {**CONTEXT, 'excerpt': 'SYNTHETIC context. ' * 500 + 'FINAL_ARGUMENT', 'content_scope': 'manual_text'}
    request = OutlineRequest(sources=[{'key': 'source-1234', 'context': long}])
    def upstream(req):
        payload = json.loads(req.content)
        assert 'FINAL_ARGUMENT' in payload['messages'][1]['content']
        result = output()
        result['items'][0]['summary'] = '合成完整概括：' + '场景与取舍需要结合论证。' * 40
        return httpx.Response(200, json={'choices': [{'finish_reason':'stop', 'message':{'content':json.dumps(result)}}]})
    result = asyncio.run(OutlineService(settings, Store(settings.database_path), httpx.MockTransport(upstream)).outline(request))
    assert len(result['items'][0]['summary']) > 60
    assert result['items'][0]['points']
    with pytest.raises(ValidationError):
        OutlineRequest(sources=[{'key':f'source-{i}', 'context':{**long,'excerpt':'x'*40000}} for i in range(2)])


def test_outline_uses_one_model_call_validates_and_reuses_cache(settings):
    calls, reservations = [], []
    def upstream(request):
        calls.append(request)
        body = json.loads(request.content)
        assert body['model'] == settings.model_name
        assert body['max_tokens'] <= 6000
        assert 'SYNTHETIC claim' in str(body['messages'])
        return httpx.Response(200, json={'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(output())}}]})
    service = OutlineService(settings, Store(settings.database_path), httpx.MockTransport(upstream))
    async def run():
        first = await service.outline(outline_request(), lambda: reservations.append(1))
        second = await service.outline(outline_request(), lambda: reservations.append(1))
        assert not first['cached'] and second['cached']
        assert first['items'] == output()['items']
    asyncio.run(run())
    assert len(calls) == len(reservations) == 1


def test_search_batch_overviews_are_reused_for_selected_subset(settings):
    calls, reservations = [], []
    def upstream(request):
        calls.append(1)
        sources = json.loads(json.loads(request.content)['messages'][1]['content'])['sources']
        result = {'items': [{**output()['items'][0], 'key': source['key']} for source in sources]}
        return httpx.Response(200, json={'choices':[{'finish_reason':'stop','message':{'content':json.dumps(result)}}]})
    service = OutlineService(settings, Store(settings.database_path), httpx.MockTransport(upstream))
    batch = OutlineRequest(sources=[{'key':f'source-{i}', 'context':{**CONTEXT, 'excerpt':f'SYNTHETIC source {i}'}} for i in range(3)])
    async def run():
        await service.outline(batch, lambda: reservations.append(1))
        subset = await service.outline(OutlineRequest(sources=batch.sources[:2]), lambda: reservations.append(1))
        assert subset['cached'] and len(subset['items']) == 2
        changed = OutlineRequest(sources=[{'key':'source-0','context':{**CONTEXT,'excerpt':'SYNTHETIC revised source'}}])
        assert not (await service.outline(changed, lambda: reservations.append(1)))['cached']
    asyncio.run(run())
    assert len(calls) == len(reservations) == 2


@pytest.mark.parametrize('kind', ['wrong-key', 'too-long', 'http-failure'])
def test_outline_rejects_invalid_output_without_retries_or_secret_echo(settings, kind):
    calls = []
    def upstream(request):
        calls.append(request)
        if kind == 'http-failure':
            return httpx.Response(403, text='SYNTHETIC-PRIVATE-KEY')
        payload = output()
        if kind == 'wrong-key': payload['items'][0]['key'] = 'source-9999'
        if kind == 'too-long': payload['items'][0]['summary'] = '合成' * 700
        return httpx.Response(200, json={'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(payload)}}]})
    service = OutlineService(settings, Store(settings.database_path), httpx.MockTransport(upstream))
    async def run():
        with pytest.raises(PipelineError) as failure:
            await service.outline(outline_request())
        assert 'PRIVATE' not in failure.value.message
    asyncio.run(run())
    assert len(calls) == 1


def test_demo_outline_scope_and_shared_model_quota(settings):
    from pydantic import SecretStr
    settings.live_access_token = SecretStr('SYNTHETIC-OWNER')
    app = create_app(settings, SyntheticProvider(), SyntheticModel())
    app.state.outlines.transport = httpx.MockTransport(lambda request: httpx.Response(200, json={'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(output())}}]}))
    with TestClient(app) as client:
        assert client.post('/api/zhihu/outline', json=outline_request().model_dump()).status_code == 401
        client.post('/api/session/login', json={'username': 'demo', 'password': 'CrossPilot2026!'})
        assert client.post('/api/zhihu/outline', json=outline_request().model_dump()).status_code == 200
        assert client.get('/api/session').json()['demo_model_remaining'] == 2
        assert client.post('/api/zhihu/outline', json=outline_request().model_dump()).json()['cached']
        assert client.get('/api/session').json()['demo_model_remaining'] == 2
