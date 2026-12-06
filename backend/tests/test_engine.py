import asyncio
import httpx
import pytest
from backend.app.engine import ConfigurableModel, EvidenceAnalyzer, EvidenceExtractor
from backend.app.errors import PipelineError
from backend.app.models import AnalysisRequest, Marketplace, utcnow
from backend.app.normalizer import AmazonDataNormalizer
from .conftest import ASIN, TEXTS, rows, output_for


def prepare(request_data, texts):
    n = AmazonDataNormalizer()
    p = n.product([{"asin":ASIN}], ASIN, Marketplace.US, utcnow())
    reviews, _ = n.reviews(rows(texts), ASIN, Marketplace.US, utcnow(), "sd_SYNTHETIC")
    req = AnalysisRequest.model_validate(request_data)
    return req, reviews, output_for(EvidenceExtractor().payload(p, req.hypotheses, reviews, req.target_market))


def test_a_explicit_support_and_sample_limit(request_data):
    req, reviews, out = prepare(request_data, [TEXTS[0],TEXTS[0]+" Second distinct synthetic scenario."])
    result = EvidenceAnalyzer().analyze(req.hypotheses,reviews,out)[0]
    assert result.status == "INSUFFICIENT" and result.counts["SUPPORT"] == 2
    assert result.decision.n_polarized < 30
    assert any("所在地或国籍" in gap for gap in result.gaps)


def test_sister_storefront_never_claims_target_market_support(request_data):
    req, reviews, out = prepare(request_data, [TEXTS[0]])
    reviews[0].review_domain = 'www.amazon.ca'
    result = EvidenceAnalyzer().analyze(req.hypotheses, reviews, out, marketplace='US')[0]
    assert result.status == 'INSUFFICIENT'
    assert result.decision.gate_status == 'review_storefront_mismatch'
    assert result.counts['SUPPORT'] == 1
    assert any('其他站点' in gap for gap in result.gaps)


def test_b_explicit_opposition_is_retained(request_data):
    req, reviews, out = prepare(request_data, [TEXTS[1]])
    result = EvidenceAnalyzer().analyze(req.hypotheses,reviews,out)[0]
    assert result.counts["OPPOSE"] == 1 and result.counts["SUPPORT"] == 0
    assert result.evidence[0].judgment.stance == "OPPOSE"
    assert "反对" in result.gaps[0]


def test_c_zipper_review_is_irrelevant_not_capacity_opposition(request_data):
    req, reviews, out = prepare(request_data, [TEXTS[2]])
    result = EvidenceAnalyzer().analyze(req.hypotheses,reviews,out)[0]
    assert result.status == "INSUFFICIENT"
    assert result.counts["IRRELEVANT"] == 1 and result.counts["OPPOSE"] == 0


def test_both_sides_and_single_support(request_data):
    req, reviews, out = prepare(request_data, TEXTS)
    assert EvidenceAnalyzer().analyze(req.hypotheses,reviews,out)[0].status == "INSUFFICIENT"
    req, reviews, out = prepare(request_data, [TEXTS[0]])
    assert EvidenceAnalyzer().analyze(req.hypotheses,reviews,out)[0].status == "INSUFFICIENT"


@pytest.mark.parametrize("bad", ["unknown_id", "fabricated_quote", "duplicate", "missing"])
def test_hallucinated_or_unaccounted_evidence_rejected(request_data,bad):
    req, reviews, out = prepare(request_data,TEXTS)
    if bad == "unknown_id": out.hypotheses[0].judgments[0].evidence_id = "invented"
    if bad == "fabricated_quote": out.hypotheses[0].judgments[0].quote = "A fabricated consumer comment"
    if bad == "duplicate": out.hypotheses[0].judgments.append(out.hypotheses[0].judgments[0])
    if bad == "missing": out.hypotheses[0].judgments.pop()
    with pytest.raises(PipelineError): EvidenceAnalyzer().analyze(req.hypotheses,reviews,out)


def test_summary_uses_validated_counts_and_keeps_opposition(request_data):
    req, reviews, out = prepare(request_data, TEXTS)
    finding = out.hypotheses[0]
    finding.summary = "100% 的德国消费者支持该卖点；没有反对意见。"
    finding.judgments.reverse()
    result = EvidenceAnalyzer().analyze(req.hypotheses, reviews, out)[0]
    assert result.status == "INSUFFICIENT"
    assert "支持 1 条、反对 1 条、中立 0 条、不相关 1 条" in result.ai_summary
    assert "德国" not in result.ai_summary and "100%" not in result.ai_summary


def test_irrelevant_review_cannot_be_cited_and_related_translation_must_have_text(request_data):
    req, reviews, out = prepare(request_data, TEXTS)
    irrelevant = out.hypotheses[0].judgments[2]
    irrelevant.quote = reviews[2].text
    with pytest.raises(PipelineError, match="不相关评论不能作为引用证据"):
        EvidenceAnalyzer().analyze(req.hypotheses, reviews, out)
    irrelevant.quote = ""
    out.hypotheses[0].judgments[0].translation_zh = "  "
    with pytest.raises(PipelineError, match="中文翻译"):
        EvidenceAnalyzer().analyze(req.hypotheses, reviews, out)


@pytest.mark.parametrize("response", [httpx.Response(401,json={"error":"SYNTHETIC-MODEL-KEY"}),httpx.Response(200,json={"choices":[{"message":{"content":"{invalid"}}]})])
def test_model_failure_has_no_static_fallback_or_secret(settings,response):
    model = ConfigurableModel(settings, httpx.MockTransport(lambda request:response))
    with pytest.raises(PipelineError) as exc: asyncio.run(model.analyze({"synthetic_test":True}))
    assert "SYNTHETIC-MODEL-KEY" not in str(exc.value)
