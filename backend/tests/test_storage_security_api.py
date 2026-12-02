import logging
from pathlib import Path
import pytest
from app.collectors.providers import MockMarketDataProvider, save_candles
from app.core.logging import SecretFilter


@pytest.mark.asyncio
async def test_parquet_save_and_read(tmp_path: Path):
    frame=await MockMarketDataProvider(periods=40).get_daily_candles("100000")
    paths=save_candles(frame,tmp_path)
    assert paths and all(p.exists() for p in paths)
    import polars as pl
    loaded=pl.concat([pl.read_parquet(p) for p in paths])
    assert loaded.height == 40 and loaded["source"].unique().to_list() == ["mock"]


def test_sensitive_values_are_redacted():
    record=logging.LogRecord("x",20,"",0,"Authorization: Bearer-secret client_secret=topsecret access_token=abc",(),None)
    SecretFilter().filter(record)
    text=record.getMessage()
    assert "topsecret" not in text and "Bearer-secret" not in text and "abc" not in text
    assert text.count("[REDACTED]") == 3


def test_strategy_crud_and_clone(client):
    body={"name":"돌파 전략","conditions":[{"field":"volume_ratio","operator":"gte","value":1.5}]}
    created=client.post("/api/v1/strategies",json=body); assert created.status_code==201
    sid=created.json()["id"]
    assert client.get(f"/api/v1/strategies/{sid}").status_code==200
    body["name"]="수정 전략"; assert client.put(f"/api/v1/strategies/{sid}",json=body).json()["name"]=="수정 전략"
    assert client.post(f"/api/v1/strategies/{sid}/clone").status_code==201
    assert len(client.get("/api/v1/strategies").json())==2
    assert client.delete(f"/api/v1/strategies/{sid}").status_code==204


def test_backtest_result_is_persisted(client):
    response=client.post("/api/v1/backtests",json={"conditions":[{"field":"cross_up_ma5_ma20","operator":"eq","value":True}],"max_holding_days":5})
    assert response.status_code==201, response.text
    run=response.json(); assert run["status"]=="COMPLETED" and "equity_curve" in run["result"]
    assert client.get(f"/api/v1/backtests/{run['id']}").status_code==200


def test_duplicate_paper_order_is_rejected(client):
    account=client.post("/api/v1/paper/accounts",json={"initial_cash":1000000}).json()
    body={"account_id":account["id"],"symbol":"100000","side":"BUY","quantity":1,"price":1000,"client_order_id":"same-id"}
    assert client.post("/api/v1/paper/orders",json=body).status_code==201
    rejected=client.post("/api/v1/paper/orders",json=body)
    assert rejected.status_code==422 and rejected.json()["detail"]=="DUPLICATE_ORDER"

