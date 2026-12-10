import json
from pathlib import Path


ROOT = Path(__file__).parents[2]


def test_dashboard_seed_json_is_valid_and_secret_free():
    dashboard = json.loads((ROOT / "frontend/data/dashboard.json").read_text())
    assert {"summary", "forecast", "journal", "performance", "learning"} <= dashboard.keys()
    assert "apikey" not in json.dumps(dashboard).lower()
    assert "token" not in json.dumps(dashboard).lower()


def test_required_workflows_and_secret_names_exist():
    workflow_dir = ROOT / ".github/workflows"
    for name in ("forecast_scan.yml", "outcome_reconciliation.yml", "continuous_learning.yml", "integrity_check.yml", "pages.yml"):
        content = (workflow_dir / name).read_text()
        assert "runs-on: ubuntu-latest" in content
    forecast = (workflow_dir / "forecast_scan.yml").read_text()
    assert "ALPACA_API_KEY" in forecast and "ALPACA_SECRET_KEY" in forecast and "FINNHUB_API_KEY" in forecast


def test_no_trading_or_llm_dependencies_in_project_source():
    source = "\n".join(path.read_text(errors="ignore") for path in (ROOT / "src").rglob("*.py"))
    assert "broker" not in source.lower()
    assert "openai" not in source.lower()

