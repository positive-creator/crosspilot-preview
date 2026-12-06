"""Seed a public, credential-free real collection snapshot for the hosted preview."""
import hashlib
import json
from pathlib import Path
from .models import Task


def load_preview(store, browser_snapshot=None):
    data = json.loads(Path(__file__).with_name('preview_snapshot.json').read_text(encoding='utf-8'))
    task = Task.model_validate(data['task'])
    if task.status != 'complete' or task.result is None:
        raise ValueError('Preview snapshot must be a completed, validated result')
    if store.get_task(task.id) is None:
        store.task(task)
        store.save_collection(task.result.product, task.result.raw_reviews, task.result.collection)
        search = data['search']
        key = hashlib.sha256(f"{search['marketplace']}|{search['keyword'].casefold()}|{search['limit']}".encode()).hexdigest()
        store.save_search(key, search)
    # Retain the completed browser-import analysis across free-instance rebuilds.
    # It contains selected review records only, never a browser session or API key.
    if browser_snapshot:
        import base64
        import gzip
        import io
        with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(browser_snapshot, validate=True))) as stream:
            payload = stream.read(1_000_001)
        if len(payload) > 1_000_000:
            raise ValueError('Browser analysis snapshot exceeds size limit')
        browser_task = Task.model_validate_json(payload)
        if browser_task.status != 'complete' or browser_task.result is None or any(r.source != 'amazon_browser_import' for r in browser_task.result.raw_reviews):
            raise ValueError('Browser analysis snapshot must contain a completed imported result')
        if store.get_task(browser_task.id) is None:
            store.task(browser_task)
        if browser_task.result.collection.usable:
            from .review_cache import saved_reviews
            current = saved_reviews(store, browser_task.result.product.asin, browser_task.result.product.marketplace, 50)
            if current is None or current.retrieved_at <= min(r.retrieved_at for r in browser_task.result.raw_reviews):
                store.save_collection(browser_task.result.product, browser_task.result.raw_reviews, browser_task.result.collection)
        if browser_task.result.collection.usable and any(r.analysis_kind == 'ai' for r in browser_task.result.results):
            return browser_task.id
    return task.id
