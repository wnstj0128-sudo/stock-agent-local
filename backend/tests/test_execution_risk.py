import pytest
from app.execution.broker import DisabledLiveBroker, PaperBroker
from app.risk.engine import RiskEngine, RiskRejected


@pytest.mark.asyncio
async def test_position_average_realized_and_unrealized_math():
    broker=PaperBroker(100000,fee_rate=0,slippage=0)
    await broker.submit_order({"symbol":"A","side":"BUY","quantity":10,"price":100})
    await broker.submit_order({"symbol":"A","side":"BUY","quantity":10,"price":120})
    position=(await broker.get_positions(1))[0]
    assert position["quantity"] == 20 and position["average_price"] == 110
    await broker.submit_order({"symbol":"A","side":"SELL","quantity":5,"price":130})
    position=(await broker.get_positions(1))[0]
    assert position["realized_pnl"] == 100
    assert (140-position["average_price"])*position["quantity"] == 450


@pytest.mark.parametrize("context,reason", [({"duplicate":True},"DUPLICATE_ORDER"),({"quote_missing":True},"PRICE_DATA_MISSING"),({"quote_age_seconds":999},"STALE_MARKET_DATA"),({"model_version_mismatch":True},"MODEL_VERSION_MISMATCH"),({"order_weight":.2},"MAX_POSITION_WEIGHT")])
def test_risk_rejections(context,reason):
    with pytest.raises(RiskRejected,match=reason): RiskEngine().validate({"side":"BUY"},context)


@pytest.mark.asyncio
async def test_live_broker_always_rejects_orders():
    with pytest.raises(RuntimeError,match="LIVE_TRADING_DISABLED"): await DisabledLiveBroker().submit_order({})

