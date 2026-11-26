from fastapi import BackgroundTasks, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from .config import Settings
from .errors import PipelineError
from .models import AnalysisRequest, Marketplace
from .provider import AmazonDataProvider
from .engine import ConfigurableModel
from .service import AnalysisService
from .storage import Store
from .reference import router as reference_router
from .prompts import PROMPT_VERSION


def create_app(settings=None, provider=None, model=None):
    settings = settings or Settings()
    store = Store(settings.database_path, recover_interrupted=True)
    service = AnalysisService(settings, store, provider or AmazonDataProvider(settings), model or ConfigurableModel(settings))
    app = FastAPI(title="CrossPilot 证据分析 API", version="0.2.0")
    app.include_router(reference_router)
    app.state.service, app.state.store = service, store
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["GET", "POST"], allow_headers=["Content-Type"], allow_credentials=False)

    @app.middleware("http")
    async def origin_guard(request: Request, call_next):
        # Local MVP has no user authentication. Reject browser cross-origin writes.
        origin = request.headers.get("origin")
        if request.method == "POST" and origin and origin not in settings.cors_origins:
            return JSONResponse(status_code=403, content={"error": {"code": "ORIGIN_REJECTED", "message": "该来源不允许提交分析任务。"}})
        return await call_next(request)

    @app.exception_handler(PipelineError)
    async def pipeline_error(request, error):
        return JSONResponse(status_code=error.status, content={"error": {"code": error.code, "message": error.message}})

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, error):
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": "输入无效：请检查 Amazon 站点与 ASIN/URL、目标市场、3–5 条非空且标识唯一的卖点及 1–50 条评论上限。"}})

    @app.get("/api/health")
    def health():
        # Public diagnostics never contain API keys or request/response text.
        model_info = {"model_name": settings.model_name, "model_enable_thinking": settings.model_enable_thinking, "prompt_version": PROMPT_VERSION}
        return {**model_info, "status": "ok", "provider_configured": bool(settings.brightdata_api_key and settings.brightdata_api_key.get_secret_value().strip()), "model_configured": bool(settings.model_api_key and settings.model_api_key.get_secret_value().strip() and settings.model_name), "collection_authorized": settings.allow_data_collection, "model_authorized": settings.allow_model_calls, "max_reviews": settings.max_reviews, "marketplaces": {"US": "文档支持，尚需真实采集验收", "DE": "使用全球商品接口；评论站点可用性尚未实测"}}

    @app.get("/api/amazon/products/{asin}")
    def product(asin: str, marketplace: Marketplace = Marketplace.US):
        data = store.cached("products", asin.upper(), marketplace)
        if data is None:
            raise PipelineError("PRODUCT_NOT_CACHED", "本地还没有该商品资料；GET 不触发可能收费的采集。请配置服务后提交分析。", 404)
        return data

    @app.get("/api/amazon/products/{asin}/reviews")
    def reviews(asin: str, marketplace: Marketplace = Marketplace.US, limit: int = Query(default=20, ge=1, le=50)):
        data = store.cached("review_sets", asin.upper(), marketplace)
        if data is None:
            raise PipelineError("REVIEWS_NOT_CACHED", "本地还没有该站点评论；未触发外部采集。", 404)
        return {**data, "reviews": data["reviews"][:limit], "marketplace": marketplace}

    @app.post("/api/analysis", status_code=202)
    def analyze(request: AnalysisRequest, background: BackgroundTasks):
        # Single-process bounded queue: no automatic retries and no distributed workers.
        task = service.create(request)
        background.add_task(service.run, task.id)
        return task

    @app.get("/api/analysis/{task_id}")
    def get_task(task_id: str):
        task = store.get_task(task_id)
        if task is None:
            raise PipelineError("TASK_NOT_FOUND", "未找到该分析任务。", 404)
        return task

    return app


app = create_app()
