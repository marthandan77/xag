# P06 audit — Chronos-3 integration

## Result

Adapter and benchmark harness implemented and unit-tested. Live Chronos-3 inference is not operationally validated because the official package and model weights are not installed in this local environment.

## Evidence

- Official Chronos package loading is isolated and guarded.
- CPU is enforced; CUDA/GPU configurations are rejected.
- Quantile forecasts preserve P10/P50/P90 and horizon metadata.
- Invalid context and unavailable package/weights fail closed.
- Benchmark returns elapsed and per-forecast runtime without claiming quality.
- No text steering or generative-language input is used.

## Tests

`pytest -q` — 21 passed.

## Frozen-decision audit

Chronos-3 remains the primary model, pretrained weights remain untouched, inference is CPU-only, and no LLM steering or trading execution was added.

## Risks / next gate

The exact Chronos-3 package API and model-size names must be confirmed in the GitHub Actions environment. P07 should add horizon orchestration, aggregate high/low and excursion contracts, and provenance records without approximating aggregate distributions from median paths.

