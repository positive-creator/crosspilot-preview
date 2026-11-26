from fastapi.testclient import TestClient
from backend.app.main import create_app


def test_public_preview_seeds_real_snapshot_and_blocks_spending(settings):
    settings.preview_snapshot_enabled = True
    # The guard wins even if platform variables would otherwise allow spending.
    settings.allow_data_collection = True
    settings.allow_model_calls = True
    settings.monthly_credit_budget = 50
    settings.brightdata_api_key = None
    app = create_app(settings)
    with TestClient(app) as client:
        health = client.get('/api/health').json()
        assert health['collection_authorized'] is False
        assert health['model_authorized'] is False
        assert client.get('/api/amazon/budget').json()['monthly_limit'] == 0
        task = client.get('/api/analysis/' + health['preview_task_id']).json()
        assert task['status'] == 'complete'
        assert task['result']['product']['asin'] == 'B08S35399Y'
        assert task['result']['collection']['usable'] == 0
        assert '要求登录' in task['result']['collection']['warnings'][0]
        assert task['result']['raw_reviews'] == []
        cached = client.post('/api/amazon/search', json={'keyword': 'packing cubes', 'limit': 2}).json()
        assert len(cached['products']) == 2
        assert cached['estimated_record_credits'] == 0
        assert client.post('/api/amazon/search', json={'keyword': 'uncached', 'limit': 2}).status_code == 503
    # Loading the bundled snapshot twice does not mutate the result or run jobs.
    assert create_app(settings).state.store.get_task(health['preview_task_id']).status == 'complete'
