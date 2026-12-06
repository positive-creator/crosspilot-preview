import asyncio
import json
import re
import time
from dataclasses import dataclass
from typing import Callable
import httpx
from .config import Settings
from .errors import PipelineError
from .models import DOMAINS, Marketplace, REVIEW_FALLBACK_DOMAINS, utcnow
from .budget import BudgetLedger

PRODUCTS_US = "gd_l7q7dkf244hwjntr0"
PRODUCTS_GLOBAL = "gd_lwhideng15g8jg63s7"
REVIEWS = "gd_le8e811kzy4ggddlq"
SEARCH = "gd_lwdb4vjm1ehb499uxs"


@dataclass
class RawCollection:
    products: list
    reviews: list
    retrieved_at: str
    snapshot_ids: list[str]


def review_access_issue(rows):
    if not rows or not all(isinstance(row, dict) and row.get('error_code') == 'blocked' for row in rows):
        return None
    return 'login_required' if any(re.search(r'sign.?in|log.?in|登录', str(row.get('error', '')), re.I) for row in rows) else 'blocked'


class AmazonDataProvider:
    """Bright Data REST only. Never retries a billed POST or removes a failed cap.

    Dataset IDs and max_reviews come from official Amazon endpoint documentation.
    US and DE are distinct request scopes; DE availability is unverified live.
    """
    def __init__(self, settings: Settings, transport=None, store=None, budget=None):
        self.settings, self.transport = settings, transport
        self.store, self.budget = store, budget or BudgetLedger(settings.database_path, settings.monthly_credit_budget)

    async def fetch(self, asin: str, marketplace: Marketplace, limit: int,
                    stage: Callable, raw: Callable, search_snapshot_id: str | None = None) -> RawCollection:
        self.settings.require_provider()
        limit = min(limit, self.settings.max_reviews, 50)
        scope = f'{marketplace}:{asin}'
        blocked = self.budget.review_block(scope)
        if blocked:
            stage('该商品评论来源仍在受限冷却期，读取已有商品资料；未重新采集')
            raw('reviews_cache', blocked['snapshot_ids'][-1], {'review_access_block': True})
            return RawCollection(**blocked)
        url = f"https://{DOMAINS[marketplace]}/dp/{asin}"
        async with self._client() as client:
            stage("采集商品资料（优先缓存）")
            products, product_id = await self._run(client, PRODUCTS_US if marketplace == Marketplace.US else PRODUCTS_GLOBAL, {"url": url}, "products", stage, raw, limit_per_input=1)
            if len(products) > 1:
                raise PipelineError("PRODUCT_LIMIT_EXCEEDED", "数据源超出单商品范围，已停止后续采集。")
            if not products or not any(isinstance(p, dict) and str(p.get("asin", "")).upper() == asin and not p.get("error") for p in products):
                raise PipelineError("PRODUCT_NOT_FOUND", "数据源未返回匹配的商品；未继续触发评论采集。", 404)
            stage(f"采集评论（请求上限 {limit} 条，优先缓存）")
            # A sign-in wall can also surface as a job that never reaches 'ready'.
            # Treat a review timeout as 'no reviews from this storefront' so the
            # fallback below still runs, instead of stranding the user on an error.
            reviews, review_id, timed_out = [], None, False
            try:
                reviews, review_id = await self._run(client, REVIEWS, {"url": url, "max_reviews": limit}, "reviews", stage, raw, limit_per_input=limit, timeout=self.settings.review_timeout_seconds)
            except PipelineError as error:
                if error.code != "PROVIDER_JOB_TIMEOUT":
                    raise
                timed_out = True
                stage("该站点评论任务未完成，改读其他站点的公开评论")
            if len(reviews) > limit:
                raise PipelineError("REVIEW_LIMIT_EXCEEDED", "数据源未遵守评论上限；已停止，请核对账单。")
            snapshots = [product_id] + ([review_id] if review_id else [])
            # Amazon gates review text behind a sign-in on some storefronts. Read the
            # same ASIN on an allowed sister storefront that still serves reviews
            # anonymously. This is a different public page, not a login bypass: no
            # credentials, cookies or sessions are involved. Each attempt is a
            # separate billed job, so stop at the first storefront that returns text.
            if review_access_issue(reviews) or timed_out:
                for domain in REVIEW_FALLBACK_DOMAINS.get(marketplace, ()):
                    if not self.budget.remaining(limit):
                        stage("评论受限且本月采集预算不足，停止尝试其他站点")
                        break
                    stage(f"{DOMAINS[marketplace]} 评论需登录，改读同一商品在 {domain} 的公开评论")
                    try:
                        rows, snapshot_id = await self._run(
                            client, REVIEWS, {"url": f"https://{domain}/dp/{asin}", "max_reviews": limit},
                            "reviews", stage, raw, limit_per_input=limit,
                            timeout=self.settings.review_timeout_seconds)
                    except PipelineError as error:
                        if error.code != "PROVIDER_JOB_TIMEOUT":
                            raise
                        stage(f"{domain} 评论任务也未完成，继续尝试下一个站点")
                        continue
                    snapshots.append(snapshot_id)
                    if len(rows) > limit:
                        raise PipelineError("REVIEW_LIMIT_EXCEEDED", "数据源未遵守评论上限；已停止，请核对账单。")
                    if rows and not review_access_issue(rows):
                        # Keep collection scope even when Amazon returns a cross-site permalink.
                        reviews = [{**row, '_collection_domain': domain} if isinstance(row, dict) else row for row in rows]
                        review_id = snapshot_id
                        break
            if not reviews and timed_out:
                raise PipelineError("PROVIDER_JOB_TIMEOUT", "评论采集未在时限内完成；快照已保存，远端任务可能仍在运行，请先核对，勿重复提交。")
            review_time = self.budget.snapshot_time(review_id) if review_id else self.budget.snapshot_time(product_id)
            result = RawCollection(products, reviews, min(self.budget.snapshot_time(product_id), review_time), snapshots)
            if review_access_issue(reviews):
                from dataclasses import asdict
                self.budget.save_review_block(scope, asdict(result))
            return result

    def _client(self):
        return httpx.AsyncClient(base_url="https://api.brightdata.com", headers={"Authorization": f"Bearer {self.settings.brightdata_api_key.get_secret_value()}"}, timeout=30, transport=self.transport, follow_redirects=False)

    async def search(self, keyword: str, marketplace: Marketplace, limit: int, stage: Callable, raw: Callable):
        self.settings.require_provider()
        limit = min(limit, self.settings.search_limit, 50)
        async with self._client() as client:
            item = {"keyword": keyword, "url": f"https://{DOMAINS[marketplace]}", "pages_to_search": 1}
            return await self._run(client, SEARCH, item, "search", stage, raw, limit_per_input=limit)

    async def _json(self, client, method, path, **kwargs):
        try:
            async with client.stream(method, path, **kwargs) as response:
                if response.status_code >= 400:
                    # Keep only a bounded, credential-redacted diagnostic locally.
                    await response.aread()
                    detail = response.text[:2000].replace(self.settings.brightdata_api_key.get_secret_value(), "[REDACTED]")
                    from pathlib import Path
                    diagnostics = self.settings.database_path.parent / "provider-http-error.json"
                    diagnostics.parent.mkdir(parents=True, exist_ok=True)
                    diagnostics.write_text(json.dumps({"status": response.status_code, "detail": detail}, ensure_ascii=False), encoding="utf-8")
                    messages = {401: "数据源认证失败，请检查后端凭证。", 403: "数据源拒绝访问，请检查账户权限或合规要求。", 429: "数据源限流，请稍后核对任务状态。"}
                    raise PipelineError("PROVIDER_HTTP_ERROR", messages.get(response.status_code, f"数据源请求失败（HTTP {response.status_code}），未自动重试。"))
                payload = bytearray()
                async for chunk in response.aiter_bytes():
                    payload.extend(chunk)
                    if len(payload) > 5_000_000:
                        raise PipelineError("PROVIDER_RESPONSE_TOO_LARGE", "数据源结果超出小样本安全范围，已停止读取。")
                return json.loads(payload)
        except httpx.TimeoutException:
            raise PipelineError("PROVIDER_TIMEOUT", "数据源请求超时；远端任务可能已经开始，请先核对快照或账单，勿重复提交。") from None
        except httpx.HTTPError:
            raise PipelineError("PROVIDER_NETWORK_ERROR", "无法连接数据源；未自动重试或切换到无限量采集。") from None
        except (ValueError, TypeError):
            raise PipelineError("PROVIDER_INVALID_RESPONSE", "数据源未返回有效 JSON。") from None

    async def _run(self, client, dataset, item, kind, stage, raw, limit_per_input=None, timeout=None):
        # Bare array is the Amazon collect_by_url documented wire format.
        # The cap remains server-side in query parameters, never a local slice.
        body = [item]
        import hashlib
        key = hashlib.sha256(json.dumps([dataset, body, limit_per_input], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        cached = self.budget.cached_request(key, self.settings.cache_ttl_seconds)
        if cached:
            stage("命中本地原始数据缓存，未产生外部采集")
            raw(f"{kind}_cache", cached[1], {"cache_hit": True})
            return cached
        if not self.budget.claim(key, self.settings.cache_ttl_seconds):
            cached = self.budget.cached_request(key, self.settings.cache_ttl_seconds)
            if cached:
                raw(f"{kind}_cache", cached[1], {"cache_hit": True})
                return cached
            raise PipelineError("CACHE_CHANGED", "缓存状态变化，请先查询已有记录。", 409)
        try:
            reservation = self.budget.reserve(limit_per_input or 1)
        except Exception:
            self.budget.release_unsubmitted(key)
            raise
        # From this point a timeout may mean a billed job exists. Keep reservation
        # and fingerprint until a confirmed result; never retry a POST.
        response = await self._json(client, "POST", "/datasets/v3/trigger", params={"dataset_id": dataset, "include_errors": "true", "notify": "false", "limit_per_input": limit_per_input or 1}, json=body)
        snapshot = response.get("snapshot_id") if isinstance(response, dict) else None
        if not isinstance(snapshot, str) or not re.fullmatch(r"sd_[A-Za-z0-9_-]+", snapshot):
            raise PipelineError("PROVIDER_NO_SNAPSHOT", "数据源未返回有效任务快照，未自动重试。")
        self.budget.attach_snapshot(key, snapshot)
        # Save the remote ID before polling, including when polling later fails.
        raw(f"{kind}_trigger", snapshot, {"dataset_id": dataset, "input": [item], "snapshot_id": snapshot})
        deadline = time.monotonic() + (timeout or self.settings.provider_timeout_seconds)
        while time.monotonic() < deadline:
            progress = await self._json(client, "GET", f"/datasets/v3/progress/{snapshot}")
            status = progress.get("status") if isinstance(progress, dict) else None
            if status == "ready":
                data = await self._json(client, "GET", f"/datasets/v3/snapshot/{snapshot}", params={"format": "json"})
                raw(kind, snapshot, data)
                if not isinstance(data, list):
                    raise PipelineError("PROVIDER_INVALID_RESPONSE", "快照结果不是记录数组，原始响应已保留。")
                self.budget.record_snapshot(snapshot, dataset, len(data))
                self.budget.settle(reservation["id"], max(1, len(data)))
                if len(data) > (limit_per_input or 1):
                    raise PipelineError("PROVIDER_CAP_EXCEEDED", "远端返回超出请求上限的记录，已停止后续调用，请核对账单。")
                self.budget.complete_request(key, snapshot, data)
                return data, snapshot
            if status in ("failed", "error", "canceled", "cancelled"):
                raw(f"{kind}_failure", snapshot, {"status": status})
                raise PipelineError("PROVIDER_JOB_FAILED", "采集任务失败；快照标识已保留，未伪造结果或重复触发。")
            stage(f"等待{ {'products': '商品', 'reviews': '评论', 'search': '搜索'}[kind]}采集完成")
            await asyncio.sleep(self.settings.provider_poll_seconds)
        raise PipelineError("PROVIDER_JOB_TIMEOUT", "采集仍未完成；快照已保存，远端任务可能继续运行，请先核对，勿重复提交。")
