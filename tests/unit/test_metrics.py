from xagusd_intelligence.evaluation.metrics import evaluate


def test_metrics_score_only_mature_pairs():
    metrics = evaluate([10, 20, 999], [11, 19, float("nan")])
    assert metrics.sample_count == 2
    assert metrics.mae == 1
    assert metrics.bias == 0


def test_quantile_metrics_and_directional_accuracy():
    metrics = evaluate([11, 19], [12, 18], {"P10": [10, 17], "P50": [11, 19], "P90": [13, 21]}, [12, 18], [10, 20])
    assert metrics.interval_coverage == 1
    assert metrics.interval_width == 3.5
    assert metrics.directional_accuracy == 1
    assert set(metrics.pinball_loss) == {"P10", "P50", "P90"}


def test_empty_or_pending_dataset_returns_no_score():
    metrics = evaluate([], [])
    assert metrics.sample_count == 0
    assert metrics.mae is None

