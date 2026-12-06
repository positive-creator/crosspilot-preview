"""Sister-storefront recovery for storefronts that gate reviews behind a sign-in.

These tests use synthetic transport and synthetic review text only. They never call
Amazon or Bright Data, and they assert the two properties that matter: the fallback
only ever reads an allow-listed public storefront, and provenance is never blurred.
"""
import asyncio
import json

import httpx
import pytest

from backend.app.errors import PipelineError
from backend.app.models import Marketplace, REVIEW_DOMAINS, REVIEW_FALLBACK_DOMAINS
from backend.app.normalizer import AmazonDataNormalizer, review_link, review_permalink, review_site
from backend.app.provider import AmazonDataProvider, review_access_issue
from .conftest import ASIN

BLOCKED = [{'error_code': 'blocked', 'error': 'Sign in to see customer reviews.'}]


def _transport(blocked_hosts, review_rows, hosts_seen):
    """Serve products everywhere; serve reviews only from `blocked_hosts`-free hosts."""

    def respond(request):
        if request.method == 'POST':
            body = json.loads(request.content)[0]
            url = body.get('url', '')
            host = url.split('/')[2]
            hosts_seen.append(host)
            is_review = 'max_reviews' in body
            kind = 'reviews' if is_review else 'products'
            return httpx.Response(200, json={'snapshot_id': f'sd_TEST_{kind}_{len(hosts_seen)}'})
        if '/progress/' in request.url.path:
            return httpx.Response(200, json={'status': 'ready'})
        if 'reviews' in request.url.path:
            return httpx.Response(200, json=review_rows)
        return httpx.Response(200, json=[{'asin': ASIN, 'title': 'SYNTHETIC'}])

    return httpx.MockTransport(respond)


def test_blocked_storefront_falls_back_to_sister_storefront(settings):
    hosts_seen = []
    rows = [{'asin': ASIN, 'review_id': 'R1', 'review_text': 'SYNTHETIC sister review',
             'rating': 5, 'url': f'https://www.amazon.ca/gp/customer-reviews/R1'}]

    def respond(request):
        if request.method == 'POST':
            body = json.loads(request.content)[0]
            host = body.get('url', '').split('/')[2]
            hosts_seen.append(host)
            is_review = 'max_reviews' in body
            if not is_review:
                return httpx.Response(200, json={'snapshot_id': 'sd_TEST_products'})
            # The requested storefront blocks; the sister storefront serves text.
            suffix = 'ca' if 'amazon.ca' in host else 'blocked'
            return httpx.Response(200, json={'snapshot_id': f'sd_TEST_reviews_{suffix}'})
        if '/progress/' in request.url.path:
            return httpx.Response(200, json={'status': 'ready'})
        if 'reviews_ca' in request.url.path:
            return httpx.Response(200, json=rows)
        if 'reviews' in request.url.path:
            return httpx.Response(200, json=BLOCKED)
        return httpx.Response(200, json=[{'asin': ASIN, 'title': 'SYNTHETIC'}])

    provider = AmazonDataProvider(settings, httpx.MockTransport(respond))
    traced = []
    result = asyncio.run(provider.fetch(ASIN, Marketplace.US, 2, lambda _: None,
                                        lambda kind, sid, payload: traced.append((kind, sid))))
    provider.budget.__dict__.setdefault('_traced', traced)

    assert review_access_issue(result.reviews) is None
    assert result.reviews[0]['review_text'] == 'SYNTHETIC sister review'
    # Never read a storefront outside the allow-list for this marketplace.
    allowed = set(REVIEW_DOMAINS[Marketplace.US])
    assert all(host in allowed for host in hosts_seen), hosts_seen
    # hosts_seen: [products, primary reviews, sister reviews]
    assert hosts_seen[0] == 'www.amazon.com'
    assert hosts_seen[2] == 'www.amazon.ca'
    review_snapshots = [sid for kind, sid in traced if kind == 'reviews']
    assert 'sd_TEST_reviews_blocked' in review_snapshots
    assert 'sd_TEST_reviews_ca' in review_snapshots
    # The collection names every snapshot it consulted, in order.
    assert result.snapshot_ids == ['sd_TEST_products',
                                   'sd_TEST_reviews_blocked', 'sd_TEST_reviews_ca']


