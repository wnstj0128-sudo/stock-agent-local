from dataclasses import dataclass
from typing import Any
import math
import polars as pl


@dataclass
class BacktestConfig:
    initial_capital: float = 100_000_000
    max_position_weight: float = 0.05
    max_positions: int = 5
    max_holding_days: int = 20
    fee_rate: float = 0.00015
    tax_rate: float = 0.0018
    slippage_rate: float = 0.001
    stop_loss: float = -0.08
    take_profit: float = 0.15


def run_backtest(df: pl.DataFrame, config: BacktestConfig | None = None) -> dict[str, Any]:
    """Signals are lagged one row; fills always use next trading day's open."""
    cfg = config or BacktestConfig()
    cash, positions, trades = cfg.initial_capital, {}, []
    rows = df.sort(["timestamp", "symbol"]).to_dicts()
    dates = sorted({r["timestamp"] for r in rows})
    by_date = {d: [r for r in rows if r["timestamp"] == d] for d in dates}
    equity_curve = []
    for day_index, day in enumerate(dates):
        current = {r["symbol"]: r for r in by_date[day]}
        for symbol in list(positions):
            p, row = positions[symbol], current.get(symbol)
            if not row: continue
            ret = row["open"] / p["entry_price"] - 1
            held = day_index - p["entry_index"]
            if held >= cfg.max_holding_days or ret <= cfg.stop_loss or ret >= cfg.take_profit:
                price = row["open"] * (1 - cfg.slippage_rate)
                gross = price * p["quantity"]
                cost = gross * (cfg.fee_rate + cfg.tax_rate)
                cash += gross - cost
                trades.append({**p, "entry_date": str(p["entry_date"]), "exit_date": str(day), "exit_price": price, "pnl": gross - cost - p["invested"], "holding_days": held})
                del positions[symbol]
        if day_index:
            previous = {r["symbol"]: r for r in by_date[dates[day_index - 1]]}
            candidates = [s for s, r in previous.items() if bool(r.get("signal", False)) and s in current and s not in positions]
            for symbol in candidates[: max(0, cfg.max_positions - len(positions))]:
                price = current[symbol]["open"] * (1 + cfg.slippage_rate)
                budget = min(cash, cfg.initial_capital * cfg.max_position_weight)
                qty = math.floor(budget / (price * (1 + cfg.fee_rate)))
                if qty <= 0: continue
                invested = qty * price * (1 + cfg.fee_rate)
                cash -= invested
                positions[symbol] = {"symbol": symbol, "entry_date": str(day), "entry_price": price, "entry_index": day_index, "quantity": qty, "invested": invested}
        equity = cash + sum(p["quantity"] * current.get(s, {"close": p["entry_price"]})["close"] for s, p in positions.items())
        equity_curve.append({"date": str(day), "equity": equity})
    final = equity_curve[-1]["equity"] if equity_curve else cfg.initial_capital
    returns = [t["pnl"] for t in trades]
    peaks, peak, mdd = [], 0.0, 0.0
    for p in equity_curve:
        peak = max(peak, p["equity"]); peaks.append(peak); mdd = min(mdd, p["equity"] / peak - 1 if peak else 0)
    total_return = final / cfg.initial_capital - 1
    years = max(len(dates) / 252, 1 / 252)
    wins = [x for x in returns if x > 0]; losses = [x for x in returns if x < 0]
    monthly: dict[str, list[float]] = {}
    for point in equity_curve:
        monthly.setdefault(point["date"][:7], []).append(point["equity"])
    monthly_returns = [{"month": month, "return": values[-1] / values[0] - 1 if values[0] else 0} for month, values in monthly.items()]
    symbol_map: dict[str, list[dict[str, Any]]] = {}
    for trade in trades: symbol_map.setdefault(trade["symbol"], []).append(trade)
    symbol_results = [{"symbol": symbol, "pnl": sum(t["pnl"] for t in items), "trades": len(items), "win_rate": sum(t["pnl"] > 0 for t in items) / len(items)} for symbol, items in symbol_map.items()]
    benchmark_rows = df.sort("timestamp").group_by("symbol").agg(pl.col("close").first().alias("first"), pl.col("close").last().alias("last"))
    benchmark_return = float((benchmark_rows["last"] / benchmark_rows["first"] - 1).mean()) if benchmark_rows.height else 0.0
    return {"total_return": total_return, "annualized_return": (1 + total_return) ** (1 / years) - 1 if total_return > -1 else -1, "benchmark_return": benchmark_return, "excess_return": total_return - benchmark_return, "max_drawdown": mdd, "win_rate": len(wins) / len(returns) if returns else 0, "profit_loss_ratio": (sum(wins) / len(wins)) / abs(sum(losses) / len(losses)) if wins and losses else 0, "average_holding_days": sum(t["holding_days"] for t in trades) / len(trades) if trades else 0, "trade_count": len(trades), "turnover": sum(t["invested"] for t in trades) / cfg.initial_capital, "monthly_returns": monthly_returns, "symbol_results": symbol_results, "trades": trades, "equity_curve": equity_curve}
