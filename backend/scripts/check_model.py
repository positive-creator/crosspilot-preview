"""Model-only preflight. No network unless --execute is explicitly supplied."""
import argparse
import asyncio
import json
from backend.app.config import Settings
from backend.app.engine import ConfigurableModel, EvidenceAnalyzer, EvidenceExtractor
from backend.app.errors import PipelineError
from backend.app.models import AmazonProduct, Hypothesis, Review, utcnow
from backend.app.prompts import PROMPT_VERSION


async def main():
    parser = argparse.ArgumentParser(description="模型预检；--execute 会消耗模型额度，不采集 Amazon 数据。")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    settings = Settings()
    report = {
        "model": settings.model_name,
        "configured": bool(settings.model_api_key and settings.model_api_key.get_secret_value().strip() and settings.model_name),
        "authorized": settings.allow_model_calls,
        "prompt_version": PROMPT_VERSION,
        "external_call_attempted": False,
        "status": "preflight_only",
    }
    try:
        settings.require_model()
        if args.execute:
            now = utcnow()
            hypotheses = [Hypothesis(id="capacity", text="容量越大越好"), Hypothesis(id="compartments", text="隔层越多越好"), Hypothesis(id="price", text="价格越便宜越好")]
            product = AmazonProduct(asin="B000000000", marketplace="US", url="https://www.amazon.com/dp/B000000000", title="SYNTHETIC 模型接口测试，非真实商品", retrieved_at=now)
            reviews = [Review(evidence_id="synthetic-1", asin=product.asin, marketplace="US", text="SYNTHETIC TEST ONLY: I prefer a smaller bag because a bigger one becomes bulky on short trips.", retrieved_at=now, record_locator="synthetic:1")]
            payload = EvidenceExtractor().payload(product, hypotheses, reviews, "合成接口验证，非消费者研究")
            report["external_call_attempted"] = True
            output = await ConfigurableModel(settings).analyze(payload)
            results = EvidenceAnalyzer().analyze(hypotheses, reviews, output)
            report.update(status="validated", hypotheses_validated=len(results), note="只验证合成样本的接口、schema与引文，不证明真实模型语义准确率。")
    except PipelineError as error:
        report.update(status="blocked", error={"code": error.code, "message": error.message})
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["status"] == "blocked" else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
