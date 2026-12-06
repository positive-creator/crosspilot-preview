from datetime import datetime, timezone
from uuid import uuid4
from contextlib import contextmanager
from pathlib import Path
from .models import utcnow


class BudgetLedger:
    def __init__(self, path, monthly_limit):
        self.path = Path(path)
        self.monthly_limit = monthly_limit

    @contextmanager
    def _connect(self):
        import sqlite3
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def _initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS collection_budget(month TEXT PRIMARY KEY, spent INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS collection_reservations(id TEXT PRIMARY KEY, month TEXT NOT NULL, records INTEGER NOT NULL, created_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS remote_snapshots(id TEXT PRIMARY KEY, dataset_id TEXT NOT NULL, dataset_size INTEGER NOT NULL, created_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS provider_requests(key TEXT PRIMARY KEY, status TEXT NOT NULL, snapshot TEXT, payload TEXT, created_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS review_access_blocks(scope TEXT PRIMARY KEY, payload TEXT NOT NULL, created_at TEXT NOT NULL);
            """)

    def reserve(self, records):
        from .errors import PipelineError
        self._initialize()
        month = datetime.now(timezone.utc).strftime("%Y-%m")
        reservation = str(uuid4())
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT spent FROM collection_budget WHERE month=?", (month,)).fetchone()
            spent = row[0] if row else 0
            if spent + records > self.monthly_limit:
                raise PipelineError("MONTHLY_BUDGET_EXCEEDED", f"本月本地采集预算仅剩 {self.monthly_limit - spent} Credits；本次预计需要 {records}，已拒绝发起。", 429)
            db.execute("INSERT INTO collection_budget(month,spent) VALUES (?,?) ON CONFLICT(month) DO UPDATE SET spent=excluded.spent", (month, spent + records))
            db.execute("INSERT INTO collection_reservations VALUES (?,?,?,?)", (reservation, month, records, utcnow()))
        return {"id": reservation, "records": records, "month_spent_after_reservation": spent + records, "monthly_limit": self.monthly_limit}

    def settle(self, reservation_id, records):
        self._initialize()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT month,records FROM collection_reservations WHERE id=?", (reservation_id,)).fetchone()
            if row is None or row["records"] == records:
                return
            delta = records - row["records"]
            db.execute("UPDATE collection_budget SET spent=MAX(0,spent+?) WHERE month=?", (delta, row["month"]))
            db.execute("UPDATE collection_reservations SET records=? WHERE id=?", (records, reservation_id))

    def record_snapshot(self, snapshot_id, dataset_id, records):
        self._initialize()
        with self._connect() as db:
            db.execute("INSERT OR REPLACE INTO remote_snapshots VALUES (?,?,?,?)", (snapshot_id, dataset_id, records, utcnow()))

    def summary(self):
        self._initialize()
        month = datetime.now(timezone.utc).strftime("%Y-%m")
        with self._connect() as db:
            row = db.execute("SELECT spent FROM collection_budget WHERE month=?", (month,)).fetchone()
            snapshots = db.execute("SELECT COALESCE(SUM(dataset_size),0) FROM remote_snapshots WHERE created_at LIKE ?", (month + "%",)).fetchone()[0]
        spent = row[0] if row else 0
        return {"month": month, "reserved_or_delivered_credits": spent, "remaining_local_budget": max(0, self.monthly_limit - spent), "monthly_limit": self.monthly_limit, "remote_delivered_records": snapshots, "note": "本地预算是保守上限；实际 Credits 以 Bright Data 账单为准。"}

    def remaining(self, records):
        """Read-only check that `records` more credits would still fit this month.

        Used before an optional extra attempt (such as a sister-storefront review
        read) so the caller can stop instead of triggering a reserve() that raises.
        This reserves nothing and never changes the ledger.
        """
        return self.summary()["remaining_local_budget"] >= records

    def cached_request(self, key, ttl):
        import json
        self._initialize()
        with self._connect() as db:
            row = db.execute("SELECT * FROM provider_requests WHERE key=?", (key,)).fetchone()
        if row and row['status'] == 'complete' and (datetime.now(timezone.utc) - datetime.fromisoformat(row['created_at'])).total_seconds() < ttl:
            return json.loads(row['payload']), row['snapshot']
        return None

    def claim(self, key, ttl=86400):
        from .errors import PipelineError
        self._initialize()
        with self._connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT status,created_at FROM provider_requests WHERE key=?', (key,)).fetchone()
            if row and row['status'] == 'complete' and (datetime.now(timezone.utc) - datetime.fromisoformat(row['created_at'])).total_seconds() < ttl:
                return False
            if row and row['status'] != 'complete':
                raise PipelineError('COLLECTION_UNRESOLVED', '相同采集任务正在运行或结果未确认；已阻止重复扣费，请先核对已保存快照。', 409)
            db.execute('INSERT OR REPLACE INTO provider_requests VALUES (?,?,?,?,?)', (key, 'pending', None, None, utcnow()))
        return True

    def release_unsubmitted(self, key):
        with self._connect() as db:
            db.execute("DELETE FROM provider_requests WHERE key=? AND snapshot IS NULL", (key,))

    def attach_snapshot(self, key, snapshot):
        with self._connect() as db:
            db.execute('UPDATE provider_requests SET snapshot=? WHERE key=?', (snapshot, key))

    def complete_request(self, key, snapshot, data):
        import json
        with self._connect() as db:
            db.execute("UPDATE provider_requests SET status='complete', snapshot=?, payload=?, created_at=? WHERE key=?", (snapshot, json.dumps(data, ensure_ascii=False), utcnow(), key))

    def snapshot_time(self, snapshot_id):
        self._initialize()
        with self._connect() as db:
            row = db.execute('SELECT created_at FROM remote_snapshots WHERE id=?', (snapshot_id,)).fetchone()
        return row[0] if row else utcnow()

    def review_block(self, scope, ttl=86400):
        import json
        self._initialize()
        with self._connect() as db:
            row = db.execute('SELECT payload,created_at FROM review_access_blocks WHERE scope=?', (scope,)).fetchone()
        if row and (datetime.now(timezone.utc) - datetime.fromisoformat(row['created_at'])).total_seconds() < ttl:
            return json.loads(row['payload'])
        return None

    def save_review_block(self, scope, payload):
        import json
        self._initialize()
        with self._connect() as db:
            db.execute('INSERT OR REPLACE INTO review_access_blocks VALUES (?,?,?)', (scope, json.dumps(payload, ensure_ascii=False), utcnow()))