def test_all_sister_storefronts_blocked_keeps_blocked_state(settings):
    hosts_seen = []

    def respond(request):
        if request.method == 'POST':
            body = json.loads(request.content)[0]
            hosts_seen.append(body.get('url', '').split('/')[2])
            if 'max_reviews' in body:
                return httpx.Response(200, json={'snapshot_id': f'sd_TEST_r{len(hosts_seen)}'})
            return httpx.Response(200, json={'snapshot_id': 'sd_TEST_p'})
        if '/progress/' in request.url.path:
            return httpx.Response(200, json={'status': 'ready'})
        # Dispatch on the snapshot the POST returned, not on the URL shape.
        snapshot = request.url.path.rsplit('/', 1)[-1]
        if snapshot.startswith('sd_TEST_r'):
            return httpx.Response(200, json=BLOCKED)
        return httpx.Response(200, json=[{'asin': ASIN, 'title': 'SYNTHETIC'}])

    provider = AmazonDataProvider(settings, httpx.MockTransport(respond))
    result = asyncio.run(provider.fetch(ASIN, Marketplace.US, 2, lambda _: None, lambda *a: None))

    assert review_access_issue(result.reviews) == 'login_required'
    # Products, then the primary storefront, then each allow-listed sister, and no others.
    assert hosts_seen[0] == 'www.amazon.com'
    assert hosts_seen[1:] == ['www.amazon.com', *REVIEW_FALLBACK_DOMAINS[Marketplace.US]]
    # A fully blocked read is still cooled down so the next run does not pay again.
    assert provider.budget.review_block(f'US:{ASIN}') is not None


def test_fallback_stops_when_monthly_budget_is_spent(settings):
    settings.monthly_credit_budget = 5
    hosts_seen = []

    def respond(request):
        if request.method == 'POST':
            body = json.loads(request.content)[0]
            hosts_seen.append(body.get('url', '').split('/')[2])
            if 'max_reviews' in body:
                return httpx.Response(200, json={'snapshot_id': f'sd_TEST_r{len(hosts_seen)}'})
            return httpx.Response(200, json={'snapshot_id': 'sd_TEST_p'})
        if '/progress/' in request.url.path:
            return httpx.Response(200, json={'status': 'ready'})
        # Dispatch on the snapshot the POST returned, not on the URL shape.
        snapshot = request.url.path.rsplit('/', 1)[-1]
        if snapshot.startswith('sd_TEST_r'):
            return httpx.Response(200, json=BLOCKED)
        return httpx.Response(200, json=[{'asin': ASIN, 'title': 'SYNTHETIC'}])

    provider = AmazonDataProvider(settings, httpx.MockTransport(respond))
    result = asyncio.run(provider.fetch(ASIN, Marketplace.US, 2, lambda _: None, lambda *a: None))

    assert review_access_issue(result.reviews) == 'login_required'
    # Budget exhaustion must stop the chain instead of raising a billing error:
    # with 5 credits and 2 requested records, work stops before exhausting the list.
    assert len(hosts_seen) < 1 + 1 + len(REVIEW_FALLBACK_DOMAINS[Marketplace.US])
    assert review_access_issue(result.reviews) == 'login_required'


def test_sister_review_link_is_kept_and_labelled():
    ca = f'https://www.amazon.ca/gp/customer-reviews/R1ABCDEF'
    assert review_site(ca, Marketplace.US) == 'www.amazon.ca'
    assert review_site(f'https://www.amazon.com/gp/customer-reviews/R1ABCDEF', Marketplace.US) == 'direct'
    assert review_link(ca, Marketplace.US) == ca
    # A storefront outside the allow-list is a different market, not a blocked read.
    assert review_site('https://www.amazon.co.jp/gp/customer-reviews/R1ABCDEF', Marketplace.US) is False
    assert review_link('https://www.amazon.co.jp/gp/customer-reviews/R1ABCDEF', Marketplace.US) is None
    # Credentials or a non-default port still disqualify a review link.
    assert review_link('https://user:pass@www.amazon.ca/gp/customer-reviews/R1', Marketplace.US) is None
    assert review_link('https://www.amazon.ca:8080/gp/customer-reviews/R1', Marketplace.US) is None


def test_normalizer_labels_sister_storefront_and_keeps_link():
    rows = [{'asin': ASIN, 'review_id': 'R1', 'review_text': 'SYNTHETIC sister review',
             'rating': 4, 'url': 'https://www.amazon.ca/gp/customer-reviews/R1'}]
    reviews, stats = AmazonDataNormalizer().reviews(rows, ASIN, Marketplace.US, '2026-01-01T00:00:00+00:00', 'sd_TEST')
    assert stats.usable == 1
    assert stats.mismatched_marketplace == 0
    assert reviews[0].review_domain == 'www.amazon.ca'
    assert reviews[0].source_url == 'https://www.amazon.ca/gp/customer-reviews/R1'
    assert reviews[0].marketplace == Marketplace.US
    assert stats.review_source_domain == 'www.amazon.ca'
    assert stats.review_access == 'sister_marketplace'


