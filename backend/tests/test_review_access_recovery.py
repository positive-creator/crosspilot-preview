"""Blocked upstream access must not be retried by changing review limits."""
import asyncio
import json
from datetime import datetime, timedelta, timezone
import httpx
from backend.app.provider import AmazonDataProvider, review_access_issue
from backend.app.models import Marketplace
from .conftest import ASIN

def test_block_cooldown_applies_across_limits_and_provider_instances(settings):
    calls = []
    def respond(request):
        calls.append(request)
        if request.method == 'POST':
            body = json.loads(request.content)[0]
            return httpx.Response(200, json={'snapshot_id': 'sd_TEST_reviews' if 'max_reviews' in body else 'sd_TEST_products'})
        if '/progress/' in request.url.path:
            return httpx.Response(200, json={'status': 'ready'})
        return httpx.Response(200, json=[{'error_code': 'blocked', 'error': 'Sign in to see customer reviews.'}] if 'reviews' in request.url.path else [{'asin': ASIN, 'title': 'SYNTHETIC'}])
    provider = AmazonDataProvider(settings, httpx.MockTransport(respond))
    first = asyncio.run(provider.fetch(ASIN, Marketplace.US, 2, lambda _: None, lambda *args: None))
    assert review_access_issue(first.reviews) == 'login_required'
    count = len(calls)
    second_provider = AmazonDataProvider(settings, httpx.MockTransport(respond))
    second = asyncio.run(second_provider.fetch(ASIN, Marketplace.US, 3, lambda _: None, lambda *args: None))
    assert second == first and len(calls) == count
    assert provider.budget.review_block(f'DE:{ASIN}') is None
    with provider.budget._connect() as db:
        db.execute('UPDATE review_access_blocks SET created_at=?', ((datetime.now(timezone.utc)-timedelta(days=2)).isoformat(),))
    assert provider.budget.review_block(f'US:{ASIN}') is None

def test_robot_block_and_login_are_distinct_and_partial_rows_are_not_all_blocked():
    assert review_access_issue([{'error_code': 'blocked', 'error': 'Robot check'}]) == 'blocked'
    assert review_access_issue([{'error_code': 'blocked', 'error': 'Sign-in'}, {'review_text': 'SYNTHETIC'}]) is None
