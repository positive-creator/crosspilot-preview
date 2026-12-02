"""Synthetic network fixtures only: budget, replay, cache and data-only flow."""
import asyncio
import json
import httpx
import pytest
from fastapi.testclient import TestClient
from backend.app.budget import BudgetLedger
from backend.app.errors import PipelineError
from backend.app.main import create_app
from backend.app.models import Marketplace
from backend.app.provider import AmazonDataProvider
from .conftest import ASIN, rows, SyntheticProvider


def test_budget_persists_across_instances_and_rejects_overrun(tmp_path):
    path = tmp_path / 'ledger.sqlite'
    BudgetLedger(path, 5).reserve(3)
    ledger = BudgetLedger(path, 5)
    with pytest.raises(PipelineError):
        ledger.reserve(3)
    assert ledger.summary()['remaining_local_budget'] == 2


def test_unknown_post_keeps_reservation_and_blocks_repeat(settings):
    calls = []
    def respond(req):
        calls.append(req)
        raise httpx.ReadTimeout('synthetic secret', request=req)
    provider = AmazonDataProvider(settings, httpx.MockTransport(respond))
    for expected in ['PROVIDER_TIMEOUT', 'COLLECTION_UNRESOLVED']:
        with pytest.raises(PipelineError) as exc:
            asyncio.run(provider.search('synthetic', Marketplace.US, 2, lambda _: None, lambda *a: None))
        assert exc.value.code == expected
    assert len(calls) == 1
    assert provider.budget.summary()['reserved_or_delivered_credits'] == 2


def test_search_limits_and_cache_survive_new_provider(settings):
    calls = []
    def respond(req):
        calls.append(req)
        if req.method == 'POST':
            assert isinstance(json.loads(req.content), list) and len(json.loads(req.content)) == 1
            assert req.url.params['limit_per_input'] == '2'
            return httpx.Response(200, json={'snapshot_id': 'sd_SYNTHETIC_SEARCH'})
        if '/progress/' in str(req.url):
            return httpx.Response(200, json={'status': 'ready'})
        return httpx.Response(200, json=[{'asin': ASIN, 'name': 'SYNTHETIC'}])
    transport = httpx.MockTransport(respond)
    for _ in range(2):
        provider = AmazonDataProvider(settings, transport)
        result = asyncio.run(provider.search('synthetic', Marketplace.US, 2, lambda _: None, lambda *a: None))
        assert result[0][0]['asin'] == ASIN
    assert len(calls) == 3  # One POST, one progress, one download total.
    assert provider.budget.summary()['reserved_or_delivered_credits'] == 1


def test_no_model_mode_displays_evidence_without_fake_judgments(settings, request_data):
    settings.allow_model_calls = False
    settings.model_api_key = None
    class NeverCallModel:
        async def analyze(self, _):
            raise AssertionError('model must remain off')
    with TestClient(create_app(settings, SyntheticProvider(), NeverCallModel())) as client:
        task = client.post('/api/analysis', json=request_data).json()
        result = client.get('/api/analysis/' + task['id']).json()
        assert result['status'] == 'complete', result
        assert result['result']['results'][0]['analysis_kind'] == 'system'
        assert len(result['result']['results'][0]['evidence']) == 3
        assert result['result']['results'][0]['copy_a'] == ''


def test_search_api_cache_dedup_and_read_only_budget(settings):
    class SearchFixture:
        calls = 0
        async def search(self, *args):
            self.calls += 1
            return [{'asin': ASIN, 'name': 'SYNTHETIC'}, {'asin': ASIN}], 'sd_SYNTHETIC_SEARCH'
    provider = SearchFixture()
    with TestClient(create_app(settings, provider)) as client:
        payload = {'keyword': 'synthetic', 'marketplace': 'US', 'limit': 2}
        first = client.post('/api/amazon/search', json=payload).json()
        assert len(first['products']) == 1 and first['duplicates'] == 1
        second = client.post('/api/amazon/search', json=payload).json()
        assert second['estimated_record_credits'] == 0 and provider.calls == 1
        assert client.get('/api/amazon/budget').json()['reserved_or_delivered_credits'] == 0


def test_remote_overrun_stops_and_records_actual(settings):
    def respond(req):
        if req.method == 'POST':
            return httpx.Response(200, json={'snapshot_id': 'sd_SYNTHETIC_OVERRUN'})
        if '/progress/' in str(req.url):
            return httpx.Response(200, json={'status': 'ready'})
        return httpx.Response(200, json=[{'asin': ASIN}] * 3)
    provider = AmazonDataProvider(settings, httpx.MockTransport(respond))
    with pytest.raises(PipelineError) as exc:
        asyncio.run(provider.search('synthetic', Marketplace.US, 2, lambda _: None, lambda *a: None))
    assert exc.value.code == 'PROVIDER_CAP_EXCEEDED'
    assert provider.budget.summary()['reserved_or_delivered_credits'] == 3


def test_budget_accumulates_different_size_reservations(tmp_path):
    ledger = BudgetLedger(tmp_path / 'budget.sqlite', 5)
    for amount in (2, 1, 2):
        ledger.reserve(amount)
    assert ledger.summary()['reserved_or_delivered_credits'] == 5
    with pytest.raises(PipelineError):
        ledger.reserve(1)


def test_blocked_reviews_show_real_product_and_explicit_gap_without_model(settings, request_data):
    from .conftest import collection
    class BlockedProvider:
        async def fetch(self, *args):
            data = collection()
            data.reviews = [{'error_code': 'blocked', 'error': 'Sign in to see customer reviews.'}]
            return data
    class NeverCallModel:
        async def analyze(self, payload):
            raise AssertionError('blocked comments must never reach the model')
    with TestClient(create_app(settings, BlockedProvider(), NeverCallModel())) as client:
        task = client.post('/api/analysis', json=request_data).json()
        result = client.get('/api/analysis/' + task['id']).json()
        assert result['status'] == 'complete'
        result = result['result']
        assert result['product']['asin'] == ASIN
        assert result['collection']['usable'] == 0
        assert result['collection']['invalid'] == 1
        assert result['collection']['review_access'] == 'login_required'
        assert '要求登录' in result['collection']['warnings'][0]
        assert result['results'][0]['evidence'] == []
        assert '未取得可用评论' in result['results'][0]['ai_summary']
        assert result['results'][0]['copy_a'] == ''
