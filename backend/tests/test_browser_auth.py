"""Synthetic sessions only; no external model or collection calls."""
import base64
import hashlib
import hmac
import json
import time
import pytest
from pydantic import SecretStr
from fastapi.testclient import TestClient
from backend.app.main import create_app
from backend.app.auth import COOKIE, DEMO_USER, DEMO_PASSWORD
from .conftest import SyntheticProvider, SyntheticModel
from .test_review_import import payload

def test_configured_thirty_call_quota_is_shared_and_bounded(tmp_path, monkeypatch):
    from backend.app.auth import BrowserAuth
    from backend.app.config import Settings
    from backend.app.errors import PipelineError
    from backend.app.storage import Store
    monkeypatch.setenv('DEMO_MODEL_DAILY_LIMIT', '30')
    config = Settings(_env_file=None, database_path=tmp_path/'quota.sqlite')
    auth = BrowserAuth(config, Store(config.database_path))
    assert auth.remaining() == 30
    for remaining in range(29, -1, -1):
        auth.reserve_model()
        assert auth.remaining() == remaining
    restored = BrowserAuth(config, Store(config.database_path))
    assert restored.remaining() == 0
    with pytest.raises(PipelineError) as failure:
        restored.reserve_model()
    assert failure.value.code == 'TRIAL_LIMIT'

def app_for(settings):
    settings.live_access_token = SecretStr('SYNTHETIC-OWNER')
    return create_app(settings, SyntheticProvider(), SyntheticModel())

def login(client):
    return client.post('/api/session/login', json={'username': DEMO_USER, 'password': DEMO_PASSWORD})

def test_trial_login_cookie_scope_and_logout(settings, request_data):
    with TestClient(app_for(settings)) as client:
        assert client.get('/api/session').json()['authenticated'] is False
        response = login(client)
        assert response.status_code == 200 and response.json()['role'] == 'demo'
        assert 'httponly' in response.headers['set-cookie'].lower()
        assert 'samesite=lax' in response.headers['set-cookie'].lower()
        assert 'SYNTHETIC-OWNER' not in response.text
        assert client.get('/api/session').json()['authenticated']
        assert client.post('/api/model/unsupported', json={}).status_code == 403

        task = client.post('/api/analysis/import', json=payload(request_data))
        assert task.status_code == 202
        result = client.get('/api/analysis/'+task.json()['id']).json()
        assert result['status'] == 'complete'
        assert all(r['analysis_kind']=='ai' for r in result['result']['results'])
        assert client.get('/api/session').json()['demo_model_remaining'] == 2
        assert client.post('/api/session/logout').status_code == 200
        assert client.get('/api/session').json()['authenticated'] is False
        assert client.post('/api/analysis/import', json=payload(request_data)).status_code == 401

def test_shared_trial_quota_survives_new_sessions_and_restarts(settings, request_data):
    settings.demo_model_daily_limit = 1
    with TestClient(app_for(settings)) as client:
        login(client)
        assert client.post('/api/analysis/import',json=payload(request_data)).status_code == 202
    with TestClient(app_for(settings)) as client:
        login(client)
        response = client.post('/api/analysis/import',json=payload(request_data))
        assert response.status_code == 429 and response.json()['error']['code']=='TRIAL_LIMIT'
        assert client.get('/api/session').json()['demo_model_remaining']==0

def test_owner_session_keeps_existing_permissions(settings, request_data):
    with TestClient(app_for(settings)) as client:
        response = client.post('/api/session/login',json={'username':'owner','password':'SYNTHETIC-OWNER'})
        assert response.status_code == 200 and response.json()['role']=='owner'
        assert client.post('/api/analysis',json=request_data).status_code == 202

