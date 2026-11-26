"""Read-only companion snapshots. This route never triggers live collection."""
import json
from fastapi import APIRouter, Query
from backend.companion.routers.evidence import search_evidence
from backend.companion.services.query_expansion import expand_query
from backend.companion.services.zhihu_snapshot import snapshot_path
from .errors import PipelineError

router = APIRouter()


@router.get("/api/evidence")
def reference_evidence(query: str = Query(default="旅行收纳包", min_length=1, max_length=120)):
    try:
        data = search_evidence(query.strip()).model_dump(mode="json")
    except (OSError, ValueError):
        raise PipelineError("REFERENCE_UNAVAILABLE", "本地参考资料缺失或损坏，请稍后重试；未执行实时采集。", 503)
    data["total_cards"] = len(data["cards"])
    if data["l2_notice"]:
        data["l2_notice"] = "该关键词的知乎快照缺失或未通过校验，中文侧资料暂缺。请更换关键词或补充经过核验的历史摘录。"
    data["cards"] = data["cards"][:30]
    data["expanded_queries"] = expand_query(query)
    data["provenance"] = {
        "repository": "https://github.com/SilverBullet-Yu/crosspilot",
        "revision": "dfbd9d60068181deb2c65da0d5f3e8e67f09c010",
        "mode": "snapshot",
        "note": "同伴仓库提供的历史资料；本项目未重新采集或独立核验。L2/L3 不参与消费者偏好判定。",
        "captured_at": None,
        "raw_payload_status": None,
    }
    for term in expand_query(query):
        path = snapshot_path(term)
        if path.is_file():
            try:
                snapshot = json.loads(path.read_text(encoding="utf-8"))
                data["provenance"].update(
                    captured_at=snapshot.get("captured_at"),
                    raw_payload_status=snapshot.get("raw_payload_ref", {}).get("status"),
                )
            except (OSError, ValueError):
                pass  # The snapshot loader already supplies the visible degradation notice.
            break
    data["decision"]["limitation"] = "当前只有 L2/L3 历史资料，不能支持或反对德国消费者偏好。"
    return data
