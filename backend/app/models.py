import re
from datetime import datetime, timezone
from enum import StrEnum
from typing import Literal, Annotated
from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from .decision import DecisionTrace


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


class DTO(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Marketplace(StrEnum):
    US = "US"
    DE = "DE"


DOMAINS = {Marketplace.US: "www.amazon.com", Marketplace.DE: "www.amazon.de"}

# Amazon gates /product-reviews and the on-page review medley behind a sign-in for
# anonymous clients on some storefronts (observed on amazon.com: the Reviews dataset
# returns error_code=blocked with 'Sign in to see customer reviews.'). The same ASIN
# is often listed on sister storefronts that still serve review text anonymously.
# Reading a public page on another storefront is a different request scope, not a
# login bypass: no credentials, cookies or sessions are used anywhere in this path.
REVIEW_FALLBACK_DOMAINS: dict[Marketplace, tuple[str, ...]] = {
    Marketplace.US: ("www.amazon.ca", "www.amazon.com.au", "www.amazon.in"),
    Marketplace.DE: ("www.amazon.co.uk", "www.amazon.nl", "www.amazon.se"),
}

# Every storefront whose review text may legitimately enter the pipeline, so the
# normalizer can tell 'wrong product' apart from 'same product, sister storefront'.
REVIEW_DOMAINS: dict[Marketplace, tuple[str, ...]] = {
    site: (domain, *REVIEW_FALLBACK_DOMAINS.get(site, ())) for site, domain in DOMAINS.items()
}


def parse_product(value: str, marketplace: Marketplace) -> str:
    value = value.strip()
    if re.fullmatch(r"[A-Za-z0-9]{10}", value):
        return value.upper()
    parsed = urlparse(value)
    if parsed.scheme != "https" or parsed.username or parsed.password or parsed.port not in (None, 443) or parsed.hostname not in (DOMAINS[marketplace], DOMAINS[marketplace].removeprefix("www.")):
        raise ValueError("仅接受所选站点的 HTTPS Amazon 商品链接或 10 位 ASIN。")
    match = re.search(r"/(?:dp|gp/product)/([A-Za-z0-9]{10})(?:/|$)", parsed.path)
    if not match:
        raise ValueError("链接中未找到有效商品 ASIN。")
    return match[1].upper()


class ViewpointDetails(DTO):
    points: list[Annotated[str, Field(min_length=1, max_length=200)]] = Field(default_factory=list, max_length=5)
    conditions: str = Field(default='', max_length=300)
    caveats: str = Field(default='', max_length=300)


class Hypothesis(DTO):
    id: str = Field(min_length=1, max_length=100, pattern=r"^[\w-]+$")
    text: str = Field(min_length=1, max_length=200)
    source_keys: list[str] = Field(default_factory=list, max_length=5)
    viewpoint_summary: str | None = Field(default=None, max_length=1200)
    viewpoint_details: ViewpointDetails | None = None
    search_keyword: str | None = Field(default=None, max_length=80)

    @field_validator("text")
    @classmethod
    def nonempty(cls, v):
        if not v.strip():
            raise ValueError("卖点不能为空。")
        return v.strip()


def zhihu_content_url(value: str) -> str:
    p = urlparse(value.strip())
    paths = r"^/(?:question/\d+(?:/answer/\d+)?|answer/\d+|pin/\d+)/?$"
    valid_path = re.fullmatch(r"/p/\d+/?", p.path) if p.hostname == 'zhuanlan.zhihu.com' else re.fullmatch(paths, p.path)
    if p.scheme != 'https' or p.hostname not in ('www.zhihu.com', 'zhihu.com', 'zhuanlan.zhihu.com') or p.username or p.password or p.port not in (None, 443) or not valid_path:
        raise ValueError('请提供知乎问题、回答、文章或想法的 HTTPS 内容链接。')
    # Preserve API attribution, never carry login or session parameters.
    query = urlencode([(k, v) for k, v in parse_qsl(p.query) if k in ('utm_source', 'utm_medium', 'utm_campaign', 'utm_content')])
    return urlunparse(('https', p.hostname, p.path, '', query, ''))


class ZhihuContext(DTO):
    title: str = Field(min_length=1, max_length=200)
    excerpt: str = Field(min_length=1, max_length=60000)
    content_scope: Literal['api_summary', 'manual_text', 'historical_excerpt', 'unknown'] = 'unknown'
    source_url: str = Field(max_length=1000)
    origin: Literal['live', 'snapshot', 'manual']
    retrieved_at: str | None = Field(default=None, max_length=60)
    author: str | None = Field(default=None, max_length=100)
    content_id: str | None = Field(default=None, max_length=100)

    @field_validator('source_url')
    @classmethod
    def content_url(cls, value):
        return zhihu_content_url(value)

    @field_validator('title', 'excerpt')
    @classmethod
    def nonempty(cls, value):
        if not value.strip():
            raise ValueError('知乎标题与观点摘录不能为空。')
        return value.strip()


class AnalysisRequest(DTO):
    asin_or_url: str = Field(min_length=10, max_length=500)
    marketplace: Marketplace = Marketplace.US
    target_market: str = Field(min_length=1, max_length=200)
    hypotheses: list[Hypothesis] = Field(min_length=1, max_length=5)
    max_reviews: int = Field(default=30, ge=1, le=50)
    zhihu_context: ZhihuContext | None = None
    zhihu_contexts: list[ZhihuContext] = Field(default_factory=list, max_length=5)

    @model_validator(mode="after")
    def validate_request(self):
        parse_product(self.asin_or_url, self.marketplace)
        if not self.target_market.strip():
            raise ValueError("目标市场不能为空。")
        if len({h.id for h in self.hypotheses}) != len(self.hypotheses):
            raise ValueError("卖点标识不能重复。")
        return self

    @property
    def asin(self):
        return parse_product(self.asin_or_url, self.marketplace)


class SearchRequest(DTO):
    keyword: str = Field(min_length=1, max_length=100)
    marketplace: Marketplace = Marketplace.US
    limit: int = Field(default=5, ge=1, le=50)

    @field_validator("keyword")
    @classmethod
    def nonempty(cls, v):
        if not v.strip():
            raise ValueError("搜索关键词不能为空。")
        return v.strip()


class ImportedReview(DTO):
    asin: str = Field(pattern=r"^[A-Z0-9]{10}$")
    review_id: str = Field(pattern=r"^[A-Z0-9]{5,30}$")
    title: str | None = Field(default=None, max_length=400)
    text: str = Field(min_length=1, max_length=10000)
    rating: float | None = Field(default=None, ge=1, le=5)
    published_at: str | None = Field(default=None, max_length=40)
    verified_purchase: bool | None = None
    helpful_votes: int | None = Field(default=None, ge=0)
    source_url: str = Field(max_length=500)

    @field_validator("text")
    @classmethod
    def nonempty(cls, value):
        if not value.strip():
            raise ValueError("评论正文不能为空。")
        return value.strip()


class ReviewImportRequest(AnalysisRequest):
    product_title: str = Field(min_length=1, max_length=400)
    reviews: list[ImportedReview] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def validate_reviews(self):
        for review in self.reviews:
            p = urlparse(review.source_url)
            if review.asin != self.asin:
                raise ValueError("导入评论必须属于同一 ASIN；不能混入其他颜色或规格的评论。")
            if (p.scheme != "https" or p.hostname != DOMAINS[self.marketplace]
                or p.username or p.password or p.port not in (None, 443) or p.query or p.fragment
                or p.path not in (f"/gp/customer-reviews/{review.review_id}", f"/portal/customer-reviews/srp/-/{review.review_id}")):
                raise ValueError("请提供所选站点的评论永久链接，不要导入登录链接、账户信息或临时令牌。")
        return self


class AmazonProduct(DTO):
    asin: str
    marketplace: Marketplace
    url: str
    title: str | None = None
    description: str | None = None
    bullet_points: list[str] = []
    price: float | None = None
    currency: str | None = None
    retrieved_at: str
    source: Literal["brightdata_amazon", "amazon_browser_import"] = "brightdata_amazon"
    missing_fields: list[str] = []


class Review(DTO):
    evidence_id: str
    review_id: str | None = None
    asin: str
    marketplace: Marketplace
    title: str | None = None
    text: str
    rating: float | None = Field(default=None, ge=1, le=5)
    published_at: str | None = None
    original_date: str | None = None
    language: str | None = None
    verified_purchase: bool | None = None
    helpful_votes: int | None = Field(default=None, ge=0)
    source_url: str | None = None
    retrieved_at: str
    source: Literal["brightdata_amazon", "amazon_browser_import"] = "brightdata_amazon"
    # Storefront the review text was actually read from. Equals `marketplace` for a
    # direct read; differs when the review came from a sister storefront because the
    # requested storefront gated reviews behind a sign-in. Never inferred.
    review_domain: str | None = None
    record_locator: str
    missing_fields: list[str] = []


class CollectionStats(DTO):
    review_access: Literal['available', 'login_required', 'blocked', 'empty', 'cached', 'sister_marketplace'] | None = None
    # Storefront that actually served the reviews, when it is not the requested one.
    review_source_domain: str | None = None
    warnings: list[str] = []
    returned: int = 0
    usable: int = 0
    duplicates: int = 0
    cache_hits: int = 0
    empty: int = 0
    mismatched_asin: int = 0
    mismatched_marketplace: int = 0
    invalid: int = 0
    missing_fields: dict[str, int] = {}


class SearchProduct(DTO):
    asin: str
    marketplace: Marketplace
    title: str | None = None
    url: str
    price: float | None = None
    currency: str | None = None
    rating: float | None = None
    rating_count: int | None = None
    image_url: str | None = None
    brand: str | None = None
    sponsored: bool | None = None


class SearchResponse(DTO):
    keyword: str
    marketplace: Marketplace
    products: list[SearchProduct]
    returned: int
    duplicates: int
    limit: int
    estimated_record_credits: int
    snapshot_ids: list[str]
    retrieved_at: str
    source: Literal["brightdata_amazon"] = "brightdata_amazon"


class Stance(StrEnum):
    SUPPORT = "SUPPORT"
    OPPOSE = "OPPOSE"
    NEUTRAL = "NEUTRAL"
    IRRELEVANT = "IRRELEVANT"


class Judgment(DTO):
    evidence_id: str
    stance: Stance
    reason: str = Field(min_length=1, max_length=1000)
    quote: str = Field(max_length=2000)
    translation_zh: str | None = Field(default=None, max_length=3000)


class ModelHypothesis(DTO):
    hypothesis_id: str
    judgments: list[Judgment]
    # All free-form findings are explicitly AI inferences, never direct evidence.
    summary: str = Field(min_length=1, max_length=1000)
    gaps: list[str] = Field(min_length=1, max_length=10)
    questions: list[str] = Field(min_length=3, max_length=3)
    copy_a: str = Field(min_length=1, max_length=300)
    copy_b: str = Field(min_length=1, max_length=300)
    actions: list[str] = Field(min_length=1, max_length=5)


class ModelOutput(DTO):
    hypotheses: list[ModelHypothesis]


class EvidenceRecord(DTO):
    review: Review
    judgment: Judgment


class HypothesisResult(DTO):
    analysis_kind: Literal["ai", "system"] = "ai"
    hypothesis_id: str
    status: Literal["LIMITED_SUPPORT", "REFUTED", "CONFLICT", "INSUFFICIENT"]
    decision: DecisionTrace | None = None
    counts: dict[str, int]
    evidence: list[EvidenceRecord]
    ai_summary: str
    gaps: list[str]
    questions: list[str]
    copy_a: str
    copy_b: str
    copy_label: Literal["待测试文案"] = "待测试文案"
    actions: list[str]
    inference_label: str = "系统根据通过引文校验的逐条立场汇总。每条立场和译文由 AI 判断，仍需人工复核。"


class AnalysisResponse(DTO):
    product: AmazonProduct
    collection: CollectionStats
    retrieved_at: str
    source: str = "Bright Data Amazon Scraper API"
    applicability: str
    results: list[HypothesisResult]
    collection_ids: list[str]
    raw_reviews: list[Review] = []
    search_snapshot_id: str | None = None
    costs: dict = Field(default_factory=lambda: {"actual_usd": None, "billing_verified": False, "note": "实际费用需核对 Bright Data 与模型供应商账单，不能从评论数量推定已扣款金额。"})


class Task(DTO):
    id: str
    status: Literal["queued", "running", "complete", "failed"]
    stage: str
    created_at: str
    updated_at: str
    request: AnalysisRequest
    result: AnalysisResponse | None = None
    error: dict[str, str] | None = None
