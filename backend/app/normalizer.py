import hashlib
import html
import math
import re
from datetime import datetime
from urllib.parse import urlparse
from dateutil.parser import isoparse
from .models import AmazonProduct, CollectionStats, DOMAINS, Marketplace, Review, SearchProduct
from .errors import PipelineError


def text(value):
    if not isinstance(value, str) or not value.strip():
        return None
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", value))).strip() or None


def number(value, minimum=0, maximum=None):
    # Ambiguous localized price strings are retained raw, never guessed.
    if isinstance(value, bool) or value is None:
        return None
    try:
        n = float(value)
        return n if math.isfinite(n) and n >= minimum and (maximum is None or n <= maximum) else None
    except (TypeError, ValueError):
        return None


def boolean(value):
    if value is True or value is False:
        return value
    if isinstance(value, str) and value.lower() in ("true", "false"):
        return value.lower() == "true"
    return None


def normalize_date(value):
    if not isinstance(value, str):
        return None
    # No fuzzy parser: partial dates must not inherit today's month/day.
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return isoparse(value).date().isoformat()
        if re.match(r"^\d{4}-\d{2}-\d{2}T", value):
            return isoparse(value).isoformat()
        for fmt in ("%B %d, %Y", "%d %B %Y", "%d.%m.%Y", "%Y/%m/%d"):
            try:
                return datetime.strptime(value, fmt).date().isoformat()
            except ValueError:
                pass
    except ValueError:
        pass
    return None


def amazon_site(value):
    if not isinstance(value, str):
        return None
    try:
        host = urlparse(value).hostname
    except ValueError:
        return None
    return next((site for site, domain in DOMAINS.items() if host in (domain, domain.removeprefix("www."))), None)


def review_link(value, marketplace):
    if not isinstance(value, str):
        return None
    try:
        p = urlparse(value)
        if p.scheme == "https" and p.port in (None, 443) and amazon_site(value) == marketplace and not p.username and not p.password and re.search(r"/(?:gp/customer-reviews|portal/customer-reviews/srp/-|review)/[A-Za-z0-9]+", p.path):
            return value
    except ValueError:
        pass
    return None


class AmazonDataNormalizer:
    def product(self, rows, asin, marketplace, retrieved_at):
        row = next((r for r in rows if isinstance(r, dict) and str(r.get("asin", "")).upper() == asin and not r.get("error")), None)
        if row is None:
            raise PipelineError("PRODUCT_NOT_FOUND", "数据源没有返回匹配该 ASIN 的有效商品记录。", 404)
        bullets = row.get("bullet_points", row.get("features", []))
        if isinstance(bullets, str):
            bullets = [bullets]
        p = AmazonProduct(asin=asin, marketplace=marketplace, url=f"https://{DOMAINS[marketplace]}/dp/{asin}", title=text(row.get("title")), description=text(row.get("description")), bullet_points=[v for b in bullets if (v := text(b))] if isinstance(bullets, list) else [], price=number(row.get("final_price")), currency=text(row.get("currency")), retrieved_at=retrieved_at)
        p.missing_fields = [k for k in ("title", "description", "bullet_points", "price", "currency") if getattr(p, k) is None or getattr(p, k) == []]
        return p

    def search(self, rows, keyword, marketplace, limit):
        products, seen = [], set()
        duplicates = 0
        for row in rows:
            if not isinstance(row, dict) or row.get("error"):
                continue
            asin = str(row.get("asin", "")).upper()
            if not re.fullmatch(r"[A-Z0-9]{10}", asin) or amazon_site(row.get("url")) not in (None, marketplace):
                continue
            if asin in seen:
                duplicates += 1
                continue
            seen.add(asin)
            rating_count = number(row.get("num_ratings", row.get("reviews_count")))
            products.append(SearchProduct(asin=asin, marketplace=marketplace, title=text(row.get("name", row.get("title"))), url=f"https://{DOMAINS[marketplace]}/dp/{asin}", price=number(row.get("final_price")), currency=text(row.get("currency")), rating=number(row.get("rating"), 1, 5), rating_count=int(rating_count) if rating_count is not None and rating_count.is_integer() else None, image_url=text(row.get("image", row.get("image_url"))), brand=text(row.get("brand")), sponsored=boolean(row.get("sponsored"))))
        return products[:limit], duplicates

    def reviews(self, rows, asin, marketplace: Marketplace, retrieved_at, snapshot_id):
        stats = CollectionStats(returned=len(rows))
        result, ids, contents = [], set(), set()
        for index, row in enumerate(rows):
            if not isinstance(row, dict) or row.get("error"):
                stats.invalid += 1
                continue
            # Missing source ASIN cannot be safely assigned to the requested product.
            if str(row.get("asin", "")).upper() != asin:
                stats.mismatched_asin += 1
                continue
            site = amazon_site(row.get("url"))
            if site is not None and site != marketplace:
                stats.mismatched_marketplace += 1
                continue
            body = row.get("review_text")
            body = body.strip() if isinstance(body, str) else ""
            if not body:
                stats.empty += 1
                continue
            rid = text(row.get("review_id"))
            normalized_body = " ".join(body.casefold().split())
            fingerprint = hashlib.sha256(f"{marketplace}|{asin}|{normalized_body}".encode()).hexdigest()
            if (rid and rid in ids) or fingerprint in contents:
                stats.duplicates += 1
                continue
            if rid:
                ids.add(rid)
            contents.add(fingerprint)
            eid = f"{marketplace}:{asin}:{rid}" if rid else f"internal:{fingerprint[:24]}"
            original_date = text(row.get("review_posted_date"))
            rating = number(row.get("rating"), 1, 5)
            votes = number(row.get("helpful_count"))
            review = Review(evidence_id=eid, review_id=rid, asin=asin, marketplace=marketplace, title=text(row.get("review_header")), text=body, rating=rating, published_at=normalize_date(original_date), original_date=original_date, language=text(row.get("language")), verified_purchase=boolean(row.get("is_verified")), helpful_votes=int(votes) if votes is not None and votes.is_integer() else None, source_url=review_link(row.get("url"), marketplace), retrieved_at=retrieved_at, record_locator=f"{snapshot_id}:row:{index}")
            review.missing_fields = [k for k in ("review_id", "title", "rating", "published_at", "language", "verified_purchase", "helpful_votes", "source_url") if getattr(review, k) is None]
            for field in review.missing_fields:
                stats.missing_fields[field] = stats.missing_fields.get(field, 0) + 1
            result.append(review)
        stats.usable = len(result)
        return result, stats
