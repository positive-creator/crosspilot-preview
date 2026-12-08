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
        # Free HTTP monitors send HEAD; it must stay public and spend no quota.
        head = client.head('/api/health')
        assert head.status_code == 200
        assert head.content == b''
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


def test_completed_browser_analysis_survives_preview_boot_without_paid_calls(settings, request_data, tmp_path):
    import base64
    import gzip
    from pydantic import SecretStr
    from .test_review_import import ForbiddenProvider, payload
    from .conftest import SyntheticModel
    # All records in the test are synthetic; no real review is committed.
    with TestClient(create_app(settings, ForbiddenProvider(), SyntheticModel())) as client:
        response = client.post('/api/analysis/import', json=payload(request_data))
        task_id = response.json()['id']
        saved = client.get('/api/analysis/' + task_id).content
    settings.database_path = tmp_path / 'restarted.sqlite'
    settings.browser_analysis_snapshot = SecretStr(base64.b64encode(gzip.compress(saved)).decode())
    settings.preview_snapshot_enabled = True
    app = create_app(settings)
    with TestClient(app) as client:
        task = client.get('/api/analysis/' + task_id).json()
        assert task['status'] == 'complete'
        assert task['result']['collection']['usable'] == 2
        assert all(r['source'] == 'amazon_browser_import' for r in task['result']['raw_reviews'])
        assert client.get('/api/health').json()['preview_task_id'] == task_id
        ready = client.get('/api/amazon/ready-products').json()['products']
        assert ready and ready[0]['review_count'] == 2
        assert all(r['status'] == 'INSUFFICIENT' for r in task['result']['results'])
        for result in task['result']['results']:
            for evidence in result['evidence']:
                if evidence['judgment']['quote']:
                    assert evidence['judgment']['quote'] in evidence['review']['text']
