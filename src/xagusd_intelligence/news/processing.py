"""Deterministic news taxonomy, deduplication, and lexical sentiment."""

from __future__ import annotations

import re

from .finnhub import NewsRecord

TAXONOMY = {
    "federal_reserve": ("federal reserve", "fed", "fomc"),
    "monetary_policy": ("interest rate", "rate cut", "rate hike", "monetary policy"),
    "inflation": ("inflation", "cpi", "pce"),
    "employment": ("payroll", "jobs report", "unemployment", "nonfarm"),
    "us_dollar": ("dollar", "dxy"),
    "treasury_yields": ("treasury yield", "bond yield", "10-year yield"),
    "gold": ("gold", "xau"),
    "silver": ("silver", "xag"),
    "precious_metals": ("precious metal",),
    "industrial_demand": ("industrial demand", "solar panel", "electronics"),
    "china_manufacturing": ("china manufacturing", "pmi", "beijing"),
    "mining": ("mine", "mining", "miner"),
    "silver_supply": ("silver supply", "production"),
    "geopolitics": ("sanction", "war", "geopolit", "conflict"),
    "financial_stress": ("banking crisis", "liquidity", "credit stress"),
}
POSITIVE = {"rise", "rises", "higher", "surge", "gain", "gains", "strong", "boost"}
NEGATIVE = {"fall", "falls", "lower", "drop", "drops", "weak", "crisis", "loss"}


def classify(record: NewsRecord) -> tuple[str, ...]:
    text = (record.headline + " " + record.summary).lower()
    return tuple(name for name, terms in TAXONOMY.items() if any(term in text for term in terms)) or ("other",)


def sentiment_score(record: NewsRecord) -> float:
    tokens = re.findall(r"[a-z]+", (record.headline + " " + record.summary).lower())
    if not tokens:
        return 0.0
    return (sum(token in POSITIVE for token in tokens) - sum(token in NEGATIVE for token in tokens)) / len(tokens)


def deduplicate(records: list[NewsRecord]) -> list[NewsRecord]:
    seen: set[str] = set()
    unique = []
    for record in sorted(records, key=lambda value: value.published_at_utc):
        if record.content_hash not in seen:
            seen.add(record.content_hash)
            unique.append(record)
    return unique

