import csv
import io
from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from backend.app.shangtan import create_router, parse_reviews


@pytest.fixture
def app(tmp_path):
    app = FastAPI()
    app.include_router(create_router(tmp_path / 'shangtan.sqlite'))
    return app


def initialized(app):
    client = TestClient(app)
    assert client.get('/api/shangtan/status').status_code == 200
    return client


def analyze(client, text=None):
    example = client.get('/api/shangtan/example').json()
    return client.post('/api/shangtan/analyses', json={
        'product': '饮水机', 'source': '合成测试', 'authorized': True,
        'synthetic': True, 'csv_text': text or example['csv_text']})


def test_preview_unlock_repeat_refund_and_isolation(app):
    a, b = initialized(app), initialized(app)
    response = analyze(a)
    assert response.status_code == 200
    report = response.json()
    rid = report['id']
    assert report['valid_count'] == 48 and len(report['topics']) == 1
    assert report['plan'] is None and report['unlocked'] is False
    assert report['mode'] == '本地规则分析'
    assert analyze(a).json()['id'] == rid
    assert b.get(f'/api/shangtan/reports/{rid}').status_code == 404
    assert len(b.get('/api/shangtan/reports').json()) == 0
    order = a.post('/api/shangtan/orders', json={'report_id': rid, 'amount': 1}).json()
    oid = order['id']
    assert order['amount'] == 490
    assert a.post('/api/shangtan/orders', json={'report_id': rid}).json()['id'] == oid
    assert b.post(f'/api/shangtan/orders/{oid}/demo-confirm').status_code == 404
    for _ in range(3):
        assert a.post(f'/api/shangtan/orders/{oid}/demo-confirm').json()['status'] == 'DEMO_PAID'
    full = a.get(f'/api/shangtan/reports/{rid}').json()
    assert full['unlocked'] and len(full['topics']) == full['topic_count'] > 1
    assert len(full['plan']) == 3
    for _ in range(2):
        assert a.post('/api/shangtan/refunds', json={'order_id': oid, 'reason': 'test'}).json()['status'] == 'DEMO_REFUNDED'
    assert not a.get(f'/api/shangtan/reports/{rid}').json()['unlocked']
    assert a.post(f'/api/shangtan/orders/{oid}/demo-confirm').status_code == 409
    assert b.delete(f'/api/shangtan/reports/{rid}').status_code == 404
    assert a.delete(f'/api/shangtan/reports/{rid}').status_code == 200
    assert a.get(f'/api/shangtan/reports/{rid}').status_code == 404


def test_consent_and_csv_validation(app):
    client = initialized(app)
    assert client.post('/api/shangtan/analyses', json={'product': 'x', 'csv_text': 'review_id,text\nx,clean'}).status_code == 422
    assert analyze(client, 'wrong,headers\na,b').status_code == 422
    assert analyze(client, 'review_id,text,rating\na,clean,9').status_code == 422
    result = analyze(client, 'review_id,text,rating\na,hard to clean,2\na,clean,2\nb,,3\nc,noise,').json()
    assert result['valid_count'] == 2 and len(result['rejected']) == 2
    assert not result['sample_sufficient']
    assert TestClient(app).post('/api/shangtan/analyses', json={'product': 'x', 'authorized': True, 'csv_text': 'review_id,text\nx,clean'}).status_code == 401


def test_rejects_over_500():
    with pytest.raises(Exception) as exc:
        parse_reviews('review_id,text\n' + '\n'.join(f'{i},clean' for i in range(501)))
    assert exc.value.status_code == 422


def test_llm_env_precedence(monkeypatch):
    from backend.app.shangtan import model_config
    for key, value in {'LLM_API_URL': 'https://example.com/v1', 'LLM_API_KEY': 'test-key', 'LLM_MODEL': 'test-model', 'MODEL_BASE_URL': 'https://wrong.example.com', 'MODEL_API_KEY': 'wrong'}.items():
        monkeypatch.setenv(key, value)
    assert model_config() == ('https://example.com/v1', 'test-key', 'test-model')


def test_model_failure_has_honest_fallback(app, monkeypatch):
    import httpx
    async def fail(*args, **kwargs):
        raise httpx.ConnectError('fake endpoint offline')
    monkeypatch.setattr(httpx.AsyncClient, 'post', fail)
    for key, value in {'LLM_API_URL': 'https://example.com/v1', 'LLM_API_KEY': 'test', 'LLM_MODEL': 'test'}.items():
        monkeypatch.setenv(key, value)
    client = initialized(app)
    example = client.get('/api/shangtan/example').json()
    result = client.post('/api/shangtan/analyses', json={'product': 'test', 'authorized': True, 'csv_text': example['csv_text'], 'use_llm': True}).json()
    assert result['mode'] == '本地规则分析'
    assert '降级' in result['notice']


def test_grounded_llm_response(app, monkeypatch):
    import httpx
    async def respond(*args, **kwargs):
        return httpx.Response(200, request=httpx.Request('POST', 'https://example.com'), json={'choices': [{'message': {'content': '{"topics":[{"topic_id":"clean","opportunity":"测试可拆卸结构","validation":"让用户清洁样品并计时","evidence_ids":["SYN-001"]}]}'}}]})
    monkeypatch.setattr(httpx.AsyncClient, 'post', respond)
    for key, value in {'LLM_API_URL': 'https://example.com/v1', 'LLM_API_KEY': 'test', 'LLM_MODEL': 'test'}.items():
        monkeypatch.setenv(key, value)
    client = initialized(app)
    example = client.get('/api/shangtan/example').json()
    result = client.post('/api/shangtan/analyses', json={'product': 'test', 'authorized': True, 'csv_text': example['csv_text'], 'use_llm': True}).json()
    assert result['mode'] == 'AI 辅助分析'
