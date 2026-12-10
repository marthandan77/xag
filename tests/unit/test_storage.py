from datetime import datetime, timezone

import pyarrow.parquet as pq

from xagusd_intelligence.contracts import MarketBar
from xagusd_intelligence.storage.parquet import write_market_bars


def test_market_bars_are_written_atomically_as_parquet(tmp_path):
    now = datetime(2026, 12, 10, 8, tzinfo=timezone.utc)
    bar = MarketBar(now, "XAGUSD", "M15", 30, 31, 29, 30.5, "twelve_data", "XAG/USD", "2026-12-10 08:00:00", now)
    destination = tmp_path / "processed" / "bars.parquet"
    write_market_bars(destination, [bar])
    table = pq.read_table(destination)
    assert table.num_rows == 1
    assert table.column("provider_symbol")[0].as_py() == "XAG/USD"

