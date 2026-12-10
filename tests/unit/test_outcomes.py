from datetime import datetime, timedelta, timezone

from xagusd_intelligence.outcomes.reconcile import calculate_outcome, is_matured
from xagusd_intelligence.outcomes.revisions import OutcomeRevisionStore


UTC = timezone.utc
NOW = datetime(2026, 12, 10, 8, tzinfo=UTC)


def test_maturity_uses_m15_bar_count():
    assert not is_matured(NOW, NOW + timedelta(minutes=59), "1h")
    assert is_matured(NOW, NOW + timedelta(hours=1), "1h")


def test_matured_outcome_calculates_excursions():
    outcome = calculate_outcome(30.0, [{"high": 31, "low": 29, "close": 30.5}, {"high": 32, "low": 28.5, "close": 31}], NOW, True)
    assert outcome.actual_high == 32
    assert outcome.actual_low == 28.5
    assert outcome.upward_excursion == 2
    assert outcome.downward_excursion == 1.5


def test_pending_and_invalid_outcomes_never_enter_training_as_matured():
    assert calculate_outcome(30, [], NOW, False).status.value == "PENDING"
    assert calculate_outcome(30, [], NOW, True).status.value == "PENDING_DATA"
    assert calculate_outcome(30, [{"high": 1}], NOW, True).status.value == "INVALID_DATA"


def test_revisions_are_append_only(tmp_path):
    store = OutcomeRevisionStore(tmp_path / "outcomes.jsonl")
    outcome = calculate_outcome(30, [{"high": 31, "low": 29, "close": 30}], NOW, True)
    store.append("f-1", outcome)
    store.append("f-1", calculate_outcome(30, [{"high": 32, "low": 28, "close": 31}], NOW, True))
    records = store.all()
    assert [record["revision"] for record in records] == [0, 1]
    assert records[0]["actual_high"] == 31

