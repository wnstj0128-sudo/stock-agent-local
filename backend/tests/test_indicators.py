import pytest
import polars as pl
from app.analysis.indicators import add_indicators
from app.collectors.providers import MockMarketDataProvider


@pytest.mark.asyncio
async def test_moving_averages_volume_rsi_macd_atr_and_returns():
    raw = await MockMarketDataProvider().get_daily_candles("100000")
    result = add_indicators(raw).drop_nulls()
    assert result.height > 200
    for name in ["ma5", "ma20", "ma60", "ma120", "volume_ratio", "rsi14", "macd", "macd_signal", "macd_hist", "atr14", "bb_upper", "return_1", "return_3", "return_5", "return_20", "return_60", "return_120", "distance_high_252"]:
        assert name in result.columns
    assert result["ma5"][-1] == pytest.approx(raw["close"].tail(5).mean())
    assert 0 <= result["rsi14"][-1] <= 100
    assert result["atr14"][-1] > 0


def test_moving_average_cross_uses_prior_row():
    n = 150
    close = [100.0] * 140 + [90, 91, 92, 96, 101, 108, 115, 120, 125, 130]
    frame = pl.DataFrame({"symbol": ["X"]*n, "timestamp": pl.date_range(pl.date(2025,1,1), pl.date(2025,5,30), interval="1d", eager=True)[:n], "open": close, "high": [x+1 for x in close], "low": [x-1 for x in close], "close": close, "volume": [100]*n})
    result = add_indicators(frame)
    crosses = result.filter(pl.col("cross_up_ma5_ma20"))
    assert crosses.height >= 1
    idx = result["timestamp"].to_list().index(crosses["timestamp"][0])
    assert result["ma5"][idx-1] <= result["ma20"][idx-1]
    assert result["ma5"][idx] > result["ma20"][idx]


@pytest.mark.asyncio
async def test_mock_data_is_deterministic_and_complete():
    a = MockMarketDataProvider(); b = MockMarketDataProvider()
    assert len(await a.get_instruments("KR")) == 30
    assert len(await a.get_instruments("US")) == 30
    assert (await a.get_daily_candles("100000")).height >= 500
    assert (await a.get_daily_candles("100000"))["close"].to_list() == (await b.get_daily_candles("100000"))["close"].to_list()

