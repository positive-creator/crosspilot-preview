"""Small real-data acceptance run. Key comes only from backend/.env.

Default is offline. --execute reads free credits, then requests at most
2 search records + 1 product + 2 reviews; model calls remain disabled.
"""
import argparse
import asyncio
import json
from pathlib import Path
import httpx
from backend.app.config import Settings
from backend.app.errors import PipelineError
from backend.app.models import AnalysisRequest, Marketplace, utcnow
from backend.app.normalizer import AmazonDataNormalizer
from backend.app.provider import AmazonDataProvider
from backend.app.service import AnalysisService
from backend.app.storage import Store


async def free_credits(settings):
    async with httpx.AsyncClient(timeout=30, follow_redirects=False) as client:
        try:
            response = await client.get('https://api.brightdata.com/trials/free_tier', headers={
                'Authorization': 'Bearer ' + settings.brightdata_api_key.get_secret_value()})
            if response.status_code == 403:
                raise PipelineError('CREDITS_PERMISSION_REQUIRED', '当前密钥不能读取免费额度；需要 billing.read 权限。未由此推断免费额度已耗尽。')
            if response.status_code != 200:
                raise PipelineError('CREDITS_UNVERIFIED', f'免费额度读取失败（HTTP {response.status_code}）。未触发采集；请核对密钥权限和控制台额度。')
            data = response.json()
        except (httpx.HTTPError, ValueError):
            raise PipelineError('CREDITS_UNVERIFIED', '无法读取免费额度；未触发采集。') from None
    if not isinstance(data, dict) or data.get('is_enabled') is not True or not isinstance(data.get('left_credits'), int):
        raise PipelineError('CREDITS_UNVERIFIED', '免费额度未启用或响应无效；未触发采集。')
    return {k: data.get(k) for k in ('is_enabled', 'included_credits', 'used_credits', 'left_credits')}


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--keyword', default='packing cubes')
    parser.add_argument('--reported-free-credits', type=int, help='User-reported free credits; only permits a billing-read 403 fallback, never a verified balance.')
    args = parser.parse_args()
    settings = Settings()
    report = {'checked_at': utcnow(), 'status': 'preflight_only', 'estimated_max_record_credits': 5,
              'real_search_products': 0, 'real_products': 0, 'real_reviews': 0, 'model_calls': 0,
              'billing_verified': False, 'actual_credit_delta': None}
    try:
        settings.require_provider()
        if args.execute:
            before = None
            try:
                before = await free_credits(settings)
                report['free_credits_before'] = before
                available = before['left_credits']
            except PipelineError as error:
                if error.code != 'CREDITS_PERMISSION_REQUIRED' or args.reported_free_credits is None:
                    raise
                available = args.reported_free_credits
                report['user_reported_free_credits'] = available
                report['credits_verification'] = 'billing.read unavailable; using explicitly user-reported allowance with local cap'
            if available < 5:
                raise PipelineError('INSUFFICIENT_FREE_CREDITS', '免费额度不足 5 Credits，已停止。')
            # Reuse the exact API search cache key so opening the UI costs nothing.
            import hashlib
            settings.allow_model_calls = False
            settings.max_reviews = min(settings.max_reviews, 2)
            settings.search_limit = min(settings.search_limit, 2)
            store = Store(settings.database_path)
            provider = AmazonDataProvider(settings, store=store)
            key = hashlib.sha256(f'US|{args.keyword.casefold()}|{settings.search_limit}'.encode()).hexdigest()
            cached = store.search_cached(key, settings.cache_ttl_seconds)
            if cached:
                products = cached['products']
            else:
                rows, snapshot = await provider.search(args.keyword, Marketplace.US, 2, lambda _: None,
                    lambda kind, snap, data: store.raw('smoke-search', kind, snap, data))
                found, duplicates = AmazonDataNormalizer().search(rows, args.keyword, Marketplace.US, 2)
                products = [p.model_dump() for p in found]
                store.save_search(key, {'keyword': args.keyword, 'marketplace': 'US', 'products': products,
                    'returned': len(rows), 'duplicates': duplicates, 'limit': settings.search_limit,
                    'estimated_record_credits': len(rows), 'snapshot_ids': [snapshot], 'retrieved_at': utcnow(), 'source': 'brightdata_amazon'})
            report['real_search_products'] = len(products)
            if not products:
                raise PipelineError('NO_SEARCH_PRODUCTS', '搜索未返回可用商品，已停止后续采集。')
            service = AnalysisService(settings, store, provider, None)
            task = service.create(AnalysisRequest(asin_or_url=products[0]['asin'], marketplace='US',
                target_market='美国站评论小样本，仅验证数据流程', max_reviews=2,
                hypotheses=[{'id': 'capacity', 'text': '容量适合旅行'}, {'id': 'organization', 'text': '便于分类收纳'}, {'id': 'quality', 'text': '材质耐用'}]))
            await service.run(task.id)
            task = store.get_task(task.id)
            report.update(task_id=task.id, status=task.status)
            if task.error:
                report['error'] = task.error
            if task.result:
                report.update(status='partial' if task.result.collection.warnings else task.status, warnings=task.result.collection.warnings, asin=task.result.product.asin, real_products=1,
                    real_reviews=task.result.collection.usable, snapshots=task.result.collection_ids)
            report['local_budget'] = provider.budget.summary()
            try:
                if before is None:
                    raise PipelineError('CREDITS_PERMISSION_REQUIRED', '免费额度读取权限不足，请核对控制台。')
                after = await free_credits(settings)
                report['free_credits_after'] = after
                report['actual_credit_delta'] = after['used_credits'] - before['used_credits']
                report['billing_note'] = '账户总额度差可能存在延迟或其他任务消耗，不等于本任务最终结算。'
            except PipelineError:
                report['billing_note'] = '采集后额度读取失败，请核对控制台。'
    except PipelineError as error:
        report.update(status='blocked', error={'code': error.code, 'message': error.message})
    except Exception:
        report.update(status='blocked', error={'code': 'LOCAL_CHECK_FAILED', 'message': '本地验收失败，请核对已保存任务和快照；未自动重试。'})
    path = Path('backend/data/brightdata-smoke.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    asyncio.run(main())
