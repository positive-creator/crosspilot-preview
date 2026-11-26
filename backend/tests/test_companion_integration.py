"""Offline integration checks; no credentials or external collection."""
import hashlib
import httpx
import pytest
from fastapi.testclient import TestClient
from backend.app.main import create_app
from backend.app.config import Settings
from backend.app.engine import EvidenceAnalyzer
from backend.app.decision import Signal
from backend.companion.domain.evidence import EvidenceLevel, Stance, decide
from .conftest import TEXTS
from .test_engine import prepare


@pytest.mark.parametrize("support,oppose,status", [(21,9,"LIMITED_SUPPORT"),(9,21,"REFUTED"),(15,15,"CONFLICT"),(20,10,"CONFLICT"),(29,0,"INSUFFICIENT")])
def test_shared_gate_and_wilson_mapping(request_data, support, oppose, status):
    texts = [(TEXTS[0] if i < support else TEXTS[1]) + " " + hashlib.sha256(f"synthetic-independent-{i}".encode()).hexdigest() for i in range(support + oppose)]
    req, reviews, output = prepare(request_data, texts)
    result = EvidenceAnalyzer().analyze(req.hypotheses, reviews, output)[0]
    assert result.status == status
    assert result.decision.n_polarized == support + oppose
    assert result.decision.dedup_duplicated == 0
    assert "非随机" in result.decision.limitation


def test_duplicate_batch_cannot_pass_gate():
    text = "Synthetic identical long review about a bag for offline tests only."
    result = decide([Signal(text, Stance.SUPPORT) for _ in range(30)])
    assert result.state == "insufficient"
    assert result.n_polarized == 1 and result.dedup_duplicated == 29
    # Background and Chinese experience never change the preference verdict.
    for level in [EvidenceLevel.L2, EvidenceLevel.L3]:
        result = decide([Signal(str(i), Stance.SUPPORT, level) for i in range(100)])
        assert result.state == "insufficient" and result.gate_status == "no_l1"


def test_us_sample_cannot_support_german_target(request_data):
    texts = [TEXTS[0] + hashlib.sha256(f"market-test-{i}".encode()).hexdigest() for i in range(30)]
    req, reviews, output = prepare(request_data, texts)
    result = EvidenceAnalyzer().analyze(req.hypotheses, reviews, output, marketplace="US", target_market="德国消费者")[0]
    assert result.status == "INSUFFICIENT" and result.decision.gate_status == "market_mismatch"


def test_reference_endpoint_is_offline_and_preserves_provenance(settings, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Snapshot reading must never call an external service")
    monkeypatch.setattr(httpx.Client, "send", forbidden)
    # TestClient itself needs send, so use ASGI transport via AsyncClient instead.
    import asyncio
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=create_app(settings)), base_url="http://test") as client:
            response = await client.get("/api/evidence", params={"query": "旅行收纳包"})
            assert response.status_code == 200
            data = response.json()
            assert data["stance"] == "insufficient" and data["decision"]["n_l1"] == 0
            assert len(data["l2_cards"]) == 3 and data["total_cards"] == 8
            assert data["provenance"]["captured_at"] == "2026-11-18"
            assert data["provenance"]["raw_payload_status"] == "missing"
            assert all(card["level"] == "L3" and card["downgrade_reasons"] for card in data["cards"])
            absent = (await client.get("/api/evidence", params={"query":"完全未知的合成产品XYZ"})).json()
            assert absent["l2_cards"] == [] and absent["cards"] == [] and absent["l2_notice"]
            assert "backend" not in absent["l2_notice"]
            assert (await client.get("/api/evidence", params={"query":"x"*121})).status_code == 422
    asyncio.run(run())


def test_llm_aliases_do_not_enable_paid_calls(monkeypatch):
    monkeypatch.setenv("LLM_API_BASE", "https://synthetic.example/v1")
    monkeypatch.setenv("LLM_API_KEY", "SYNTHETIC-KEY")
    monkeypatch.setenv("LLM_MODEL", "synthetic-model")
    settings = Settings(_env_file=None)
    assert settings.model_base_url == "https://synthetic.example/v1"
    assert settings.model_name == "synthetic-model"
    assert settings.model_api_key.get_secret_value() == "SYNTHETIC-KEY"
    assert not settings.allow_model_calls and not settings.allow_data_collection