def test_normalizer_still_rejects_unlisted_storefront():
    rows = [{'asin': ASIN, 'review_id': 'R1', 'review_text': 'SYNTHETIC',
             'url': 'https://www.amazon.co.jp/gp/customer-reviews/R1'}]
    reviews, stats = AmazonDataNormalizer().reviews(rows, ASIN, Marketplace.US, '2026-01-01T00:00:00+00:00', 'sd_TEST')
    assert stats.usable == 0
    assert stats.mismatched_marketplace == 1
    assert stats.review_source_domain is None


def test_direct_read_is_not_labelled_as_sister():
    rows = [{'asin': ASIN, 'review_id': 'R1', 'review_text': 'SYNTHETIC direct',
             'url': 'https://www.amazon.com/gp/customer-reviews/R1'}]
    reviews, stats = AmazonDataNormalizer().reviews(rows, ASIN, Marketplace.US, '2026-01-01T00:00:00+00:00', 'sd_TEST')
    assert stats.usable == 1
    assert reviews[0].review_domain is None
    assert stats.review_source_domain is None
    assert stats.review_access is None  # caller decides available/empty


def test_collection_scope_survives_cross_storefront_permalink():
    rows = [{'asin': ASIN, 'review_id': 'R1', 'review_text': 'SYNTHETIC cross-site',
             'url': 'https://www.amazon.com/gp/customer-reviews/R1',
             '_collection_domain': 'www.amazon.ca'}]
    reviews, stats = AmazonDataNormalizer().reviews(rows, ASIN, Marketplace.US, '2026-01-01T00:00:00+00:00', 'sd_TEST')
    assert reviews[0].source_url == rows[0]['url']
    assert reviews[0].review_domain == 'www.amazon.ca'
    assert stats.review_access == 'sister_marketplace'


def test_de_marketplace_uses_its_own_allow_list():
    rows = [{'asin': ASIN, 'review_id': 'R1', 'review_text': 'SYNTHETISCHE Bewertung',
             'url': 'https://www.amazon.co.uk/gp/customer-reviews/R1'}]
    reviews, stats = AmazonDataNormalizer().reviews(rows, ASIN, Marketplace.DE, '2026-01-01T00:00:00+00:00', 'sd_TEST')
    assert stats.usable == 1
    assert reviews[0].review_domain == 'www.amazon.co.uk'
    # A US-only sister storefront must not serve a DE request.
    rows_us = [{'asin': ASIN, 'review_id': 'R2', 'review_text': 'SYNTHETIC', 
                'url': 'https://www.amazon.ca/gp/customer-reviews/R2'}]
    _, stats_us = AmazonDataNormalizer().reviews(rows_us, ASIN, Marketplace.DE, '2026-01-01T00:00:00+00:00', 'sd_TEST')
    assert stats_us.usable == 0


def test_review_timeout_still_triggers_fallback(settings):
    """A sign-in wall can surface as a job that never becomes 'ready'.

    That must not strand the user on a timeout error: the sister-storefront read
    still has to happen, and provenance must still be recorded.
    """
    settings.review_timeout_seconds = 0.001
    settings.provider_poll_seconds = 0.001
    # Product collection must still succeed; only the review deadline is short.
    settings.provider_timeout_seconds = 60
    hosts_seen = []
    rows = [{'asin': ASIN, 'review_id': 'R9', 'review_text': 'SYNTHETIC recovered after timeout',
             'rating': 4, 'url': 'https://www.amazon.ca/gp/customer-reviews/R9'}]

    def respond(request):
        if request.method == 'POST':
            body = json.loads(request.content)[0]
            host = body.get('url', '').split('/')[2]
            hosts_seen.append(host)
            if 'max_reviews' not in body:
                return httpx.Response(200, json={'snapshot_id': 'sd_TEST_products'})
            # The requested storefront never finishes; the sister storefront does.
            suffix = 'ca' if 'amazon.ca' in host else 'stuck'
            return httpx.Response(200, json={'snapshot_id': f'sd_TEST_{suffix}'})
        tail = request.url.path.rsplit('/', 1)[-1]
        if '/progress/' in request.url.path:
            # Only the hanging primary review job stays 'running'.
            status = 'running' if tail == 'sd_TEST_stuck' else 'ready'
            return httpx.Response(200, json={'status': status})
        if tail == 'sd_TEST_products':
            return httpx.Response(200, json=[{'asin': ASIN, 'title': 'SYNTHETIC'}])
        if tail == 'sd_TEST_ca':
            return httpx.Response(200, json=rows)
        return httpx.Response(200, json=BLOCKED)

    provider = AmazonDataProvider(settings, httpx.MockTransport(respond))
    result = asyncio.run(provider.fetch(ASIN, Marketplace.US, 2, lambda _: None, lambda *a: None))

    assert hosts_seen[2] == 'www.amazon.ca'
    assert result.reviews[0]['review_text'] == 'SYNTHETIC recovered after timeout'
    assert review_access_issue(result.reviews) is None
    # The timeout attempt contributes no snapshot, so ids stay truthful.
    assert result.snapshot_ids == ['sd_TEST_products', 'sd_TEST_ca']


