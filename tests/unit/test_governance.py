from xagusd_intelligence.governance.registry import ModelArtifact, ModelRegistry, artifact_hash


def artifact(identifier, mae):
    return ModelArtifact(identifier, "residual", identifier, artifact_hash(identifier.encode()), 100, mae, "2026-12-10T00:00:00Z")


def test_promotion_requires_measured_improvement_and_supports_rollback(tmp_path):
    registry = ModelRegistry(tmp_path / "registry.json")
    registry.register(artifact("baseline", 2.0))
    assert registry.promote("baseline").decision == "PROMOTED"
    registry.register(artifact("candidate-bad", 2.1))
    assert registry.promote("candidate-bad").decision == "REJECTED"
    registry.register(artifact("candidate-good", 1.0))
    assert registry.promote("candidate-good").decision == "PROMOTED"
    assert registry.rollback("baseline").decision == "ROLLBACK"
    assert registry.champion() == "baseline"


def test_artifact_hash_is_deterministic():
    assert artifact_hash(b"abc") == artifact_hash(b"abc")

