"""Adapt Amazon judgments to the companion's shared L1-only decision pipeline."""
from dataclasses import asdict, dataclass
from pydantic import BaseModel
from backend.companion.domain.evidence import EvidenceLevel, Stance, decide


class DecisionTrace(BaseModel):
    state: str
    gate_status: str
    support_interval: dict | None
    oppose_interval: dict | None
    n_total: int
    n_l1: int
    n_polarized: int
    n_insufficient: int
    dedup_clusters: int
    dedup_duplicated: int
    dedup_by_card: list[dict | None]
    power_note: str
    limitation: str = "区间仅描述这批非随机样本的立场比例，不能消除选样偏差或证明目标市场整体偏好。"


@dataclass
class Signal:
    excerpt: str
    stance: Stance
    level: EvidenceLevel = EvidenceLevel.L1


def review_decision(evidence):
    stances = {"SUPPORT": Stance.SUPPORT, "OPPOSE": Stance.OPPOSE}
    signals = [Signal(e.review.text, stances.get(e.judgment.stance.value, Stance.INSUFFICIENT)) for e in evidence]
    return DecisionTrace.model_validate(asdict(decide(signals)))
