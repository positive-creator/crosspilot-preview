import asyncio
import secrets
from fastapi import BackgroundTasks, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from .config import Settings
from .errors import PipelineError
from .models import AnalysisRequest, Marketplace, SearchRequest, SearchResponse, ReviewImportRequest, utcnow, zhihu_content_url
from .budget import BudgetLedger
from .normalizer import AmazonDataNormalizer
from .provider import AmazonDataProvider
from .engine import ConfigurableModel
from .service import AnalysisService
from .storage import Store
from .reference import router as reference_router
from .prompts import PROMPT_VERSION
from .zhihu import ZhihuSearchService
from pydantic import BaseModel, Field, field_validator
from .auth import BrowserAuth, COOKIE
from .outline import OutlineService, OutlineRequest
from .review_cache import saved_reviews, ready_products


class ZhihuSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=120)

    @field_validator('query')
    @classmethod
    def nonempty(cls, value):
        if not value.strip():
            raise ValueError('检索词不能为空')
        return value.strip()


class ZhihuLinkRequest(BaseModel):
    url: str = Field(min_length=1, max_length=1000)

    @field_validator('url')
    @classmethod
    def valid_url(cls, value):
        return zhihu_content_url(value)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=200)


def create_app(settings=None, provider=None, model=None):
    settings = settings or Settings()
    access_token = settings.live_access_token.get_secret_value().strip() if settings.live_access_token else ""
    if settings.preview_snapshot_enabled and not access_token:
        settings.allow_data_collection = False
        settings.allow_model_calls = False
        settings.monthly_credit_budget = 0
    store = Store(settings.database_path, recover_interrupted=True)
    preview_task_id = None
    if settings.preview_snapshot_enabled:
        from .preview import load_preview
        preview_task_id = load_preview(store, settings.browser_analysis_snapshot.get_secret_value() if settings.browser_analysis_snapshot else None)
    service = AnalysisService(settings, store, provider or AmazonDataProvider(settings, store=store), model or ConfigurableModel(settings))
    amazon_provider = provider or AmazonDataProvider(settings, store=store)
    app = FastAPI(title="CrossPilot 证据分析 API", version="0.2.0")
    app.include_router(reference_router)
    from .shangtan import create_router as shangtan_router
    app.include_router(shangtan_router(settings.database_path.parent / 'shangtan.sqlite'))
    app.state.service, app.state.store = service, store
    zhihu = ZhihuSearchService(settings, store)
    auth = BrowserAuth(settings, store)
    outlines = OutlineService(settings, store)
    app.state.outlines = outlines
    search_lock = asyncio.Lock()
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["GET", "POST"], allow_headers=["Content-Type"], allow_credentials=False)

    @app.middleware("http")
    async def origin_guard(request: Request, call_next):
        if request.url.path.startswith('/api/shangtan/'):
            origin = request.headers.get('origin')
            if request.method not in ('GET', 'HEAD') and origin and origin not in settings.cors_origins:
                return JSONResponse(status_code=403, content={'detail': '该来源不允许修改商探报告。'})
            return await call_next(request)
        # Research data is available only after authentication; health remains public.
        public_paths = ('/api/health', '/api/session', '/api/session/login', '/api/session/logout')
        if access_token and request.url.path.startswith('/api/') and request.url.path not in public_paths:
            supplied = request.headers.get('authorization', '').removeprefix('Bearer ')
            session = auth.read(request.cookies.get(COOKIE, ''))
            owner = bool(supplied and secrets.compare_digest(supplied.encode(), access_token.encode()))
            if not session and not owner:
                return JSONResponse(status_code=401, content={'error': {'code': 'LOGIN_REQUIRED', 'message': '请先登录，再访问研究资料。'}})
        if request.method == "POST" and request.url.path not in ('/api/session/login', '/api/session/logout'):
            supplied = request.headers.get("authorization", "").removeprefix("Bearer ")
            session = auth.read(request.cookies.get(COOKIE, ''))
            role = 'owner' if access_token and secrets.compare_digest(supplied.encode(), access_token.encode()) else session['role'] if session else None
            if access_token and not role:
                return JSONResponse(status_code=401, content={"error": {"code": "LIVE_ACCESS_REQUIRED", "message": "请输入正确的真实分析访问码。访问码由网站所有者保管，不是 Amazon 或通义千问 API Key。"}})
            if role == 'demo':
                if request.url.path not in ('/api/analysis', '/api/amazon/search', '/api/zhihu/outline', '/api/analysis/import', '/api/zhihu/search', '/api/zhihu/resolve', '/api/model/check'):
                    return JSONResponse(status_code=403, content={'error': {'code': 'TRIAL_SCOPE', 'message': '测试账号支持有界自动获取、观点整理和评论分析；此操作不在体验范围内。'}})
        # Reject browser cross-origin writes.
        origin = request.headers.get("origin")
        if request.method == "POST" and origin and origin not in settings.cors_origins:
            return JSONResponse(status_code=403, content={"error": {"code": "ORIGIN_REJECTED", "message": "该来源不允许提交分析任务。"}})
        return await call_next(request)

    @app.get('/api/session')
    def current_session(request: Request):
        return auth.describe(request.cookies.get(COOKIE, ''))

    @app.post('/api/session/login')
    def login(request: LoginRequest):
        token = auth.login(request.username.strip(), request.password)
        response = JSONResponse(auth.describe(token))
        response.set_cookie(COOKIE, token, max_age=8*3600, httponly=True, secure=settings.preview_snapshot_enabled, samesite='lax', path='/')
        return response

    @app.post('/api/session/logout')
    def logout():
        response = JSONResponse({'authenticated': False})
        response.delete_cookie(COOKIE, httponly=True, secure=settings.preview_snapshot_enabled, samesite='lax', path='/')
        return response

    @app.exception_handler(PipelineError)
    async def pipeline_error(request, error):
        return JSONResponse(status_code=error.status, content={"error": {"code": error.code, "message": error.message}})

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, error):
        if request.url.path.startswith('/api/session'):
            return JSONResponse(status_code=422, content={'error': {'code': 'INVALID_LOGIN_INPUT', 'message': '请填写用户名和密码。'}})
        if request.url.path == '/api/zhihu/outline':
            return JSONResponse(status_code=422, content={'error': {'code': 'OUTLINE_INVALID_INPUT', 'message': '请提供1–5条有效的知乎观点来源。'}})
        if request.url.path == '/api/zhihu/resolve':
            return JSONResponse(status_code=422, content={'error': {'code': 'INVALID_ZHIHU_URL', 'message': '请填写有效的知乎问题、回答、文章或想法 HTTPS 链接。'}})
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": "输入无效：请检查 Amazon 站点与 ASIN/URL、目标市场、1–5 条非空且标识唯一的卖点及 1–50 条评论上限。"}})

    @app.api_route("/api/health", methods=["GET", "HEAD"])
    def health():
        # Public diagnostics never contain API keys or request/response text.
        model_info = {"model_name": settings.model_name, "model_enable_thinking": settings.model_enable_thinking, "prompt_version": PROMPT_VERSION, "preview_task_id": preview_task_id, "live_access_required": bool(access_token)}
        preview = store.get_task(preview_task_id) if preview_task_id else None
        model_info['preview_ai_available'] = bool(preview and preview.result and preview.result.collection.usable and any(r.analysis_kind == 'ai' for r in preview.result.results))
        return {**model_info, "status": "ok", "provider_configured": bool(settings.brightdata_api_key and settings.brightdata_api_key.get_secret_value().strip()), "model_configured": bool(settings.model_api_key and settings.model_api_key.get_secret_value().strip() and settings.model_name), "collection_authorized": settings.allow_data_collection, "model_authorized": settings.allow_model_calls, "max_reviews": settings.max_reviews, "search_limit": settings.search_limit, "marketplaces": {"US": "文档支持，尚需真实采集验收", "DE": "使用全球商品接口；评论站点可用性尚未实测"}}

    @app.post("/api/model/check")
    async def check_model(request: Request):
        # A fixed, tiny request tests the configured model, not a market claim.
        # The same access guard as analysis protects this potentially billed call.
        settings.require_model()
        if (auth.read(request.cookies.get(COOKIE, '')) or {}).get('role') == 'demo':
            auth.reserve_model()
        probe = settings.model_copy(update={"model_max_tokens": 512})
        output = await ConfigurableModel(probe).analyze({"connection_check": True, "hypotheses": [], "reviews": [], "instruction": "连接检查：没有假设和评论，只返回 {\"hypotheses\":[]}。"})
        if output.hypotheses:
            raise PipelineError("MODEL_OUTPUT_INVALID", "模型连接成功，但未按连接检查要求返回空结果。")
        return {"status": "ok", "model_name": settings.model_name, "message": "模型已完成真实接口调用；此检查不代表市场分析结果。"}

    @app.post('/api/zhihu/outline')
    async def outline_viewpoints(request: OutlineRequest, browser_request: Request):
        demo = (auth.read(browser_request.cookies.get(COOKIE, '')) or {}).get('role') == 'demo'
        return await outlines.outline(request, auth.reserve_model if demo else None)

    @app.get('/api/zhihu/status')
    def zhihu_status():
        return zhihu.status()

    @app.get('/api/zhihu/search')
    def zhihu_snapshot(query: str = Query(default='旅行收纳包', min_length=1, max_length=120)):
        if not query.strip():
            raise PipelineError('INVALID_INPUT', '检索词不能为空。', 422)
        return zhihu.snapshot(query.strip())

    @app.post('/api/zhihu/search')
    async def zhihu_search(request: ZhihuSearchRequest):
        return await zhihu.search(request.query)

    @app.post('/api/zhihu/resolve')
    async def zhihu_resolve(request: ZhihuLinkRequest):
        return await zhihu.resolve(request.url)

    @app.get("/api/amazon/products/{asin}")
    def product(asin: str, marketplace: Marketplace = Marketplace.US):
        data = store.cached("products", asin.upper(), marketplace)
        if data is None:
            raise PipelineError("PRODUCT_NOT_CACHED", "本地还没有该商品资料；GET 不触发可能收费的采集。请配置服务后提交分析。", 404)
        return data

    @app.get('/api/amazon/ready-products')
    def available_review_products():
        return {'products':ready_products(store, settings.max_reviews)}

    @app.get("/api/amazon/budget")
    def budget():
        return BudgetLedger(settings.database_path, settings.monthly_credit_budget).summary()

    @app.post("/api/amazon/search", response_model=SearchResponse)
    async def search(request: SearchRequest, browser_request: Request):
        import hashlib
        from uuid import uuid4
        limit = min(request.limit, settings.search_limit)
        key = hashlib.sha256(f"{request.marketplace}|{request.keyword.casefold()}|{limit}".encode()).hexdigest()
        async with search_lock:
            cached = store.search_cached(key, settings.cache_ttl_seconds)
            if cached:
                return {**cached, "estimated_record_credits": 0}
            settings.require_provider()
            if (auth.read(browser_request.cookies.get(COOKIE, '')) or {}).get('role') == 'demo':
                auth.reserve_collection()
            run_id = 'search-' + str(uuid4())
            rows, snapshot = await amazon_provider.search(request.keyword, request.marketplace, limit, lambda _: None, lambda kind, snap, payload: store.raw(run_id, kind, snap, payload))
            products, duplicates = AmazonDataNormalizer().search(rows, request.keyword, request.marketplace, limit)
            result = SearchResponse(keyword=request.keyword, marketplace=request.marketplace, products=products, returned=len(rows), duplicates=duplicates, limit=limit, estimated_record_credits=len(rows), snapshot_ids=[snapshot], retrieved_at=utcnow())
            store.save_search(key, result.model_dump())
            return result

    @app.get("/api/amazon/products/{asin}/reviews")
    def reviews(asin: str, marketplace: Marketplace = Marketplace.US, limit: int = Query(default=20, ge=1, le=50)):
        data = store.cached("review_sets", asin.upper(), marketplace)
        if data is None:
            raise PipelineError("REVIEWS_NOT_CACHED", "本地还没有该站点评论；未触发外部采集。", 404)
        return {**data, "reviews": data["reviews"][:limit], "marketplace": marketplace}

    @app.post("/api/analysis", status_code=202)
    def analyze(request: AnalysisRequest, background: BackgroundTasks, browser_request: Request):
        # Single-process bounded queue: no automatic retries and no distributed workers.
        demo = (auth.read(browser_request.cookies.get(COOKIE, '')) or {}).get('role') == 'demo'
        cached = saved_reviews(store, request.asin, request.marketplace, min(request.max_reviews, settings.max_reviews))
        if cached is None:
            settings.require_provider()
        if settings.allow_model_calls:
            settings.require_model()
        if demo:
            if settings.allow_model_calls and auth.remaining() == 0:
                raise PipelineError('TRIAL_LIMIT', '今日共享 AI 次数已用完；未开始采集，可查看已有结果。', 429)
            if cached is None:
                auth.reserve_collection()
        task = service.create(request, cached=cached)
        background.add_task(service.run, task.id, before_model=auth.reserve_model if demo else None, cached=cached)
        return task

    @app.post("/api/analysis/import", status_code=202)
    def import_reviews(request: ReviewImportRequest, background: BackgroundTasks, browser_request: Request):
        # Reserve only after all input and service checks, before background work.
        settings.require_model()
        if len(request.reviews) > min(request.max_reviews, settings.max_reviews):
            raise PipelineError('IMPORT_LIMIT_EXCEEDED', '导入评论数量超过本次或服务端上限。', 422)
        if (auth.read(browser_request.cookies.get(COOKIE, '')) or {}).get('role') == 'demo':
            auth.reserve_model()
        task = service.create(request, imported=True)
        background.add_task(service.run, task.id, imported=request)
        return task

    @app.get("/api/analysis/{task_id}")
    def get_task(task_id: str):
        task = store.get_task(task_id)
        if task is None:
            raise PipelineError("TASK_NOT_FOUND", "未找到该分析任务。", 404)
        return task

    return app


app = create_app()
