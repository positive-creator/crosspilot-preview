import asyncio
from uuid import uuid4
from .errors import PipelineError
from .models import AnalysisResponse, DOMAINS, EvidenceRecord, Task, utcnow
from .normalizer import AmazonDataNormalizer
from .engine import EvidenceAnalyzer, EvidenceExtractor


class AnalysisService:
    def __init__(self, settings, store, provider, model):
        self.settings, self.store, self.provider, self.model = settings, store, provider, model
        self.lock = asyncio.Lock()

    def create(self, request, *, imported=False, cached=None):
        if imported:
            self.settings.require_model()
            if len(request.reviews) > min(request.max_reviews, self.settings.max_reviews):
                raise PipelineError("IMPORT_LIMIT_EXCEEDED", "导入评论数量超过本次或服务端的评论上限。", 422)
        elif cached is None:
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

    async def run(self, task_id, imported=None, before_model=None, cached=None):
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
                if cached is not None:
                    from .provider import RawCollection
                    stage('读取已保存的真实评论，无需 Amazon 登录')
                    product, reviews, stats = cached.product, cached.reviews, cached.stats
                    collection = RawCollection([], [], cached.retrieved_at, [f'saved-reviews:{req.marketplace}:{req.asin}'])
                    raw('saved_reviews_cache', collection.snapshot_ids[0], {'asin':req.asin, 'count':len(reviews), 'retrieved_at':cached.retrieved_at})
                else:
                    if imported is not None:
                        from .provider import RawCollection
                        rows = [{"asin": r.asin, "review_id": r.review_id, "review_header": r.title,
                                 "review_text": r.text, "rating": r.rating, "review_posted_date": r.published_at,
                                 "is_verified": r.verified_purchase, "helpful_count": r.helpful_votes,
                                 "url": r.source_url} for r in imported.reviews]
                        collection = RawCollection([{"asin": req.asin, "title": imported.product_title}], rows, utcnow(), [f"browser-import:{task_id}"])
                        raw("browser_import", collection.snapshot_ids[0], {"reviews": rows, "notice": "用户登录浏览器后导入；非 Bright Data 采集，来源归属需人工复核。"})
                    else:
                        collection = await self.provider.fetch(req.asin, req.marketplace, min(req.max_reviews, self.settings.max_reviews), stage, raw)
                    stage("清洗评论与检查来源")
                    normalizer = AmazonDataNormalizer()
                    product = normalizer.product(collection.products, req.asin, req.marketplace, collection.retrieved_at)
                    reviews, stats = normalizer.reviews(collection.reviews, req.asin, req.marketplace, collection.retrieved_at, collection.snapshot_ids[-1])
                    stats.cache_hits = cache_hits
                    if imported is not None:
                        product.source = "amazon_browser_import"
                        for review in reviews:
                            review.source = "amazon_browser_import"
                        stats.warnings.append("来自登录浏览器的人工导入评论；未传输浏览器会话或账户信息。来源及 ASIN 归属需人工复核；小样本不代表市场整体。")
                source_note = ""
                from .provider import review_access_issue
                issue = review_access_issue(collection.reviews)
                blocked = bool(issue)
                stats.review_access = 'cached' if cached is not None else issue or stats.review_access or ('available' if reviews else 'empty')
                if blocked:
                    source_note = ("评论采集受限：Amazon 要求登录后查看评论。" if issue == 'login_required' else "评论采集受限：Amazon 阻止了本次远端评论访问。") + "本次仅取得真实商品资料，未取得可用评论，未运行 AI 判断。请保留商品与假设，改用已登录浏览器的评论导入；网站服务器不会接收你的 Amazon 密码或登录会话。"
                    stats.warnings.append(source_note)
                elif stats.review_source_domain:
                    stats.warnings.append(
                        f"本批评论来自同一 ASIN 在 {stats.review_source_domain} 的公开页面（{stats.usable} 条），请求站点为 {DOMAINS[req.marketplace]}。"
                        "这些是真实消费者评论，但站点与评论者所在地不同，不能直接等同于目标站点的评论分布；来源链接已保留，样本量不代表市场整体。"
                    )
                self.store.save_collection(product, reviews, stats)
                if collection.reviews and stats.usable == 0 and not blocked:
                    raise PipelineError("NO_USABLE_REVIEWS", "数据源返回的记录均为空、错误或与商品及采集站点不符。清洗统计已保存。")
                if use_model and reviews:
                    if before_model is not None:
                        before_model()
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
                scope = f"请求站点为 {label}。" + (f"本批实际评论来源为 {stats.review_source_domain}，仅作探索线索。" if stats.review_source_domain else "")
                task.result = AnalysisResponse(product=product, collection=stats, retrieved_at=collection.retrieved_at, applicability=(f"本次使用已存真实评论，原采集时间 {cached.retrieved_at}，并非重新抓取的最新评论。" if cached is not None else "") + scope + f"评论者所在地与国籍未验证。下一步拟验证的市场为「{req.target_market}」。", results=results, collection_ids=collection.snapshot_ids, raw_reviews=reviews)
                if cached is not None:
                    task.result.source = '已保存的真实 Amazon 评论（保留原始来源）'
                    task.result.costs = {'actual_usd':None, 'billing_verified':False, 'note':'本次未请求外部采集；AI为当前问题重新分析已有真实评论。'}
                if imported is not None:
                    task.result.source = "Amazon 登录浏览器评论导入（非 Bright Data 采集）"
                    task.result.costs = {"actual_usd": None, "billing_verified": False, "note": "本次未调用 Bright Data；评论交由服务端配置的模型处理，模型用量与费用以供应商记录为准。"}
                task.status, task.stage, task.updated_at = "complete", "分析完成" if reviews else "等待导入真实评论", utcnow()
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
