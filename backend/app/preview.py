"""Seed a public, credential-free real collection snapshot for the hosted preview."""
import hashlib
import json
from pathlib import Path
from .models import Task


def load_preview(store):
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
    return task.id
