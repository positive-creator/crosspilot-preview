import asyncio
import json
import httpx
import pytest
from fastapi.testclient import TestClient
from backend.app.config import Settings
from backend.app.errors import PipelineError
from backend.app.main import create_app
from backend.app.models import Marketplace
from backend.app.provider import AmazonDataProvider
from .conftest import ASIN, SyntheticModel, SyntheticProvider, rows


def test_rest_cap_and_snapshot_preservation(settings):
    requests, saved = [], []
    def respond(req):
        requests.append(req)
        if req.method == "POST":
            body=json.loads(req.content)
            assert isinstance(body, list) and len(body) == 1
            kind = "reviews" if "max_reviews" in body[0] else "products"
            if kind == "reviews": assert body[0]["max_reviews"] == 20
            return httpx.Response(200,json={"snapshot_id":"sd_SYNTHETIC_"+kind})
        if "/progress/" in str(req.url): return httpx.Response(200,json={"status":"ready"})
        return httpx.Response(200,json=rows() if "reviews" in str(req.url) else [{"asin":ASIN}])
    provider=AmazonDataProvider(settings,httpx.MockTransport(respond))
    result=asyncio.run(provider.fetch(ASIN,Marketplace.US,50,lambda s:None,lambda *args:saved.append(args)))
    assert len(result.reviews)==3 and len(saved)==4
    assert len([r for r in requests if r.method == "POST"])==2


@pytest.mark.parametrize("failure", ["401","timeout","bad_json"])
def test_provider_failure_never_retriggers_or_leaks(settings,failure):
    count=0
    def respond(req):
        nonlocal count
        count+=1
        if failure=="timeout": raise httpx.ReadTimeout("SYNTHETIC-NOT-A-REAL-KEY",request=req)
        return httpx.Response(401,text="SYNTHETIC-NOT-A-REAL-KEY") if failure=="401" else httpx.Response(200,text="bad")
    with pytest.raises(PipelineError) as exc:
        asyncio.run(AmazonDataProvider(settings,httpx.MockTransport(respond)).fetch(ASIN,Marketplace.US,20,lambda s:None,lambda *a:None))
    assert count == 1 and "SYNTHETIC-NOT-A-REAL-KEY" not in str(exc.value)


def test_full_api_synthetic_pipeline_and_cached_gets(settings,request_data):
    provider=SyntheticProvider()
    app=create_app(settings,provider,SyntheticModel())
    with TestClient(app) as client:
        health=client.get("/api/health").json()
        assert health["model_configured"] is True
        created=client.post("/api/analysis",json={**request_data, "asin_or_url": f"https://www.amazon.com/dp/{ASIN}", "target_market": "德国消费者"})
        assert created.status_code==202
        task=client.get("/api/analysis/"+created.json()["id"]).json()
        assert task["status"]=="complete",task
        result=task["result"]
        assert result["product"]["marketplace"] == "US"
        assert "所在地与国籍未验证" in result["applicability"]
        assert "下一步拟验证的市场为「德国消费者」" in result["applicability"]
        assert result["collection"]["usable"]==3
        assert [r["status"] for r in result["results"]]==["INSUFFICIENT","INSUFFICIENT","INSUFFICIENT"]
        assert result["results"][0]["decision"]["n_polarized"] == 2
        assert result["costs"]["actual_usd"] is None
        assert client.get(f"/api/amazon/products/{ASIN}").status_code==200
        assert len(client.get(f"/api/amazon/products/{ASIN}/reviews").json()["reviews"])==3
        assert client.get(f"/api/amazon/products/{ASIN}?marketplace=DE").status_code==404
        assert provider.calls==1
        assert "SYNTHETIC-NOT-A-REAL-KEY" not in json.dumps(task)


@pytest.mark.parametrize("missing,expected",[("provider","PROVIDER_NOT_CONFIGURED"),("model","MODEL_NOT_CONFIGURED"),("permission","COLLECTION_NOT_AUTHORIZED")])
def test_missing_credentials_checked_before_billed_calls(settings,request_data,missing,expected):
    if missing=="provider": settings.brightdata_api_key=None
    if missing=="model": settings.model_api_key=None
    if missing=="permission": settings.allow_data_collection=False
    provider=SyntheticProvider()
    with TestClient(create_app(settings,provider,SyntheticModel())) as client:
        response=client.post("/api/analysis",json=request_data)
        assert response.json()["error"]["code"]==expected
        assert provider.calls==0


def test_invalid_request_and_cross_origin(settings,request_data):
    with TestClient(create_app(settings,SyntheticProvider(),SyntheticModel())) as client:
        assert client.post("/api/analysis",json={**request_data,"max_reviews":51}).status_code==422
        assert client.post("/api/analysis",json={**request_data,"hypotheses":request_data["hypotheses"][:2]}).status_code==422
        assert client.post("/api/analysis",json=request_data,headers={"origin":"https://untrusted.example"}).status_code==403


def test_model_failure_preserves_collected_data_and_task_error(settings,request_data):
    class BrokenModel:
        async def analyze(self,payload): raise PipelineError("MODEL_TIMEOUT","模型响应超时，数据已保存。")
    with TestClient(create_app(settings,SyntheticProvider(),BrokenModel())) as client:
        created=client.post("/api/analysis",json=request_data).json()
        task=client.get("/api/analysis/"+created["id"]).json()
        assert task["status"]=="failed" and task["result"] is None
        assert task["error"]["code"]=="MODEL_TIMEOUT"
        assert client.get(f"/api/amazon/products/{ASIN}/reviews").status_code==200


def test_empty_source_reports_system_insufficient_without_model_or_fake_copy(settings,request_data):
    from .conftest import collection
    class EmptyProvider:
        async def fetch(self,*args): return collection([])
    class NeverCallModel:
        async def analyze(self,payload): raise AssertionError("Empty source must not call model")
    with TestClient(create_app(settings,EmptyProvider(),NeverCallModel())) as client:
        task_id=client.post("/api/analysis",json=request_data).json()["id"]
        task=client.get("/api/analysis/"+task_id).json()
        assert task["status"] == "complete"
        result=task["result"]["results"][0]
        assert result["analysis_kind"] == "system" and result["status"] == "INSUFFICIENT"
        assert result["copy_a"] == "" and result["questions"] == []


def test_queue_limit_and_restart_do_not_repeat_billed_jobs(settings,request_data):
    from backend.app.models import AnalysisRequest
    from backend.app.storage import Store
    service=create_app(settings,SyntheticProvider(),SyntheticModel()).state.service
    first=service.create(AnalysisRequest.model_validate(request_data))
    service.create(AnalysisRequest.model_validate(request_data))
    with pytest.raises(PipelineError) as exc: service.create(AnalysisRequest.model_validate(request_data))
    assert exc.value.code == "QUEUE_FULL"
    # A collection-only script opening the same DB must not interrupt active tasks.
    assert Store(settings.database_path).get_task(first.id).status == "queued"
    restarted=Store(settings.database_path,recover_interrupted=True)
    assert restarted.get_task(first.id).error["code"] == "INTERRUPTED"
