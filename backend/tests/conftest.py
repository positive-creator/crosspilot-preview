"""All fixtures in this directory are SYNTHETIC; no real Amazon data or paid calls."""
from pathlib import Path
import pytest
from backend.app.config import Settings
from backend.app.models import AnalysisRequest, ModelOutput, utcnow
from backend.app.provider import RawCollection

ASIN = "B07PVFB73Y"
TEXTS = ["SYNTHETIC: More capacity is better for my long trips.", "SYNTHETIC: More capacity is bulky; I prefer a smaller bag.", "SYNTHETIC: The zipper broke after a week."]


def rows(texts=None):
    return [{"asin": ASIN, "review_id": f"SYNTHETIC-{i}", "review_text": text, "rating": 4, "review_posted_date": "2026-11-01", "is_verified": False, "helpful_count": 0} for i, text in enumerate(TEXTS if texts is None else texts)]


def collection(texts=None):
    return RawCollection([{"asin": ASIN, "title": "SYNTHETIC TEST 旅行收纳包", "final_price": 20, "currency": "USD"}], rows(texts), utcnow(), ["sd_synthetic_product", "sd_synthetic_reviews"])


def output_for(payload):
    result = []
    for h in payload["hypotheses"]:
        judgments = []
        for r in payload["reviews"]:
            body = r["text"]
            stance = "IRRELEVANT"
            if h["id"] == "capacity":
                stance = "OPPOSE" if "bulky" in body else "SUPPORT" if "More capacity is better" in body else "IRRELEVANT"
            judgments.append({"evidence_id": r["evidence_id"], "stance": stance, "reason": f"合成测试：{r['evidence_id']} 的正文{'讨论容量' if stance != 'IRRELEVANT' else '未讨论该卖点'}。", "quote": body if stance != "IRRELEVANT" else "", "translation_zh": "合成译文：更大容量适合长途旅行。" if stance == "SUPPORT" else "合成译文：更大容量笨重，更喜欢小包。" if stance == "OPPOSE" else None})
        result.append({"hypothesis_id": h["id"], "judgments": judgments, "summary": "合成评测输出，仅用于验证流程。", "gaps": ["合成样本不代表消费者研究。"], "questions": ["实际出行时装什么？", "最近的收纳经历？", "如何取舍体积与容量？"], "copy_a": "合成待测试文案 A", "copy_b": "合成待测试文案 B", "actions": ["收集授权真实样本后再测试。"]})
    return ModelOutput.model_validate({"hypotheses": result})


class SyntheticProvider:
    calls = 0
    async def fetch(self, asin, marketplace, limit, stage, raw):
        self.calls += 1
        stage("合成测试采集")
        data = collection()
        raw("reviews", data.snapshot_ids[-1], data.reviews)
        return data


class SyntheticModel:
    async def analyze(self, payload):
        return output_for(payload)


@pytest.fixture
def settings(tmp_path):
    return Settings(_env_file=None, brightdata_api_key="SYNTHETIC-NOT-A-REAL-KEY", model_api_key="SYNTHETIC-MODEL-KEY", model_name="synthetic-test-only", allow_data_collection=True, allow_model_calls=True, max_reviews=20, monthly_credit_budget=50, database_path=tmp_path / "test.sqlite", provider_poll_seconds=0)


@pytest.fixture
def request_data():
    return {"asin_or_url": ASIN, "marketplace": "US", "target_market": "美国站商品评论，非国籍判断", "hypotheses": [{"id":"capacity", "text":"容量越大越好"}, {"id":"compartments", "text":"隔层越多越好"}, {"id":"price", "text":"价格越便宜越有吸引力"}], "max_reviews":20}
