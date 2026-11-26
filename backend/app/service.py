import asyncio
from uuid import uuid4
from .errors import PipelineError
from .models import AnalysisResponse, EvidenceRecord, Task, utcnow
from .normalizer import AmazonDataNormalizer
from .engine import EvidenceAnalyzer, EvidenceExtractor


class AnalysisService:
    def __init__(self, settings, store, provider, model):
        self.settings, self.store, self.provider, self.model = settings, store, provider, model
        self.lock = asyncio.Lock()

    def create(self, request):
        self.settings.require_provider()
        if self.settings.allow_model_calls:
            self.settings.require_model()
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
            cache_hits = 0
            def raw(kind, snapshot_id, payload):
                nonlocal cache_hits
                cache_hits += int(kind.endswith("_cache"))
                self.store.raw(task_id, kind, snapshot_id, payload)
            try:
                req = task.request
                use_model = bool(req.hypotheses and self.settings.allow_model_calls and self.settings.model_api_key and self.settings.model_name)
                if req.hypotheses and self.settings.allow_model_calls:
                    self.settings.require_model()
                collection = await self.provider.fetch(req.asin, req.marketplace, min(req.max_reviews, self.settings.max_reviews), stage, raw)
                stage("清洗评论与检查来源")
                normalizer = AmazonDataNormalizer()
                product = normalizer.product(collection.products, req.asin, req.marketplace, collection.retrieved_at)
                reviews, stats = normalizer.reviews(collection.reviews, req.asin, req.marketplace, collection.retrieved_at, collection.snapshot_ids[-1])
                stats.cache_hits = cache_hits
                source_note = ""
                blocked = bool(collection.reviews) and all(isinstance(row, dict) and row.get("error_code") == "blocked" for row in collection.reviews)
                if blocked:
                    source_note = "评论采集受限：Amazon 要求登录后查看评论。本次仅取得真实商品资料，未取得可用评论，未运行 AI 判断。"
                    stats.warnings.append(source_note)
                self.store.save_collection(product, reviews, stats)
                if collection.reviews and stats.usable == 0 and not blocked:
                    raise PipelineError("NO_USABLE_REVIEWS", "数据源返回的记录均为空、错误或与商品及采集站点不符。清洗统计已保存。")
                if use_model and reviews:
                    stage("AI 逐条审查证据与立场")
                    payload = EvidenceExtractor().payload(product, req.hypotheses, reviews, req.target_market)
                    output = await self.model.analyze(payload)
                    self.store.raw(task_id, "model_output", "", output.model_dump())
                    results = EvidenceAnalyzer().analyze(req.hypotheses, reviews, output, marketplace=req.marketplace, target_market=req.target_market)
                else:
                    from .models import HypothesisResult, Judgment, Stance
                    results = []
                    for hypothesis in req.hypotheses:
                        evidence = [EvidenceRecord(review=review, judgment=Judgment(evidence_id=review.evidence_id, stance=Stance.NEUTRAL, reason="仅完成数据采集，未调用 AI 判断评论立场。", quote="", translation_zh=None)) for review in reviews]
                        results.append(HypothesisResult(analysis_kind="system", hypothesis_id=hypothesis.id, status="INSUFFICIENT", counts={s.value: len(evidence) if s == Stance.NEUTRAL else 0 for s in Stance}, evidence=evidence, ai_summary="真实数据采集成功；本次未启用 AI 模型，以下评论仅作为原始证据展示。" if reviews else source_note or "未执行 AI 分析：数据源未返回可用评论。", gaps=[source_note or "尚未调用 AI 模型，不能判断评论对该卖点的立场。"], questions=[], copy_a="", copy_b="", actions=["先向 Bright Data 核查评论来源的可用性，补充可用评论后再判断卖点。" if source_note else "确认模型费用后，再运行带 AI 立场的分析。"], inference_label="系统数据检查，非 AI 生成结论。"))
                stage("校验证据引用与整理结果")
                label = "Amazon 美国站（US）" if req.marketplace == "US" else "Amazon 德国站（DE）"
                task.result = AnalysisResponse(product=product, collection=stats, retrieved_at=collection.retrieved_at, applicability=f"采集站点为 {label}。评论者所在地与国籍未验证。下一步拟验证的市场为「{req.target_market}」。", results=results, collection_ids=collection.snapshot_ids, raw_reviews=reviews)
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