def test_bad_login_tampered_cookie_and_expiration(settings, request_data):
    with TestClient(app_for(settings)) as client:
        assert client.post('/api/session/login',json={'username':'demo','password':'wrong'}).status_code==401
        assert client.post('/api/session/login',json={}).status_code==422
        login(client)
        token = client.cookies.get(COOKIE)
        body, signature = token.split('.')
        data=json.loads(base64.urlsafe_b64decode(body+'='*(-len(body)%4)))
        data['role']='owner'
        forged=base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip('=')+'.'+signature
        client.cookies.set(COOKIE,forged)
        assert client.post('/api/analysis',json=request_data).status_code==401
        data['expires']=int(time.time())-10
        expired_body=base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip('=')
        signed=expired_body+'.'+hmac.new(b'SYNTHETIC-OWNER',expired_body.encode(),hashlib.sha256).hexdigest()
        client.cookies.set(COOKIE,signed)
        assert client.get('/api/session').json()['authenticated'] is False

def test_login_and_trial_writes_reject_cross_origin(settings, request_data):
    with TestClient(app_for(settings)) as client:
        assert client.post('/api/session/login',json={'username':'demo','password':DEMO_PASSWORD},headers={'origin':'https://untrusted.example'}).status_code==403
        login(client)
        assert client.post('/api/analysis/import',json=payload(request_data),headers={'origin':'https://untrusted.example'}).status_code==403
        assert client.get('/api/session').json()['demo_model_remaining']==3

def test_production_cookie_secure(settings):
    settings.preview_snapshot_enabled=True
    with TestClient(app_for(settings),base_url='https://testserver') as client:
        response=login(client)
        assert 'secure' in response.headers['set-cookie'].lower()
        assert client.get('/api/session').json()['authenticated'] is True


def test_research_reads_require_login_and_logout_revokes_access(settings, request_data):
    with TestClient(app_for(settings)) as client:
        for path in ['/api/analysis/not-found', '/api/zhihu/search?query=bag', '/api/zhihu/status', '/api/amazon/budget']:
            assert client.get(path).status_code == 401
        assert client.get('/api/health').status_code == 200
        login(client)
        assert client.get('/api/zhihu/status').status_code == 200
        response = client.post('/api/analysis/import',json=payload(request_data))
        path = '/api/analysis/' + response.json()['id']
        assert client.get(path).status_code == 200
        client.post('/api/session/logout')
        assert client.get(path).status_code == 401


def test_demo_automatic_collection_is_bounded_and_model_quota_only_used_with_reviews(settings, request_data):
    settings.demo_collection_daily_limit = 1
    with TestClient(app_for(settings)) as client:
        login(client)
        response = client.post('/api/analysis', json=request_data)
        assert response.status_code == 202
        task = client.get('/api/analysis/' + response.json()['id']).json()
        assert task['status'] == 'complete'
        assert all(r['analysis_kind'] == 'ai' for r in task['result']['results'])
        assert client.get('/api/session').json()['demo_model_remaining'] == 2
        assert client.get('/api/session').json()['demo_collection_remaining'] == 0
        second = client.post('/api/analysis', json=request_data)
        assert second.status_code == 429 and second.json()['error']['code'] == 'TRIAL_COLLECTION_LIMIT'


def test_blocked_auto_collection_never_uses_model_quota(settings, request_data):
    from .conftest import collection
    class BlockedProvider(SyntheticProvider):
        async def fetch(self, *args, **kwargs):
            data = collection()
            data.reviews = [{'error_code':'blocked', 'error':'Sign in to see customer reviews.'}]
            return data
    settings.live_access_token = SecretStr('SYNTHETIC-OWNER')
    with TestClient(create_app(settings, BlockedProvider(), SyntheticModel())) as client:
        login(client)
        response = client.post('/api/analysis', json=request_data)
        assert response.status_code == 202
        task = client.get('/api/analysis/' + response.json()['id']).json()
        assert task['result']['collection']['review_access'] == 'login_required'
        assert all(result['analysis_kind'] == 'system' for result in task['result']['results'])
        assert client.get('/api/session').json()['demo_model_remaining'] == 3


def test_exhausted_model_quota_stops_before_collection(settings, request_data):
    settings.demo_model_daily_limit = 0
    with TestClient(app_for(settings)) as client:
        login(client)
        response = client.post('/api/analysis', json=request_data)
        assert response.status_code == 429
        assert response.json()['error']['code'] == 'TRIAL_LIMIT'
        assert client.get('/api/session').json()['demo_collection_remaining'] == 3
