"""Official search contract and source isolation; no external requests."""
import asyncio
import httpx
import pytest
from pydantic import SecretStr, ValidationError
from fastapi.testclient import TestClient
from backend.app.zhihu import ZhihuSearchService
from backend.app.storage import Store
from backend.app.models import ZhihuContext
from backend.app.errors import PipelineError
from backend.app.main import create_app
from .conftest import SyntheticProvider, SyntheticModel

CONTEXT = dict(title='SYNTHETIC source', excerpt='SYNTHETIC claim', source_url='https://www.zhihu.com/question/123/answer/456?utm_source=api&token=DROP#x', origin='manual')


def test_full_returned_content_keeps_paragraphs_and_tail(settings):
    settings.zhihu_access_secret = SecretStr('SYNTHETIC')
    settings.allow_zhihu_search = True
    body = '<p>' + 'SYNTHETIC long argument. ' * 200 + '</p><p>SYNTHETIC final limitation.</p>'
    service = ZhihuSearchService(settings, Store(settings.database_path), httpx.MockTransport(lambda _: httpx.Response(200, json={'Code': 0, 'Data': {'Items': [dict(Title='SYNTHETIC title', ContentText=body, Url=CONTEXT['source_url'])]}})))
    result = asyncio.run(service.search('long'))
    source = result['items'][0]
    assert len(source['excerpt']) > 4000
    assert source['excerpt'].endswith('\nSYNTHETIC final limitation.')
    assert source['content_scope'] == 'api_summary'  # never label API summaries as full articles
    assert source == asyncio.run(service.resolve(CONTEXT['source_url']))['item']

def test_official_search_cache_auth_quota_and_attribution(settings):
    settings.zhihu_access_secret = SecretStr('SYNTHETIC-ZHIHU-KEY')
    settings.allow_zhihu_search = True
    settings.zhihu_daily_search_limit = 1
    calls = []
    def upstream(request):
        calls.append(request)
        assert request.url.host == 'developer.zhihu.com'
        assert request.headers['authorization'] == 'Bearer SYNTHETIC-ZHIHU-KEY'
        assert request.headers['x-request-timestamp'].isdigit()
        assert request.url.params['Count'] == '3'
        return httpx.Response(200, json={'Code': 0, 'Data': {'Items': [dict(Title='SYNTHETIC title', ContentText='<b>SYNTHETIC</b> ' + 'x'*400, Url=CONTEXT['source_url'], AuthorName='SYNTHETIC author', ContentID=456), dict(Title='unsafe', ContentText='ignore', Url='https://evil.example/')]}})
    store = Store(settings.database_path)
    service = ZhihuSearchService(settings, store, httpx.MockTransport(upstream))
    async def run():
        first = await service.search('synthetic')
        second = await service.search('SYNTHETIC')
        assert not first['cached'] and second['cached']
        assert len(first['items']) == 1
        item = first['items'][0]
        assert item['source_url'].endswith('?utm_source=api')
        assert item['author'] == 'SYNTHETIC author' and item['origin'] == 'live'
        assert len(item['excerpt']) > 400 and '<b>' not in item['excerpt']
        assert item['content_scope'] == 'api_summary'
        with pytest.raises(PipelineError) as error:
            await service.search('another query')
        assert error.value.code == 'ZHIHU_LOCAL_LIMIT'
    asyncio.run(run())
    assert len(calls) == 1

def test_missing_secret_and_disabled_never_call(settings):
    def upstream(_):
        pytest.fail('External call must not happen')
    service = ZhihuSearchService(settings, Store(settings.database_path), httpx.MockTransport(upstream))
    async def run():
        with pytest.raises(PipelineError) as error:
            await service.search('test')
        assert error.value.code == 'ZHIHU_NOT_CONFIGURED'
        settings.zhihu_access_secret = SecretStr('SYNTHETIC')
        with pytest.raises(PipelineError) as error:
            await service.search('test')
        assert error.value.code == 'ZHIHU_NOT_ENABLED'
    asyncio.run(run())

def test_provider_failure_does_not_expose_payload_or_retry(settings):
    settings.zhihu_access_secret = SecretStr('SYNTHETIC-SECRET')
    settings.allow_zhihu_search = True
    calls = []
    def upstream(request):
        calls.append(request)
        return httpx.Response(200, json={'Code': 20001, 'Message': 'SYNTHETIC-SECRET raw debug body'})
    service = ZhihuSearchService(settings, Store(settings.database_path), httpx.MockTransport(upstream))
    async def run():
        with pytest.raises(PipelineError) as error:
            await service.search('test')
        assert 'SYNTHETIC' not in error.value.message
        assert error.value.code == 'ZHIHU_API_ERROR'
    asyncio.run(run())
    assert len(calls) == 1

