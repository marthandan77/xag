"""Evidence-based champion/challenger registry."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ModelArtifact:
    model_id: str
    model_type: str
    version: str
    artifact_hash: str
    validation_samples: int
    validation_mae: float
    created_at_utc: str


@dataclass(frozen=True, slots=True)
class GovernanceDecision:
    model_id: str
    decision: str
    reason: str
    prior_champion: str | None


def artifact_hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


class ModelRegistry:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def _state(self) -> dict:
        if not self.path.exists():
            return {"artifacts": [], "champion": None, "decisions": []}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _save(self, state: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def register(self, artifact: ModelArtifact) -> None:
        state = self._state()
        if any(item["model_id"] == artifact.model_id for item in state["artifacts"]):
            raise ValueError("model_id already registered")
        state["artifacts"].append(asdict(artifact))
        self._save(state)

    def promote(self, model_id: str, minimum_improvement: float = 0.0) -> GovernanceDecision:
        state = self._state()
        candidate = next((item for item in state["artifacts"] if item["model_id"] == model_id), None)
        if candidate is None:
            raise KeyError(model_id)
        champion_id = state.get("champion")
        champion = next((item for item in state["artifacts"] if item["model_id"] == champion_id), None)
        if champion and candidate["validation_mae"] > champion["validation_mae"] - minimum_improvement:
            decision = GovernanceDecision(model_id, "REJECTED", "candidate did not meet validation improvement gate", champion_id)
        else:
            state["champion"] = model_id
            decision = GovernanceDecision(model_id, "PROMOTED", "candidate passed validation improvement gate", champion_id)
        state["decisions"].append(asdict(decision))
        self._save(state)
        return decision

    def rollback(self, model_id: str) -> GovernanceDecision:
        state = self._state()
        if not any(item["model_id"] == model_id for item in state["artifacts"]):
            raise KeyError(model_id)
        prior = state.get("champion")
        state["champion"] = model_id
        decision = GovernanceDecision(model_id, "ROLLBACK", "manual or deterioration-triggered rollback", prior)
        state["decisions"].append(asdict(decision))
        self._save(state)
        return decision

    def champion(self) -> str | None:
        return self._state().get("champion")

