import pytest

from xagusd_intelligence.journal.store import ForecastJournal, JournalError, REQUIRED_FIELDS


def record(identifier="f-1"):
    return {field: ("value" if field not in {"quantiles", "reference_price"} else ({"P10": 1, "P50": 2, "P90": 3} if field == "quantiles" else 2.0)) for field in REQUIRED_FIELDS} | {"forecast_id": identifier}


def test_journal_appends_and_retrieves_immutable_record(tmp_path):
    journal = ForecastJournal(tmp_path / "forecasts.jsonl")
    original = record()
    journal.append(original)
    assert journal.get("f-1") == original
    assert len(journal.all()) == 1


def test_duplicate_forecast_is_rejected_without_overwrite(tmp_path):
    journal = ForecastJournal(tmp_path / "forecasts.jsonl")
    journal.append(record())
    with pytest.raises(JournalError, match="already exists"):
        journal.append(record())
    assert len(journal.all()) == 1


def test_missing_provenance_is_rejected(tmp_path):
    journal = ForecastJournal(tmp_path / "forecasts.jsonl")
    incomplete = record()
    incomplete.pop("code_commit_sha")
    with pytest.raises(JournalError, match="missing fields"):
        journal.append(incomplete)

