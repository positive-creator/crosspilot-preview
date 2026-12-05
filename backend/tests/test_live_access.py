"""Synthetic tests: no external or paid requests."""
from fastapi.testclient import TestClient
from pydantic import SecretStr
from backend.app.main import create_app
from .conftest import SyntheticProvider, SyntheticModel


def test_live_access_protects_research_reads_and_paid_routes(settings, request_data):
    settings.live_access_token = SecretStr("SYNTHETIC-OWNER-CODE")
    settings.preview_snapshot_enabled = True
    provider = SyntheticProvider()
    with TestClient(create_app(settings, provider, SyntheticModel())) as client:
        health = client.get('/api/health').json()
        assert health['live_access_required'] is True
        assert health['collection_authorized'] and health['model_authorized']
        assert 'SYNTHETIC-OWNER-CODE' not in str(health)
        assert client.get('/api/analysis/' + health['preview_task_id']).status_code == 401
        assert client.get('/api/analysis/' + health['preview_task_id'], headers={'authorization': 'Bearer SYNTHETIC-OWNER-CODE'}).status_code == 200
        for path, body in [('/api/analysis', request_data), ('/api/amazon/search', {'keyword': 'test'}), ('/api/model/check', {})]:
            for code in ['', 'wrong', '错误访问码']:
                headers = {'authorization': 'Bearer ' + code} if code.isascii() else {}
                assert client.post(path, json=body, headers=headers).status_code == 401
        assert provider.calls == 0
        response = client.post('/api/analysis', json=request_data, headers={'authorization': 'Bearer SYNTHETIC-OWNER-CODE'})
        assert response.status_code == 202
        task = client.get('/api/analysis/' + response.json()['id'], headers={'authorization': 'Bearer SYNTHETIC-OWNER-CODE'}).json()
        assert task['status'] == 'complete'
        assert provider.calls == 1


def test_model_probe_rejects_unauthorized_calls_before_network(settings):
    settings.live_access_token = SecretStr("SYNTHETIC-OWNER-CODE")
    with TestClient(create_app(settings)) as client:
        assert client.post('/api/model/check').json()['error']['code'] == 'LOGIN_REQUIRED'


def test_model_probe_is_fixed_and_bounded(settings, monkeypatch):
    from backend.app.engine import ConfigurableModel
    from backend.app.models import ModelOutput
    calls = []
    async def probe(model, payload):
        assert model.settings.model_max_tokens == 512
        assert payload['hypotheses'] == [] and payload['reviews'] == []
        calls.append(payload)
        return ModelOutput(hypotheses=[])
    monkeypatch.setattr(ConfigurableModel, 'analyze', probe)
    with TestClient(create_app(settings)) as client:
        assert client.post('/api/model/check').json()['status'] == 'ok'
    assert len(calls) == 1