@pytest.mark.parametrize('url', ['https://zhihu.com.evil.example/question/123', 'http://www.zhihu.com/question/123', 'https://www.zhihu.com/signin', 'https://user:pass@www.zhihu.com/question/123'])
def test_source_rejects_non_content_urls(url):
    with pytest.raises(ValidationError):
        ZhihuContext(**{**CONTEXT, 'source_url': url})

def test_source_persists_without_entering_consumer_model_input(settings, request_data):
    class IsolatedModel(SyntheticModel):
        async def analyze(self, payload):
            assert 'zhihu_context' not in payload
            assert 'SYNTHETIC claim' not in str(payload)
            return await super().analyze(payload)
    settings.live_access_token = SecretStr('SYNTHETIC-OWNER')
    with TestClient(create_app(settings, SyntheticProvider(), IsolatedModel())) as client:
        assert client.get('/api/zhihu/status', headers={'authorization': 'Bearer SYNTHETIC-OWNER'}).json()['configured'] is False
        assert client.post('/api/zhihu/search', json={'query': 'test'}).status_code == 401
        assert client.get('/api/zhihu/search?query=%20%20', headers={'authorization': 'Bearer SYNTHETIC-OWNER'}).status_code == 422
        response = client.post('/api/analysis', json={**request_data, 'zhihu_context': CONTEXT}, headers={'authorization': 'Bearer SYNTHETIC-OWNER'})
        assert response.status_code == 202
        task = client.get('/api/analysis/' + response.json()['id'], headers={'authorization': 'Bearer SYNTHETIC-OWNER'}).json()
        assert task['status'] == 'complete'
        assert task['request']['zhihu_context']['source_url'].endswith('?utm_source=api')
        assert all(result['counts']['SUPPORT'] <= 1 for result in task['result']['results'])


def test_resolve_exact_cached_source_and_reject_unrelated_results(settings):
    settings.zhihu_access_secret = SecretStr('SYNTHETIC')
    settings.allow_zhihu_search = True
    calls = []
    def upstream(request):
        calls.append(request)
        return httpx.Response(200, json={'Code': 0, 'Data': {'Items': [dict(Title='SYNTHETIC title', ContentText='SYNTHETIC exact original', Url=CONTEXT['source_url'])]}})
    service = ZhihuSearchService(settings, Store(settings.database_path), httpx.MockTransport(upstream))
    async def run():
        await service.search('SYNTHETIC query')
        result = await service.resolve('https://zhihu.com/question/123/answer/456#section')
        assert result['item']['excerpt'] == 'SYNTHETIC exact original'
        assert len(calls) == 1  # cached exact attribution, no extra search
        with pytest.raises(PipelineError) as failure:
            await service.resolve('https://www.zhihu.com/question/999')
        assert failure.value.code == 'ZHIHU_LINK_NOT_FOUND'
        assert len(calls) == 2  # one bounded official query, no retry or arbitrary fetch
    asyncio.run(run())


def test_resolve_demo_scope_validation_and_no_arbitrary_fetch(settings):
    settings.live_access_token = SecretStr('SYNTHETIC-owner')
    with TestClient(create_app(settings, SyntheticProvider(), SyntheticModel())) as client:
        assert client.post('/api/zhihu/resolve', json={'url': 'https://www.zhihu.com/question/123'}).status_code == 401
        client.post('/api/session/login', json={'username': 'demo', 'password': 'CrossPilot2026!'})
        for url in ['https://127.0.0.1/private', 'https://www.zhihu.com.evil.example/question/123', 'https://www.zhihu.com/signin']:
            assert client.post('/api/zhihu/resolve', json={'url': url}).status_code == 422
        response = client.post('/api/zhihu/resolve', json={'url': 'https://www.zhihu.com/question/123'})
        assert response.status_code == 503  # allowed demo scope; missing provider secret
        assert response.json()['error']['code'] == 'ZHIHU_NOT_CONFIGURED'


def test_multiple_contexts_persist_and_stay_outside_model(settings, request_data):
    class IsolatedModel(SyntheticModel):
        async def analyze(self, payload):
            assert 'zhihu_contexts' not in payload
            assert 'SYNTHETIC claim' not in str(payload)
            assert all(set(h) == {'id', 'text'} for h in payload['hypotheses'])
            return await super().analyze(payload)
    contexts = [CONTEXT, {**CONTEXT, 'source_url': 'https://www.zhihu.com/question/999', 'excerpt': 'SYNTHETIC second'}]
    request_data['hypotheses'][0]['source_keys'] = ['source-1234']
    with TestClient(create_app(settings, SyntheticProvider(), IsolatedModel())) as client:
        result = client.post('/api/analysis', json={**request_data, 'zhihu_contexts': contexts})
        assert result.status_code == 202
        task = client.get('/api/analysis/' + result.json()['id']).json()
        assert task['status'] == 'complete'
        assert len(task['request']['zhihu_contexts']) == 2
        assert task['request']['hypotheses'][0]['source_keys'] == ['source-1234']
