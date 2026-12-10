from datetime import datetime, timezone

from xagusd_intelligence.news.finnhub import NewsRecord
from xagusd_intelligence.news.processing import classify, deduplicate, sentiment_score


def news(headline, summary="Silver rises on strong industrial demand"):
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)
    return NewsRecord(headline, headline, summary, "source", "https://example.test", now, now)


def test_taxonomy_and_sentiment_are_deterministic():
    record = news("Silver rises as Federal Reserve signals rate cut")
    assert "silver" in classify(record)
    assert "federal_reserve" in classify(record)
    assert sentiment_score(record) > 0


def test_duplicate_headlines_are_not_independent_observations():
    first = news("Silver inventory falls")
    second = news("Silver inventory falls")
    assert len(deduplicate([second, first])) == 1


def test_empty_text_has_neutral_sentiment_and_other_taxonomy():
    record = news("", "")
    assert classify(record) == ("other",)
    assert sentiment_score(record) == 0

