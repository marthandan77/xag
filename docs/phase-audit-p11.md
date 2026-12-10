# P11 audit — LightGBM residual learning

## Result

Residual targets, chronological splitting, minimum-sample enforcement, and challenger validation are implemented and tested. Live LightGBM training remains pending until the production dependency is installed.

## Evidence

- Residual target is `actual - baseline`, preserving the baseline independently.
- Samples are sorted chronologically before splitting; no random shuffle is used.
- Training is blocked below the configured minimum sample count.
- Challenger performance is compared against baseline residual MAE on held-out later observations.
- Missing LightGBM dependency fails explicitly.

## Tests

`pytest -q` — 36 passed.

## Frozen-decision audit

LightGBM remains a downstream residual challenger; Chronos-3 weights are not modified or hidden. No immature-outcome gate is bypassed by this module, and no trading execution was added.

## Risks / next gate

Production training still needs snapshot IDs, artifact hashes, purging/embargo for overlapping horizons, and promotion/rollback governance. P12 should add River-style bounded online updates gated by matured outcomes.

