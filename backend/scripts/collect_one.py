"""Credential-safe, non-spending preflight by default. --execute is explicit.

Run from repo root: .venv/Scripts/python.exe -m backend.scripts.collect_one
"""
import argparse
import asyncio
import json
from pathlib import Path
from uuid import uuid4
from backend.app.config import Settings
from backend.app.errors import PipelineError
from backend.app.models import Marketplace, parse_product, utcnow
from backend.app.normalizer import AmazonDataNormalizer
from backend.app.provider import AmazonDataProvider
from backend.app.storage import Store


async def main():
    parser = argparse.ArgumentParser(description="单商品 Amazon 采集预检，默认不调用外部接口。")
    parser.add_argument("--execute", action="store_true", help="明确执行一次采集；仍需服务端采集授权开关。")
    parser.add_argument("--asin", default="B07PVFB73Y")
    parser.add_argument("--marketplace", choices=["US", "DE"], default="US")
    parser.add_argument("--limit", type=int, choices=range(1, 51), default=20)
    args = parser.parse_args()
    settings = Settings()
    report = {"checked_at": utcnow(), "asin": args.asin, "marketplace": args.marketplace, "requested_reviews": args.limit, "real_products_collected": 0, "real_reviews_collected": 0, "external_requests_triggered": False, "actual_cost_usd": 0, "account_billing_verified": False, "model_configured": bool(settings.model_name and settings.model_api_key), "status": "preflight_only"}
    try:
        settings.require_provider()
        asin = parse_product(args.asin, Marketplace(args.marketplace))
        if args.execute:
            report["external_requests_triggered"] = True
            report["actual_cost_usd"] = None  # Cannot claim an observed account charge.
            store = Store(settings.database_path)
            run_id = f"collection-{uuid4()}"
            result = await AmazonDataProvider(settings).fetch(asin, Marketplace(args.marketplace), args.limit, lambda value: None, lambda kind, snapshot, payload: store.raw(run_id, kind, snapshot, payload))
            normalizer = AmazonDataNormalizer()
            product = normalizer.product(result.products, asin, Marketplace(args.marketplace), result.retrieved_at)
            reviews, stats = normalizer.reviews(result.reviews, asin, Marketplace(args.marketplace), result.retrieved_at, result.snapshot_ids[-1])
            store.save_collection(product, reviews, stats)
            report.update(status="collected", real_products_collected=1, real_reviews_collected=len(reviews), collection=stats.model_dump(), product_missing_fields=product.missing_fields, snapshots=result.snapshot_ids)
        else:
            report["note"] = "仅检查配置，未发起采集。确认额度、费用与数据使用条件后才能执行。"
    except PipelineError as error:
        report.update(status="blocked", error={"code": error.code, "message": error.message})
    except ValueError:
        report.update(status="blocked", error={"code": "INVALID_INPUT", "message": "ASIN 或站点无效。"})
    output = Path("backend/data/collection-preflight.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
