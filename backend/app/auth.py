"""Signed browser sessions; public trial credentials never grant owner access."""
import base64
import hashlib
import hmac
import json
import secrets
import time
from datetime import datetime, timezone
from .errors import PipelineError

COOKIE = 'crosspilot_session'
DEMO_USER = 'demo'
DEMO_PASSWORD = 'CrossPilot2026!'


class BrowserAuth:
    def __init__(self, settings, store):
        self.settings, self.store = settings, store
        self.owner = settings.live_access_token.get_secret_value().strip() if settings.live_access_token else ''
        self.key = self.owner.encode() if self.owner else secrets.token_bytes(32)
        with store.connect() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS trial_usage(day TEXT PRIMARY KEY, calls INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS trial_collection_usage(day TEXT PRIMARY KEY, calls INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS login_attempts(bucket INTEGER PRIMARY KEY, calls INTEGER NOT NULL);
            ''')

    def read(self, token):
        try:
            payload, signature = token.split('.')
            expected = hmac.new(self.key, payload.encode(), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(signature, expected):
                return None
            data = json.loads(base64.urlsafe_b64decode(payload + '=' * (-len(payload) % 4)))
            if data.get('role') not in ('demo', 'owner') or data.get('expires', 0) <= time.time():
                return None
            return data
        except (ValueError, TypeError, AttributeError):
            return None

    def login(self, username, password):
        bucket = int(time.time()) // 60
        with self.store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT calls FROM login_attempts WHERE bucket=?', (bucket,)).fetchone()
            if row and row[0] >= 30:
                raise PipelineError('LOGIN_RATE_LIMIT', '登录尝试较多，请稍后再试。', 429)
            db.execute('INSERT INTO login_attempts VALUES (?,1) ON CONFLICT(bucket) DO UPDATE SET calls=calls+1', (bucket,))
            db.execute('DELETE FROM login_attempts WHERE bucket<?', (bucket-10,))
        role = None
        if secrets.compare_digest(username.encode(), DEMO_USER.encode()) and secrets.compare_digest(password.encode(), DEMO_PASSWORD.encode()):
            role = 'demo'
        elif self.owner and username == 'owner' and secrets.compare_digest(password.encode(), self.owner.encode()):
            role = 'owner'
        if not role:
            raise PipelineError('LOGIN_INVALID', '用户名或密码不正确，请检查后重试。', 401)
        data = {'role': role, 'username': DEMO_USER if role == 'demo' else 'owner', 'expires': int(time.time())+8*3600, 'nonce': secrets.token_hex(8)}
        payload = base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip('=')
        signature = hmac.new(self.key, payload.encode(), hashlib.sha256).hexdigest()
        return payload+'.'+signature

    def remaining(self):
        day = datetime.now(timezone.utc).date().isoformat()
        with self.store.connect() as db:
            row = db.execute('SELECT calls FROM trial_usage WHERE day=?', (day,)).fetchone()
        return max(0, self.settings.demo_model_daily_limit - (row[0] if row else 0))

    def reserve_model(self):
        day = datetime.now(timezone.utc).date().isoformat()
        with self.store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT calls FROM trial_usage WHERE day=?', (day,)).fetchone()
            if row and row[0] >= self.settings.demo_model_daily_limit or self.settings.demo_model_daily_limit == 0:
                raise PipelineError('TRIAL_LIMIT', '今日共享 AI 体验次数已用完。仍可查看已保存的真实 AI 结果，或明日再试。', 429)
            db.execute('INSERT INTO trial_usage VALUES (?,1) ON CONFLICT(day) DO UPDATE SET calls=calls+1', (day,))

    def collection_remaining(self):
        day = datetime.now(timezone.utc).date().isoformat()
        with self.store.connect() as db:
            row = db.execute('SELECT calls FROM trial_collection_usage WHERE day=?', (day,)).fetchone()
        return max(0, self.settings.demo_collection_daily_limit - (row[0] if row else 0))

    def reserve_collection(self):
        day = datetime.now(timezone.utc).date().isoformat()
        with self.store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT calls FROM trial_collection_usage WHERE day=?', (day,)).fetchone()
            if self.settings.demo_collection_daily_limit == 0 or row and row[0] >= self.settings.demo_collection_daily_limit:
                raise PipelineError('TRIAL_COLLECTION_LIMIT', '今日共享自动获取次数已用完，可使用已保存结果或补充已有评论。', 429)
            db.execute('INSERT INTO trial_collection_usage VALUES (?,1) ON CONFLICT(day) DO UPDATE SET calls=calls+1', (day,))

    def describe(self, token):
        data = self.read(token or '')
        return {'authenticated': bool(data), 'role': data['role'] if data else None,
                'username': data['username'] if data else None,
                'demo_model_daily_limit': self.settings.demo_model_daily_limit,
                'demo_model_remaining': self.remaining(), 'demo_collection_daily_limit': self.settings.demo_collection_daily_limit, 'demo_collection_remaining': self.collection_remaining()}
