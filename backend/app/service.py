import asyncio
from uuid import uuid4
from .errors import PipelineError
from .models import AnalysisResponse, Task, utcnow
from .normalizer import AmazonDataNormalizer
from .engine import EvidenceAnalyzer, EvidenceExtractor


class AnalysisService:
    def __init__(self, settings, store, provider, model):
        self.settings, self.store, self.provider, self.model = settings, store, provider, model
        self.lock = asyncio.Lock()

    def create(self, request):
        self.settings.preflight()
        now = utcnow()
        task = Task(id=str(uuid4()), status="queued", stage="等待处理", created_at=now, updated_at=now, request=request)
        with self.store.lock:
            if self.store.active_count() >= 2:
                raise PipelineError("QUEUE_FULL", "当前有任务正在处理，请等待已有任务完成后再提交。", 429)
            self.store.task(task)
        return task

    async def run(self, task_id):
        task = self.store.get_task(task_id)
        async with self.lock:
            def stage(value):
                task.status, task.stage, task.updated_at = "running", value, utcnow()
                self.store.task(task)
            def raw(kind, snapshot_id, payload):
                self.store.raw(task_id, kind, snapshot_id, payload)
            try:
                # Re-check if configuration was revoked while this task was queued.
                self.settings.preflight()
                req = task.request
                collection = await self.provider.fetch(req.asin, req.marketplace, min(req.max_reviews, self.settings.max_reviews), stage, raw)
                stage("清洗评论与检查来源")
                normalizer = AmazonDataNormalizer()
                product = normalizer.product(collection.products, req.asin, req.marketplace, collection.retrieved_at)
                reviews, stats = normalizer.reviews(collection.reviews, req.asin, req.marketplace, collection.retrieved_at, collection.snapshot_ids[-1])
                self.store.save_collection(product, reviews, stats)
                if collection.reviews and stats.usable == 0:
                    raise PipelineError("NO_USABLE_REVIEWS", "数据源返回的记录均为空、错误或与商品及采集站点不符。清洗统计已保存。")
                if reviews:
                    stage("AI 逐条审查证据与立场")
                    payload = EvidenceExtractor().payload(product, req.hypotheses, reviews, req.target_market)
                    output = await self.model.analyze(payload)
                    self.store.raw(task_id, "model_output", "", output.model_dump())
                    results = EvidenceAnalyzer().analyze(req.hypotheses, reviews, output, marketplace=req.marketplace, target_market=req.target_market)
                else:
                    # No model call or static marketing copy when the source contains no reviews.
                    from .models import HypothesisResult, Stance
                    results = [HypothesisResult(analysis_kind="system", hypothesis_id=h.id, status="INSUFFICIENT", counts={s.value: 0 for s in Stance}, evidence=[], ai_summary="未执行 AI 分析：数据源未返回可用评论。", gaps=["没有消费者评论，无法判断该假设。"], questions=[], copy_a="", copy_b="", actions=["取得相关消费者直接反馈后再开展分析。"], inference_label="系统数据检查，非 AI 生成结论。") for h in req.hypotheses]
                stage("校验证据引用与整理结果")
                label = "Amazon 美国站（US）" if req.marketplace == "US" else "Amazon 德国站（DE）"
                task.result = AnalysisResponse(product=product, collection=stats, retrieved_at=collection.retrieved_at, applicability=f"采集站点为 {label}。评论者所在地与国籍未验证。下一步拟验证的市场为「{req.target_market}」。", results=results, collection_ids=collection.snapshot_ids)
                task.status, task.stage, task.updated_at = "complete", "分析完成", utcnow()
                self.store.task(task)
            except PipelineError as error:
                task.status, task.stage, task.updated_at = "failed", "任务未完成", utcnow()
                task.error = {"code": error.code, "message": error.message}
                self.store.task(task)
            except Exception:
                # Do not return raw exception messages: upstream libraries may embed secrets.
                task.status, task.stage, task.updated_at = "failed", "任务未完成", utcnow()
                task.error = {"code": "INTERNAL_ERROR", "message": "处理失败；请根据任务 ID 检查本地记录，未返回替代结论。"}
                self.store.task(task)
