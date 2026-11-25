import json
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from .models import Task, utcnow


class Store:
    def __init__(self, path: Path, recover_interrupted=False):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.lock = threading.RLock()
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS collections(task_id TEXT, kind TEXT, snapshot_id TEXT, payload TEXT, created_at TEXT);
                CREATE TABLE IF NOT EXISTS products(asin TEXT, marketplace TEXT, payload TEXT, PRIMARY KEY(asin, marketplace));
                CREATE TABLE IF NOT EXISTS review_sets(asin TEXT, marketplace TEXT, payload TEXT, PRIMARY KEY(asin, marketplace));
            """)
            # In-process tasks are not resumed by silently issuing another billed trigger.
            for key, payload in (db.execute("SELECT id,payload FROM tasks").fetchall() if recover_interrupted else []):
                task = Task.model_validate_json(payload)
                if task.status in ("queued", "running"):
                    task.status, task.stage = "failed", "进程中断"
                    task.error = {"code": "INTERRUPTED", "message": "服务重启中断了任务；请先核对已保存的采集快照，勿直接重试重复扣费。"}
                    task.updated_at = utcnow()
                    db.execute("UPDATE tasks SET payload=? WHERE id=?", (task.model_dump_json(), key))

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    def active_count(self):
        with self.connect() as db:
            return sum(1 for row in db.execute("SELECT payload FROM tasks") if json.loads(row[0])["status"] in ("queued", "running"))

    def task(self, task):
        with self.lock, self.connect() as db:
            db.execute("INSERT OR REPLACE INTO tasks VALUES (?,?)", (task.id, task.model_dump_json()))

    def get_task(self, task_id):
        with self.connect() as db:
            row = db.execute("SELECT payload FROM tasks WHERE id=?", (task_id,)).fetchone()
        return Task.model_validate_json(row[0]) if row else None

    def raw(self, task_id, kind, snapshot_id, payload):
        with self.lock, self.connect() as db:
            db.execute("INSERT INTO collections VALUES (?,?,?,?,?)", (task_id, kind, snapshot_id, json.dumps(payload, ensure_ascii=False), utcnow()))

    def save_collection(self, product, reviews, stats):
        with self.lock, self.connect() as db:
            db.execute("INSERT OR REPLACE INTO products VALUES (?,?,?)", (product.asin, product.marketplace, product.model_dump_json()))
            db.execute("INSERT OR REPLACE INTO review_sets VALUES (?,?,?)", (product.asin, product.marketplace, json.dumps({"reviews": [r.model_dump() for r in reviews], "collection": stats.model_dump(), "retrieved_at": product.retrieved_at}, ensure_ascii=False)))

    def cached(self, table, asin, marketplace):
        assert table in ("products", "review_sets")
        with self.connect() as db:
            row = db.execute(f"SELECT payload FROM {table} WHERE asin=? AND marketplace=?", (asin, marketplace)).fetchone()
        return json.loads(row[0]) if row else None
