from dataclasses import dataclass, asdict
from typing import Any


@dataclass
class RiskLimits:
    max_position_weight: float = 0.05
    max_invested_weight: float = 0.30
    max_positions: int = 5
    max_new_orders_daily: int = 3
    max_daily_loss: float = 0.01
    max_sector_weight: float = 0.15
    max_quote_age_seconds: int = 300


class RiskRejected(Exception): pass


class RiskEngine:
    def __init__(self, limits: RiskLimits | None = None): self.limits = limits or RiskLimits()
    def validate(self, order: dict[str, Any], context: dict[str, Any]) -> None:
        checks = [
            (context.get("duplicate", False), "DUPLICATE_ORDER"),
            (context.get("quote_missing", False), "PRICE_DATA_MISSING"),
            (context.get("quote_age_seconds", 0) > self.limits.max_quote_age_seconds, "STALE_MARKET_DATA"),
            (context.get("model_version_mismatch", False), "MODEL_VERSION_MISMATCH"),
            (context.get("new_orders_today", 0) >= self.limits.max_new_orders_daily, "DAILY_ORDER_LIMIT"),
            (context.get("daily_loss_ratio", 0) <= -self.limits.max_daily_loss, "DAILY_LOSS_LIMIT"),
            (context.get("position_count", 0) >= self.limits.max_positions and order.get("side") == "BUY", "MAX_POSITIONS"),
            (context.get("order_weight", 0) > self.limits.max_position_weight, "MAX_POSITION_WEIGHT"),
            (context.get("invested_weight", 0) + context.get("order_weight", 0) > self.limits.max_invested_weight, "MAX_INVESTED_WEIGHT"),
            (context.get("sector_weight", 0) + context.get("order_weight", 0) > self.limits.max_sector_weight, "MAX_SECTOR_WEIGHT"),
        ]
        for rejected, reason in checks:
            if rejected: raise RiskRejected(reason)
    def as_dict(self): return asdict(self.limits)

