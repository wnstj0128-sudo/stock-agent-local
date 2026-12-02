from abc import ABC, abstractmethod
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl


class MarketDataProvider(ABC):
    @abstractmethod
    async def get_instruments(self, market: str | None = None) -> list[dict[str, Any]]: ...
    @abstractmethod
    async def get_daily_candles(self, symbol: str, start: date | None = None, end: date | None = None) -> pl.DataFrame: ...
    @abstractmethod
    async def get_intraday_candles(self, symbol: str, timeframe: str = "1m") -> pl.DataFrame: ...
    @abstractmethod
    async def get_quotes(self, symbols: list[str]) -> list[dict[str, Any]]: ...
    @abstractmethod
    async def get_market_calendar(self, market: str, start: date, end: date) -> list[date]: ...
    @abstractmethod
    async def get_exchange_rate(self, base: str, quote: str) -> float: ...


class MockMarketDataProvider(MarketDataProvider):
    """Deterministic provider with trend, decline, range, breakouts and volume spikes."""

    def __init__(self, seed: int = 20260720, periods: int = 520):
        self.seed, self.periods = seed, periods
        self.instruments = self._instruments()

    def _instruments(self) -> list[dict[str, Any]]:
        rows = []
        for market, exchange, currency, prefix in [("KR", "KRX", "KRW", "KR"), ("US", "NASDAQ", "USD", "US")]:
            for i in range(30):
                symbol = f"{100000 + i:06d}" if market == "KR" else f"LAB{i+1:02d}"
                rows.append({"market": market, "exchange": exchange, "symbol": symbol, "name": f"{prefix} Lab {i+1:02d}", "instrument_type": "STOCK", "sector": ["Technology", "Finance", "Industrial", "Health", "Consumer"][i % 5], "market_cap": float((i + 1) * 1_000_000_000), "currency": currency})
        return rows

    async def get_instruments(self, market: str | None = None) -> list[dict[str, Any]]:
        return [r for r in self.instruments if not market or r["market"] == market]

    async def get_daily_candles(self, symbol: str, start: date | None = None, end: date | None = None) -> pl.DataFrame:
        item = next(r for r in self.instruments if r["symbol"] == symbol)
        idx = self.instruments.index(item)
        rng = np.random.default_rng(self.seed + idx)
        dates = np.busday_offset(np.datetime64("2026-07-20"), np.arange(-self.periods + 1, 1), roll="backward").astype("datetime64[D]")
        regime = idx % 4
        drift = [0.0010, -0.0006, 0.0, 0.00025][regime]
        returns = drift + rng.normal(0, 0.012 + (idx % 3) * 0.002, self.periods)
        if idx % 10 == 0:
            returns[-18:-12] -= 0.018
            returns[-11:-5] += 0.027
        close = (40 + idx * 1.7) * np.exp(np.cumsum(returns))
        open_ = np.r_[close[0], close[:-1]] * (1 + rng.normal(0, 0.003, self.periods))
        high = np.maximum(open_, close) * (1 + rng.uniform(0.001, 0.018, self.periods))
        low = np.minimum(open_, close) * (1 - rng.uniform(0.001, 0.018, self.periods))
        volume = rng.integers(100_000, 1_200_000, self.periods).astype(float)
        volume[-8 if idx % 3 == 0 else -1] *= 4.5
        scale = 1000 if item["market"] == "KR" else 1
        frame = pl.DataFrame({"market": item["market"], "exchange": item["exchange"], "symbol": symbol, "name": item["name"], "instrument_type": item["instrument_type"], "sector": item["sector"], "market_cap": item["market_cap"], "timestamp": dates, "open": open_ * scale, "high": high * scale, "low": low * scale, "close": close * scale, "adjusted_close": close * scale, "volume": volume, "trading_value": volume * close * scale, "currency": item["currency"], "source": "mock", "ingested_at": datetime.now(timezone.utc)})
        if start: frame = frame.filter(pl.col("timestamp") >= start)
        if end: frame = frame.filter(pl.col("timestamp") <= end)
        return frame

    async def get_intraday_candles(self, symbol: str, timeframe: str = "1m") -> pl.DataFrame:
        return (await self.get_daily_candles(symbol)).tail(1).with_columns(pl.lit(timeframe).alias("timeframe"))

    async def get_quotes(self, symbols: list[str]) -> list[dict[str, Any]]:
        return [{"symbol": s, "price": float((await self.get_daily_candles(s))["close"][-1]), "source": "mock"} for s in symbols]

    async def get_market_calendar(self, market: str, start: date, end: date) -> list[date]:
        days, current = [], start
        while current <= end:
            if current.weekday() < 5: days.append(current)
            current += timedelta(days=1)
        return days

    async def get_exchange_rate(self, base: str, quote: str) -> float:
        return 1380.0 if (base, quote) == ("USD", "KRW") else 1.0


class TossMarketDataProvider(MarketDataProvider):
    """Safe placeholder. Official Toss Securities Open API specs must be mapped before use."""
    def _todo(self):
        raise NotImplementedError("TOSS_API_SPEC_REQUIRED: configure only documented OAuth, endpoints and schemas")
    async def get_instruments(self, market=None): self._todo()
    async def get_daily_candles(self, symbol, start=None, end=None): self._todo()
    async def get_intraday_candles(self, symbol, timeframe="1m"): self._todo()
    async def get_quotes(self, symbols): self._todo()
    async def get_market_calendar(self, market, start, end): self._todo()
    async def get_exchange_rate(self, base, quote): self._todo()


def save_candles(frame: pl.DataFrame, root: Path) -> list[Path]:
    paths = []
    for key, part in frame.with_columns(pl.col("timestamp").dt.year().alias("year"), pl.col("timestamp").dt.month().alias("month")).partition_by(["market", "year", "month"], as_dict=True).items():
        market, year, month = (v[0] if isinstance(v, tuple) else v for v in key)
        directory = root / "raw" / "candles" / f"market={market}" / "timeframe=1d" / f"year={year}" / f"month={int(month):02d}"
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{part['symbol'][0]}.parquet"
        part.drop(["year", "month"]).write_parquet(path)
        paths.append(path)
    return paths
