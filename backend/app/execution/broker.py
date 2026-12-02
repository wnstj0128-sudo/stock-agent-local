from abc import ABC, abstractmethod
from typing import Any


class Broker(ABC):
    @abstractmethod
    async def get_account(self, account_id: int): ...
    @abstractmethod
    async def submit_order(self, order: dict[str, Any]): ...
    @abstractmethod
    async def cancel_order(self, order_id: int): ...
    @abstractmethod
    async def get_orders(self, account_id: int): ...
    @abstractmethod
    async def get_positions(self, account_id: int): ...


class DisabledLiveBroker(Broker):
    async def submit_order(self, order): raise RuntimeError("LIVE_TRADING_DISABLED")
    async def cancel_order(self, order_id): raise RuntimeError("LIVE_TRADING_DISABLED")
    async def get_account(self, account_id): raise RuntimeError("LIVE_TRADING_DISABLED")
    async def get_orders(self, account_id): raise RuntimeError("LIVE_TRADING_DISABLED")
    async def get_positions(self, account_id): raise RuntimeError("LIVE_TRADING_DISABLED")


class PaperBroker(Broker):
    """In-memory fill math used by the service and unit tests; persisted API lives in routes."""
    def __init__(self, cash: float = 100_000_000, fee_rate: float = 0.00015, slippage: float = 0.001):
        self.cash, self.fee_rate, self.slippage, self.orders, self.positions = cash, fee_rate, slippage, [], {}
    async def get_account(self, account_id): return {"id": account_id, "cash": self.cash}
    async def submit_order(self, order):
        side, qty, raw = order["side"], int(order["quantity"]), float(order["price"])
        price = raw * (1 + self.slippage if side == "BUY" else 1 - self.slippage)
        fee = price * qty * self.fee_rate; symbol = order["symbol"]
        p = self.positions.get(symbol, {"quantity": 0, "average_price": 0.0, "realized_pnl": 0.0})
        if side == "BUY":
            cost = price * qty + fee
            if cost > self.cash: raise ValueError("INSUFFICIENT_CASH")
            total = p["average_price"] * p["quantity"] + price * qty
            p["quantity"] += qty; p["average_price"] = total / p["quantity"]; self.cash -= cost
        else:
            if qty > p["quantity"]: raise ValueError("INSUFFICIENT_POSITION")
            proceeds = price * qty - fee; self.cash += proceeds; p["realized_pnl"] += (price - p["average_price"]) * qty - fee; p["quantity"] -= qty
        self.positions[symbol] = p
        filled = {**order, "id": len(self.orders) + 1, "status": "FILLED", "fill_price": price, "fee": fee}
        self.orders.append(filled); return filled
    async def cancel_order(self, order_id): return {"id": order_id, "status": "CANCELLED"}
    async def get_orders(self, account_id): return self.orders
    async def get_positions(self, account_id): return [{"symbol": s, **p} for s, p in self.positions.items()]

