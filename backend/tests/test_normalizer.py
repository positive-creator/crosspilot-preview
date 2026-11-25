import pytest
from backend.app.normalizer import AmazonDataNormalizer, normalize_date
from backend.app.models import Marketplace, parse_product, utcnow
from .conftest import ASIN, rows


def test_missing_fields_and_false_zero_are_not_fabricated():
    reviews, stats = AmazonDataNormalizer().reviews(rows(), ASIN, Marketplace.US, utcnow(), "sd_SYNTHETIC")
    first = reviews[0]
    assert first.language is None and first.source_url is None
    assert first.verified_purchase is False and first.helpful_votes == 0
    assert first.published_at == "2026-11-01"
    assert stats.missing_fields["language"] == 3


def test_duplicates_empty_and_wrong_asin():
    data = rows()
    data.extend([dict(data[0]), {"asin":ASIN,"review_text":"  "}, {"asin":"B000000000","review_text":"wrong product"}, {"review_text":"missing ASIN"}, {"error":"not found"}])
    reviews, stats = AmazonDataNormalizer().reviews(data, ASIN, Marketplace.US, utcnow(), "sd_SYNTHETIC")
    assert len(reviews) == 3
    assert (stats.duplicates,stats.empty,stats.mismatched_asin,stats.invalid) == (1,1,2,1)


@pytest.mark.parametrize("value", [None, "2026", "November 2026", "unknown", "2026-02-30"])
def test_partial_invalid_dates_are_not_completed(value):
    assert normalize_date(value) is None


def test_product_missing_values_and_review_locator():
    n = AmazonDataNormalizer()
    product = n.product([{"asin":ASIN}], ASIN, Marketplace.DE, utcnow())
    assert product.price is None and product.currency is None and product.title is None
    data = [{"asin":ASIN,"review_text":"SYNTHETIC only","url":"https://www.amazon.de/dp/"+ASIN}]
    reviews, _ = n.reviews(data, ASIN, Marketplace.DE, utcnow(), "sd_SYNTHETIC")
    assert reviews[0].review_id is None and reviews[0].source_url is None
    assert reviews[0].evidence_id.startswith("internal:")
    assert reviews[0].record_locator == "sd_SYNTHETIC:row:0"
    assert reviews[0].marketplace == "DE" and reviews[0].language is None


def test_review_country_and_language_do_not_determine_site_and_text_is_preserved():
    body = "SYNTHETIC: Größe & Form.\nMore capacity? <5 L is fine."
    data = [
        {"asin": ASIN, "review_text": body, "review_country": "Germany", "language": "de", "url": "https://www.amazon.com/gp/customer-reviews/SYNTHETIC1"},
        {"asin": ASIN, "review_text": "SYNTHETIC: other storefront", "url": "https://www.amazon.de/gp/customer-reviews/SYNTHETIC2"},
    ]
    reviews, stats = AmazonDataNormalizer().reviews(data, ASIN, Marketplace.US, utcnow(), "sd_SYNTHETIC")
    assert len(reviews) == 1 and stats.mismatched_marketplace == 1
    assert reviews[0].marketplace == Marketplace.US and reviews[0].language == "de"
    assert reviews[0].text == body and "review_country" not in reviews[0].model_dump()


@pytest.mark.parametrize("url", ["http://127.0.0.1/dp/"+ASIN,"https://amazon.com.evil.test/dp/"+ASIN,"https://www.amazon.de/dp/"+ASIN,"https://a.co/short","https://user:secret@www.amazon.com/dp/"+ASIN])
def test_input_rejects_wrong_market_and_noncanonical_urls(url):
    with pytest.raises(ValueError): parse_product(url, Marketplace.US)
