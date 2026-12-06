"""Reuse dated, source-preserving real reviews; never turn a block into evidence."""
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from .models import AmazonProduct, Review, CollectionStats
from .normalizer import review_link


@dataclass
class SavedReviews:
    product: AmazonProduct
    reviews: list[Review]
    stats: CollectionStats
    retrieved_at: str


def saved_reviews(store, asin, marketplace, limit=2):
    product = store.cached('products', asin, marketplace)
    record = store.cached('review_sets', asin, marketplace)
    if not product or not record or not record.get('reviews'):
        return None
    try:
        product = AmazonProduct.model_validate(product)
        reviews = [Review.model_validate(row) for row in record['reviews'][:limit]]
        now = datetime.now(timezone.utc)
        for review in reviews:
            date = datetime.fromisoformat(review.retrieved_at).astimezone(timezone.utc)
            if review.asin != asin or review.marketplace != marketplace or not review.text.strip() or not review_link(review.source_url, marketplace) or not review.record_locator:
                return None
            if date < now - timedelta(days=30) or date > now + timedelta(days=1):
                return None
        if product.asin != asin or product.marketplace != marketplace:
            return None
        retrieved_at = min(reviews, key=lambda review: datetime.fromisoformat(review.retrieved_at)).retrieved_at
        missing = {}
        for review in reviews:
            for field in review.missing_fields:
                missing[field] = missing.get(field, 0) + 1
        stats = CollectionStats(returned=len(reviews), usable=len(reviews), cache_hits=1,
            review_access='cached', missing_fields=missing,
            review_source_domain=', '.join(sorted({r.review_domain for r in reviews if r.review_domain})) or None,
            warnings=[f'使用已保存的真实评论；原始采集时间 {retrieved_at}。本次未重新采集最新评论，原始来源与缺失信息保留。'])
        return SavedReviews(product, reviews, stats, retrieved_at)
    except (ValueError, TypeError, KeyError):
        return None


def ready_products(store, limit=2):
    with store.connect() as db:
        rows = db.execute('SELECT asin,marketplace FROM review_sets ORDER BY created_at DESC LIMIT 50').fetchall()
    items = []
    for asin, marketplace in rows:
        saved = saved_reviews(store, asin, marketplace, limit)
        if saved:
            items.append({'asin': asin, 'marketplace': marketplace, 'title': saved.product.title or asin,
                'url': saved.product.url, 'review_count': len(saved.reviews), 'retrieved_at': saved.retrieved_at,
                'source': '登录浏览器导入' if any(r.source == 'amazon_browser_import' for r in saved.reviews) else 'Bright Data 采集'})
    return items[:6]
