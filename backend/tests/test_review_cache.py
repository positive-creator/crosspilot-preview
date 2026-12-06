"""SYNTHETIC records prove cache reuse preserves provenance without collection."""
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from pydantic import SecretStr
from backend.app.main import create_app
from backend.app.models import CollectionStats
from backend.app.review_cache import saved_reviews, ready_products
from .conftest import SyntheticModel
from .test_review_import import ForbiddenProvider, payload


def test_saved_reviews_run_new_ai_without_provider_permission_or_collection_quota(settings, request_data):
    settings.live_access_token = SecretStr('SYNTHETIC-OWNER')
    settings.demo_collection_daily_limit = 0
    app = create_app(settings, ForbiddenProvider(), SyntheticModel())
    with TestClient(app) as client:
        client.post('/api/session/login', json={'username':'demo','password':'CrossPilot2026!'})
        initial = client.post('/api/analysis/import', json=payload(request_data))
        original = client.get('/api/analysis/' + initial.json()['id']).json()
        settings.allow_data_collection = False
        settings.brightdata_api_key = None
        products = client.get('/api/amazon/ready-products').json()['products']
        assert products[0]['review_count'] == 2
        assert products[0]['source'] == '登录浏览器导入'
        before = client.get('/api/session').json()
        response = client.post('/api/analysis', json=request_data)
        assert response.status_code == 202
        task = client.get('/api/analysis/' + response.json()['id']).json()
        assert task['status'] == 'complete'
        assert task['id'] != original['id']
        assert task['result']['collection']['review_access'] == 'cached'
        assert all(result['analysis_kind'] == 'ai' for result in task['result']['results'])
        assert task['result']['raw_reviews'] == original['result']['raw_reviews']
        assert '并非重新抓取' in task['result']['applicability']
        after = client.get('/api/session').json()
        assert after['demo_model_remaining'] == before['demo_model_remaining'] - 1
        assert after['demo_collection_remaining'] == before['demo_collection_remaining'] == 0
        assert client.post('/api/analysis', json={**request_data,'cached':True}).status_code == 422


def test_blocked_or_empty_collection_never_erases_positive_review_cache(settings, request_data):
    app = create_app(settings, ForbiddenProvider(), SyntheticModel())
    with TestClient(app) as client:
        client.post('/api/analysis/import', json=payload(request_data))
    store = app.state.store
    saved = saved_reviews(store, request_data['asin_or_url'], 'US')
    assert saved and len(saved.reviews) == 2
    store.save_collection(saved.product, [], CollectionStats(usable=0, review_access='login_required'))
    assert saved_reviews(store, saved.product.asin, 'US').reviews == saved.reviews


def test_saved_sister_reviews_retain_actual_scope(settings, request_data):
    app = create_app(settings, ForbiddenProvider(), SyntheticModel())
    with TestClient(app) as client:
        client.post('/api/analysis/import', json=payload(request_data))
    store = app.state.store
    saved = saved_reviews(store, request_data['asin_or_url'], 'US')
    saved.reviews[0].review_domain = 'www.amazon.ca'
    store.save_collection(saved.product, saved.reviews, saved.stats)
    reused = saved_reviews(store, saved.product.asin, 'US')
    assert reused.stats.review_access == 'cached'
    assert reused.stats.review_source_domain == 'www.amazon.ca'
    assert reused.reviews[0].review_domain == 'www.amazon.ca'


def test_cache_rejects_stale_wrong_product_or_missing_provenance(settings, request_data):
    app = create_app(settings, ForbiddenProvider(), SyntheticModel())
    with TestClient(app) as client:
        client.post('/api/analysis/import', json=payload(request_data))
    store = app.state.store
    saved = saved_reviews(store, request_data['asin_or_url'], 'US')
    assert saved_reviews(store, saved.product.asin, 'DE') is None
    saved.reviews[0].retrieved_at = (datetime.now(timezone.utc) - timedelta(days=31)).isoformat()
    store.save_collection(saved.product, saved.reviews, saved.stats)
    assert not ready_products(store)
    saved.reviews[0].retrieved_at = datetime.now(timezone.utc).isoformat()
    saved.reviews[0].source_url = 'https://untrusted.example/review/123'
    store.save_collection(saved.product, saved.reviews, saved.stats)
    assert not ready_products(store)
