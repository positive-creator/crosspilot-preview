"""Bounded official Zhihu search. Public GETs only read historic references."""
import asyncio
import hashlib
import html
import json
import re
import time
from datetime import datetime, timezone
import httpx
from pydantic import ValidationError
from .models import ZhihuContext, utcnow, zhihu_content_url
from .errors import PipelineError


def excerpt(value, limit=None):
    if not isinstance(value, str):
        return ''
    value = re.sub(r'<(?:br\s*/?|/p|/div|/li|/h[1-6])\s*>', '\n', html.unescape(value), flags=re.I)
    value = re.sub(r'<[^>]*>', ' ', value)
    value = re.sub(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', '[联系方式已省略]', value)
    value = re.sub(r'(?<!\d)1[3-9]\d{9}(?!\d)', '[联系方式已省略]', value)
    value = '\n'.join(' '.join(line.split()) for line in value.splitlines() if line.strip())
    return value[:limit] if limit is not None else value


class ZhihuSearchService:
    def __init__(self, settings, store, transport=None):
        self.settings, self.store, self.transport = settings, store, transport
        self.lock = asyncio.Lock()
        with store.connect() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS zhihu_search_cache(key TEXT PRIMARY KEY,payload TEXT NOT NULL,created REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS zhihu_search_usage(day TEXT PRIMARY KEY,calls INTEGER NOT NULL);
            ''')

    def status(self):
        configured = bool(self.settings.zhihu_access_secret and self.settings.zhihu_access_secret.get_secret_value().strip())
        return {'configured': configured, 'enabled': configured and self.settings.allow_zhihu_search,
                'daily_limit': self.settings.zhihu_daily_search_limit,
                'notice': '实时检索需服务端配置知乎 Access Secret 并启用；历史摘录不调用知乎接口。'}

    def snapshot(self, query):
        from .reference import reference_evidence
        data = reference_evidence(query)
        items = []
        for card in data.get('l2_cards', [])[:3]:
            try:
                items.append(ZhihuContext(title=card.get('title') or f'{query} · 历史经验摘录',
                    excerpt=excerpt(card.get('excerpt', '')), source_url=card.get('source_url', ''),
                    origin='snapshot', content_scope='historical_excerpt', retrieved_at=data['provenance'].get('captured_at')))
            except (ValidationError, ValueError):
                continue
        return {'query': query, 'mode': 'snapshot', 'items': items, 'cached': True,
                'notice': '同伴提供的历史知乎摘录，原始 API 响应缺失，作者信息未记录；请回原文复核。不是实时检索，不参与海外消费者支持率计算。'}

    async def resolve(self, url):
        # Exact source identity only: never substitute a similar search hit or let a model invent a quotation.
        canonical = zhihu_content_url(url).split('?')[0].replace('https://zhihu.com/', 'https://www.zhihu.com/').rstrip('/')
        def match(item):
            try:
                return zhihu_content_url(item['source_url']).split('?')[0].replace('https://zhihu.com/', 'https://www.zhihu.com/').rstrip('/') == canonical
            except (ValueError, KeyError, TypeError):
                return False
        async with self.lock:
            with self.store.connect() as db:
                cached = db.execute('SELECT payload FROM zhihu_search_cache WHERE created>? ORDER BY created DESC LIMIT 100', (time.time()-43200,)).fetchall()
            for row in cached:
                payload = json.loads(row[0])
                if payload.get('content_version') != 2:
                    continue
                for item in payload.get('items', []):
                    if match(item):
                        return {'item': ZhihuContext(**item).model_dump(), 'notice': '已从知乎接口缓存匹配原链接，请核对摘录。'}
        response = await self.search(canonical)
        for item in response['items']:
            if match(item):
                return {'item': item, 'notice': '已识别原链接并填入知乎 API 摘要，请核对后添加。'}
        raise PipelineError('ZHIHU_LINK_NOT_FOUND', '知乎接口未返回这个链接的原文。请回原文复制摘录；不会用其他内容替代。', 404)

    async def search(self, query):
        if not self.status()['configured']:
            raise PipelineError('ZHIHU_NOT_CONFIGURED', '知乎实时检索尚未配置 Access Secret。可切换历史摘录，或手动填写知乎来源。', 503)
        if not self.settings.allow_zhihu_search:
            raise PipelineError('ZHIHU_NOT_ENABLED', '知乎实时检索尚未在服务端启用；未调用外部接口。', 403)
        key = hashlib.sha256(('full-source-v2:' + query.casefold()).encode()).hexdigest()
        async with self.lock:
            with self.store.connect() as db:
                cached = db.execute('SELECT payload,created FROM zhihu_search_cache WHERE key=?', (key,)).fetchone()
            if cached and time.time() - cached[1] < 43200:
                return {**json.loads(cached[0]), 'cached': True}
            day = datetime.now(timezone.utc).date().isoformat()
            with self.store.connect() as db:
                db.execute('BEGIN IMMEDIATE')
                row = db.execute('SELECT calls FROM zhihu_search_usage WHERE day=?', (day,)).fetchone()
                calls = row[0] if row else 0
                if calls >= self.settings.zhihu_daily_search_limit:
                    raise PipelineError('ZHIHU_LOCAL_LIMIT', '今日实时检索已达本地上限。可使用历史摘录或手动来源；未重复请求知乎。', 429)
                db.execute('INSERT INTO zhihu_search_usage VALUES (?,?) ON CONFLICT(day) DO UPDATE SET calls=excluded.calls', (day, calls+1))
            try:
                async with httpx.AsyncClient(timeout=20, transport=self.transport, follow_redirects=False) as client:
                    response = await client.get('https://developer.zhihu.com/api/v1/content/zhihu_search',
                        params={'Query': query, 'Count': 3}, headers={'Authorization': 'Bearer '+self.settings.zhihu_access_secret.get_secret_value(),
                        'X-Request-Timestamp': str(int(time.time())), 'Content-Type': 'application/json'})
                if response.status_code != 200:
                    raise PipelineError('ZHIHU_HTTP_ERROR', f'知乎接口返回 HTTP {response.status_code}；未自动重试。请核对账号权限或额度。', 502)
                payload = response.json()
                if not isinstance(payload, dict):
                    raise ValueError()
                code = payload.get('Code')
                if code != 0:
                    message = {20001: '知乎鉴权失败，请核对 Access Secret。', 30001: '知乎接口限频或额度不足，请查看开放平台额度。', 10001: '知乎接口不接受本次检索参数。'}.get(code, '知乎接口未能完成检索。')
                    raise PipelineError('ZHIHU_API_ERROR', message+'未自动重试，可切换历史摘录。', 502)
                rows = payload.get('Data', {}).get('Items')
                if not isinstance(rows, list):
                    raise ValueError()
            except httpx.HTTPError:
                raise PipelineError('ZHIHU_NETWORK_ERROR', '知乎检索连接失败或超时，未自动重试；可切换历史摘录。', 502) from None
            except (ValueError, TypeError, AttributeError):
                raise PipelineError('ZHIHU_INVALID_RESPONSE', '知乎返回内容未通过校验，未使用替代结果。', 502) from None
            now, items = utcnow(), []
            for row in rows[:3]:
                if not isinstance(row, dict):
                    continue
                try:
                    items.append(ZhihuContext(title=excerpt(row.get('Title'), 200), excerpt=excerpt(row.get('ContentText')),
                        source_url=row.get('Url', ''), origin='live', content_scope='api_summary', retrieved_at=now,
                        author=excerpt(row.get('AuthorName'), 100) or None,
                        content_id=str(row['ContentID'])[:100] if row.get('ContentID') is not None else None))
                except (ValidationError, ValueError):
                    continue
            result = {'query': query, 'mode': 'live', 'items': [v.model_dump() for v in items], 'cached': False, 'content_version': 2,
                      'notice': '保留知乎接口返回的全部摘要内容，未做300字截断；摘要不等于原文全文，可补充完整原文后再整理观点。' if items else '接口未返回可用内容；请调整关键词或手动填写来源。'}
            with self.store.connect() as db:
                db.execute('INSERT OR REPLACE INTO zhihu_search_cache VALUES (?,?,?)', (key, json.dumps(result, ensure_ascii=False), time.time()))
            return result
