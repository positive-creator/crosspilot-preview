import asyncio
import json
import re
import time
from dataclasses import dataclass
from typing import Callable
import httpx
from .config import Settings
from .errors import PipelineError
from .models import DOMAINS, Marketplace, utcnow

PRODUCTS_US = "gd_l7q7dkf244hwjntr0"
PRODUCTS_GLOBAL = "gd_lwhideng15g8jg63s7"
REVIEWS = "gd_le8e811kzy4ggddlq"


@dataclass
class RawCollection:
    products: list
    reviews: list
    retrieved_at: str
    snapshot_ids: list[str]


class AmazonDataProvider:
    """Bright Data REST only. Never retries a billed POST or removes a failed cap.

    Dataset IDs and max_reviews come from official Amazon endpoint documentation.
    US and DE are distinct request scopes; DE availability is unverified live.
    """
    def __init__(self, settings: Settings, transport=None):
        self.settings, self.transport = settings, transport

    async def fetch(self, asin: str, marketplace: Marketplace, limit: int,
                    stage: Callable, raw: Callable) -> RawCollection:
        self.settings.require_provider()
        limit = min(limit, self.settings.max_reviews, 50)
        url = f"https://{DOMAINS[marketplace]}/dp/{asin}"
        headers = {"Authorization": f"Bearer {self.settings.brightdata_api_key.get_secret_value()}"}
        async with httpx.AsyncClient(base_url="https://api.brightdata.com", headers=headers, timeout=30, transport=self.transport, follow_redirects=False) as client:
            stage("采集商品资料")
            products, product_id = await self._run(client, PRODUCTS_US if marketplace == Marketplace.US else PRODUCTS_GLOBAL, {"url": url}, "products", stage, raw)
            if len(products) > 1:
                raise PipelineError("PRODUCT_LIMIT_EXCEEDED", "数据源返回了超出单商品范围的记录，已停止后续采集。")
            if not products or not any(isinstance(p, dict) and str(p.get("asin", "")).upper() == asin and not p.get("error") for p in products):
                raise PipelineError("PRODUCT_NOT_FOUND", "数据源未返回匹配的商品；未继续触发评论采集。", 404)
            stage(f"采集评论（请求上限 {limit} 条）")
            reviews, review_id = await self._run(client, REVIEWS, {"url": url, "max_reviews": limit}, "reviews", stage, raw)
            if len(reviews) > limit:
                raise PipelineError("REVIEW_LIMIT_EXCEEDED", "数据源未遵守请求的评论上限；原始结果已保留，已停止分析，请先核对账单和接口行为。")
            return RawCollection(products, reviews, utcnow(), [product_id, review_id])

    async def _json(self, client, method, path, **kwargs):
        try:
            async with client.stream(method, path, **kwargs) as response:
                if response.status_code >= 400:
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

    async def _run(self, client, dataset, item, kind, stage, raw):
        response = await self._json(client, "POST", "/datasets/v3/trigger", params={"dataset_id": dataset, "include_errors": "true"}, json={"input": [item]})
        snapshot = response.get("snapshot_id") if isinstance(response, dict) else None
        if not isinstance(snapshot, str) or not re.fullmatch(r"sd_[A-Za-z0-9_-]+", snapshot):
            raise PipelineError("PROVIDER_NO_SNAPSHOT", "数据源未返回有效任务快照，未自动重试。")
        # Save the remote ID before polling, including when polling later fails.
        raw(f"{kind}_trigger", snapshot, {"dataset_id": dataset, "input": [item], "snapshot_id": snapshot})
        deadline = time.monotonic() + self.settings.provider_timeout_seconds
        while time.monotonic() < deadline:
            progress = await self._json(client, "GET", f"/datasets/v3/progress/{snapshot}")
            status = progress.get("status") if isinstance(progress, dict) else None
            if status == "ready":
                data = await self._json(client, "GET", f"/datasets/v3/snapshot/{snapshot}", params={"format": "json"})
                raw(kind, snapshot, data)
                if not isinstance(data, list):
                    raise PipelineError("PROVIDER_INVALID_RESPONSE", "快照结果不是记录数组，原始响应已保留。")
                return data, snapshot
            if status in ("failed", "error", "canceled", "cancelled"):
                raw(f"{kind}_failure", snapshot, {"status": status})
                raise PipelineError("PROVIDER_JOB_FAILED", "采集任务失败；快照标识已保留，未伪造结果或重复触发。")
            stage(f"等待{'商品' if kind == 'products' else '评论'}采集完成")
            await asyncio.sleep(self.settings.provider_poll_seconds)
        raise PipelineError("PROVIDER_JOB_TIMEOUT", "采集仍未完成；快照已保存，远端任务可能继续运行，请先核对，勿重复提交。")
