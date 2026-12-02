from datetime import date
import polars as pl
import pytest
from app.backtesting.engine import BacktestConfig, run_backtest
from app.strategies.engine import run_screen


def test_screener_and_conditions_are_and_combined():
    frame = pl.DataFrame({"symbol":["A","B","C"],"rsi14":[50,80,60],"volume_ratio":[2.0,2.0,1.0]})
    result = run_screen(frame,[{"field":"rsi14","operator":"between","value":[45,75]},{"field":"volume_ratio","operator":"gte","value":1.5}])
    assert result["symbol"].to_list() == ["A"]


def _frame():
    return pl.DataFrame({"symbol":["A"]*4,"timestamp":[date(2026,1,d) for d in range(2,6)],"open":[100.,110.,120.,130.],"close":[101.,111.,121.,131.],"signal":[True,False,False,False]})


def test_no_future_leakage_and_next_open_fill():
    result=run_backtest(_frame(),BacktestConfig(max_holding_days=1,max_position_weight=.5,fee_rate=0,tax_rate=0,slippage_rate=0))
    assert result["trade_count"] == 1
    assert result["trades"][0]["entry_date"] == "2026-01-03"
    assert result["trades"][0]["entry_price"] == 110
    assert result["trades"][0]["exit_price"] == 120


def test_fee_tax_and_slippage_reduce_pnl():
    clean=run_backtest(_frame(),BacktestConfig(max_holding_days=1,max_position_weight=.5,fee_rate=0,tax_rate=0,slippage_rate=0))
    costed=run_backtest(_frame(),BacktestConfig(max_holding_days=1,max_position_weight=.5,fee_rate=.001,tax_rate=.002,slippage_rate=.01))
    assert costed["total_return"] < clean["total_return"]
