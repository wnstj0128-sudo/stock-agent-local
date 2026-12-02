from dataclasses import dataclass
from typing import Any

import polars as pl

from app.analysis.indicators import add_indicators
from app.execution.broker import Broker
from app.prediction.interfaces import Predictor
from app.risk.engine import RiskEngine
from app.strategies.engine import run_screen


@dataclass
class MarketDataAgent:
    provider: Any
    async def daily(self, symbol: str) -> pl.DataFrame:
        return await self.provider.get_daily_candles(symbol)


class FeatureAgent:
    def build(self, candles: pl.DataFrame) -> pl.DataFrame:
        return add_indicators(candles)


class ScreenerAgent:
    def run(self, features: pl.DataFrame, conditions: list[dict[str, Any]]) -> pl.DataFrame:
        return run_screen(features, conditions)


@dataclass
class PredictionAgent:
    predictor: Predictor
    def predict(self, row: dict[str, Any], horizon: int) -> dict[str, Any]:
        return self.predictor.predict(row, horizon)


class StrategyAgent(ScreenerAgent):
    pass


class PortfolioAgent:
    def snapshot(self, cash: float, positions: list[dict[str, Any]]) -> dict[str, Any]:
        market_value = sum(float(p.get("market_value", 0)) for p in positions)
        return {"cash": cash, "market_value": market_value, "equity": cash + market_value}


@dataclass
class RiskAgent:
    engine: RiskEngine
    def approve(self, order: dict[str, Any], context: dict[str, Any]) -> bool:
        self.engine.validate(order, context)
        return True


@dataclass
class ExecutionAgent:
    broker: Broker
    async def execute(self, approved: bool, order: dict[str, Any]):
        if not approved:
            raise RuntimeError("RISK_APPROVAL_REQUIRED")
        return await self.broker.submit_order(order)


class MonitorAgent:
    def status(self, **components: str) -> dict[str, str]:
        return components


# PredictionAgent intentionally has no Broker or ExecutionAgent dependency.