def test_all_storefronts_timeout_raises_clear_error(settings):
    settings.review_timeout_seconds = 0.001
    settings.provider_poll_seconds = 0.001
    # Product collection must still succeed; only the review deadline is short.
    settings.provider_timeout_seconds = 60
    settings.monthly_credit_budget = 50

    def respond(request):
        if request.method == 'POST':
            body = json.loads(request.content)[0]
            if 'max_reviews' not in body:
                return httpx.Response(200, json={'snapshot_id': 'sd_TEST_products'})
            return httpx.Response(200, json={'snapshot_id': 'sd_TEST_stuck'})
        tail = request.url.path.rsplit('/', 1)[-1]
        if '/progress/' in request.url.path:
            return httpx.Response(200, json={'status': 'running' if tail == 'sd_TEST_stuck' else 'ready'})
        return httpx.Response(200, json=[{'asin': ASIN, 'title': 'SYNTHETIC'}])

    provider = AmazonDataProvider(settings, httpx.MockTransport(respond))
    with pytest.raises(PipelineError) as excinfo:
        asyncio.run(provider.fetch(ASIN, Marketplace.US, 2, lambda _: None, lambda *a: None))
    assert excinfo.value.code == 'PROVIDER_JOB_TIMEOUT'


def test_permalink_is_rebuilt_from_the_reading_storefront_only():
    """The dataset gives the product page, not the review, so the link is derived."""
    product_page = 'https://www.amazon.ca/dp/B07PVFB73Y'
    assert (review_permalink(product_page, Marketplace.US, 'R1AW12FIGZYVAX')
            == 'https://www.amazon.ca/gp/customer-reviews/R1AW12FIGZYVAX')
    # An explicit review permalink is kept as-is rather than rebuilt.
    direct = 'https://www.amazon.com/gp/customer-reviews/R1AW12FIGZYVAX'
    assert review_permalink(direct, Marketplace.US, 'R1AW12FIGZYVAX') == direct
    # No storefront outside the allow-list, no link.
    assert review_permalink('https://www.amazon.co.jp/dp/B07PVFB73Y', Marketplace.US, 'R1AW12FIGZYVAX') is None
    # No usable review id, no link: never guess one.
    assert review_permalink(product_page, Marketplace.US, None) is None
    assert review_permalink(product_page, Marketplace.US, 'not an id!') is None
    # Non-Amazon or non-https sources are rejected.
    assert review_permalink('http://www.amazon.ca/dp/B07PVFB73Y', Marketplace.US, 'R1AW12FIGZYVAX') is None
    assert review_permalink('https://example.com/dp/B07PVFB73Y', Marketplace.US, 'R1AW12FIGZYVAX') is None


def test_normalizer_gives_sister_reviews_a_checkable_link():
    rows = [{'asin': ASIN, 'review_id': 'RC637ND2V3WTY', 'review_text': 'SYNTHETIC',
             'rating': 4, 'url': 'https://www.amazon.ca/dp/B07PVFB73Y'}]
    reviews, stats = AmazonDataNormalizer().reviews(rows, ASIN, Marketplace.US, '2026-01-01T00:00:00+00:00', 'sd_TEST')
    assert stats.usable == 1
    assert reviews[0].source_url == 'https://www.amazon.ca/gp/customer-reviews/RC637ND2V3WTY'
    assert reviews[0].review_domain == 'www.amazon.ca'
