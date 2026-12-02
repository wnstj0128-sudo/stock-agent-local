from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import polars as pl
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analysis.indicators import add_indicators
from app.backtesting.engine import BacktestConfig, run_backtest
from app.collectors.providers import MockMarketDataProvider, save_candles
from app.core.config import get_settings
from app.execution.broker import PaperBroker
from app.infrastructure.db import AuditEvent, BacktestRun, DataJob, Instrument, ModelVersion, PaperAccount, PaperOrder, Position, RiskLimit, Strategy, get_db
from app.prediction.mock_predictor import MockPredictor
from app.risk.engine import RiskEngine, RiskLimits, RiskRejected
from app.strategies.engine import describe_conditions, run_screen

router = APIRouter()
provider = MockMarketDataProvider()
risk_engine = RiskEngine()
paper_brokers: dict[int, PaperBroker] = {}


class StrategyIn(BaseModel):
    name: str
    description: str = ""
    conditions: list[dict[str, Any]] = Field(default_factory=list)
    condition_group: str = "AND"
    enabled: bool = True


class ScreenIn(BaseModel):
    conditions: list[dict[str, Any]] = Field(default_factory=list)
    latest_only: bool = True
    limit: int = 100


class BacktestIn(BaseModel):
    conditions: list[dict[str, Any]] = Field(default_factory=lambda: [{"field": "cross_up_ma5_ma20", "operator": "eq", "value": True}])
    initial_capital: float = 100_000_000
    max_position_weight: float = 0.05
    max_positions: int = 5
    max_holding_days: int = 20
    fee_rate: float = 0.00015
    tax_rate: float = 0.0018
    slippage_rate: float = 0.001
    stop_loss: float = -0.08
    take_profit: float = 0.15


class AccountIn(BaseModel):
    name: str = "Paper Account"
    initial_cash: float = 100_000_000


class OrderIn(BaseModel):
    account_id: int
    symbol: str
    side: str
    quantity: int = Field(gt=0)
    price: float = Field(gt=0)
    client_order_id: str | None = None
    model_version: str = "mock-v1"
    sector: str = "General"


def _serialize(model):
    return {c.name: getattr(model, c.name) for c in model.__table__.columns}


async def _ensure_frame(request: Request, db: Session) -> pl.DataFrame:
    if getattr(request.app.state, "feature_frame", None) is None:
        frames = []
        instruments = await provider.get_instruments()
        for item in instruments:
            frames.append(await provider.get_daily_candles(item["symbol"]))
            if not db.scalar(select(Instrument).where(Instrument.symbol == item["symbol"])):
                db.add(Instrument(**item))
        db.commit()
        request.app.state.feature_frame = add_indicators(pl.concat(frames))
    return request.app.state.feature_frame


@router.get("/health")
def health(): return {"status": "ok", "service": "stock_agent_local", "live_trading": False}


@router.get("/system/status")
def system_status(db: Session = Depends(get_db)):
    settings = get_settings()
    return {"app": settings.app_name, "provider": settings.market_data_provider, "database": "connected", "instrument_count": len(db.scalars(select(Instrument)).all()), "api_binding": f"{settings.api_host}:{settings.api_port}", "live_trading": False, "paper_trading": settings.enable_paper_trading}


@router.get("/instruments")
def instruments(market: str | None = None, db: Session = Depends(get_db)):
    query = select(Instrument)
    if market: query = query.where(Instrument.market == market)
    return [_serialize(x) for x in db.scalars(query).all()]


@router.get("/market-data/status")
def market_status(request: Request):
    frame = getattr(request.app.state, "feature_frame", None)
    root = Path(get_settings().parquet_data_dir)
    return {"provider": get_settings().market_data_provider, "loaded_rows": 0 if frame is None else frame.height, "parquet_files": len(list(root.glob("raw/candles/**/*.parquet"))), "last_collection": getattr(request.app.state, "last_collection", None)}


@router.post("/market-data/seed")
@router.post("/market-data/collect")
async def seed_data(request: Request, db: Session = Depends(get_db)):
    frame = await _ensure_frame(request, db)
    raw_columns = ["market", "exchange", "symbol", "timestamp", "open", "high", "low", "close", "adjusted_close", "volume", "trading_value", "currency", "source", "ingested_at"]
    paths = save_candles(frame.select(raw_columns), Path(get_settings().parquet_data_dir))
    processed = Path(get_settings().parquet_data_dir) / "features" / "technical_features.parquet"
    processed.parent.mkdir(parents=True, exist_ok=True); frame.write_parquet(processed)
    now = datetime.now(timezone.utc).isoformat(); request.app.state.last_collection = now
    db.add(DataJob(status="SUCCEEDED", payload={"type": "mock_seed", "rows": frame.height, "files": len(paths), "finished_at": now})); db.commit()
    return {"status": "SUCCEEDED", "instruments": frame["symbol"].n_unique(), "rows": frame.height, "files": len(paths)}


@router.post("/screener/run")
async def screener(body: ScreenIn, request: Request, db: Session = Depends(get_db)):
    frame = await _ensure_frame(request, db)
    if body.latest_only: frame = frame.sort("timestamp").group_by("symbol").tail(1)
    try: result = run_screen(frame, body.conditions).head(body.limit)
    except ValueError as exc: raise HTTPException(422, str(exc)) from exc
    return {"summary": describe_conditions(body.conditions), "count": result.height, "items": result.select([c for c in ["market", "exchange", "symbol", "timestamp", "close", "volume_ratio", "rsi14", "macd", "ma5", "ma20", "relative_return_20"] if c in result.columns]).to_dicts()}


@router.get("/strategies")
def list_strategies(db: Session = Depends(get_db)): return [_serialize(x) | {"summary": describe_conditions(x.conditions)} for x in db.scalars(select(Strategy).order_by(Strategy.id.desc())).all()]


@router.post("/strategies", status_code=201)
def create_strategy(body: StrategyIn, db: Session = Depends(get_db)):
    row = Strategy(**body.model_dump()); db.add(row); db.commit(); db.refresh(row)
    db.add(AuditEvent(event_type="STRATEGY_CREATED", payload={"strategy_id": row.id})); db.commit()
    return _serialize(row) | {"summary": describe_conditions(row.conditions)}


def _strategy_or_404(strategy_id: int, db: Session):
    row = db.get(Strategy, strategy_id)
    if not row: raise HTTPException(404, "Strategy not found")
    return row


@router.get("/strategies/{strategy_id}")
def get_strategy(strategy_id: int, db: Session = Depends(get_db)):
    row = _strategy_or_404(strategy_id, db); return _serialize(row) | {"summary": describe_conditions(row.conditions)}


@router.put("/strategies/{strategy_id}")
def update_strategy(strategy_id: int, body: StrategyIn, db: Session = Depends(get_db)):
    row = _strategy_or_404(strategy_id, db)
    for key, value in body.model_dump().items(): setattr(row, key, value)
    db.add(AuditEvent(event_type="STRATEGY_UPDATED", payload={"strategy_id": strategy_id})); db.commit(); db.refresh(row); return _serialize(row)


@router.delete("/strategies/{strategy_id}", status_code=204)
def delete_strategy(strategy_id: int, db: Session = Depends(get_db)):
    row = _strategy_or_404(strategy_id, db); db.delete(row); db.add(AuditEvent(event_type="STRATEGY_DELETED", payload={"strategy_id": strategy_id})); db.commit()


@router.post("/strategies/{strategy_id}/clone", status_code=201)
def clone_strategy(strategy_id: int, db: Session = Depends(get_db)):
    row = _strategy_or_404(strategy_id, db); clone = Strategy(name=f"{row.name} (복제)", description=row.description, conditions=row.conditions, condition_group=row.condition_group, enabled=row.enabled); db.add(clone); db.commit(); db.refresh(clone); return _serialize(clone)


@router.post("/backtests", status_code=201)
async def create_backtest(body: BacktestIn, request: Request, db: Session = Depends(get_db)):
    frame = await _ensure_frame(request, db)
    flags = run_screen(frame, body.conditions).select(["symbol", "timestamp"]).with_columns(pl.lit(True).alias("signal"))
    test_frame = frame.join(flags, on=["symbol", "timestamp"], how="left").with_columns(pl.col("signal").fill_null(False))
    cfg = BacktestConfig(**body.model_dump(exclude={"conditions"})); result = run_backtest(test_frame, cfg)
    row = BacktestRun(payload={"status": "COMPLETED", "parameters": body.model_dump(), "result": result}); db.add(row); db.commit(); db.refresh(row)
    return {"id": row.id, **row.payload}


@router.get("/backtests")
def backtests(db: Session = Depends(get_db)): return [{"id": x.id, **x.payload} for x in db.scalars(select(BacktestRun).order_by(BacktestRun.id.desc())).all()]


@router.get("/backtests/{run_id}")
def backtest(run_id: int, db: Session = Depends(get_db)):
    row = db.get(BacktestRun, run_id)
    if not row: raise HTTPException(404, "Backtest not found")
    return {"id": row.id, **row.payload}


@router.get("/predictions")
async def predictions(request: Request, horizon: int = 20, db: Session = Depends(get_db)):
    if horizon not in (5, 20, 60): raise HTTPException(422, "horizon must be 5, 20 or 60")
    latest = (await _ensure_frame(request, db)).sort("timestamp").group_by("symbol").tail(1)
    predictor = MockPredictor(); return [predictor.predict(row, horizon) for row in latest.to_dicts()]


@router.get("/models")
def models(db: Session = Depends(get_db)):
    rows = db.scalars(select(ModelVersion)).all()
    if not rows:
        row = ModelVersion(status="CHAMPION", payload={"version": "mock-v1", "horizons": [5, 20, 60], "features": ["relative_return_20", "macd", "rsi14"], "metrics": {"type": "deterministic-rule"}, "file_path": None, "training_period": None, "validation_period": None}); db.add(row); db.commit(); rows = [row]
    return [_serialize(x) for x in rows]


@router.post("/models/{model_id}/promote")
def promote_model(model_id: int, db: Session = Depends(get_db)):
    row = db.get(ModelVersion, model_id)
    if not row: raise HTTPException(404, "Model not found")
    for current in db.scalars(select(ModelVersion).where(ModelVersion.status == "CHAMPION")): current.status = "RETIRED"
    row.status = "CHAMPION"; row.payload = row.payload | {"promotion_reason": "user_approved", "approved_by": "local-user"}; db.add(AuditEvent(event_type="MODEL_PROMOTED", payload={"model_id": model_id})); db.commit(); return _serialize(row)


@router.get("/paper/accounts")
def paper_accounts(db: Session = Depends(get_db)): return [_serialize(x) for x in db.scalars(select(PaperAccount)).all()]


@router.post("/paper/accounts", status_code=201)
def create_paper_account(body: AccountIn, db: Session = Depends(get_db)):
    row = PaperAccount(name=body.name, cash=body.initial_cash, payload={"initial_cash": body.initial_cash, "realized_pnl": 0.0}); db.add(row); db.commit(); db.refresh(row); paper_brokers[row.id] = PaperBroker(body.initial_cash); return _serialize(row)


@router.post("/paper/orders", status_code=201)
async def create_paper_order(body: OrderIn, db: Session = Depends(get_db)):
    account = db.get(PaperAccount, body.account_id)
    if not account: raise HTTPException(404, "Paper account not found")
    client_id = body.client_order_id or str(uuid4())
    duplicate = db.scalar(select(PaperOrder).where(PaperOrder.client_order_id == client_id)) is not None
    value = body.price * body.quantity; total = account.cash + sum(float(p.payload.get("market_value", 0)) for p in db.scalars(select(Position).where(Position.account_id == account.id)))
    context = {"duplicate": duplicate, "quote_missing": False, "quote_age_seconds": 0, "model_version_mismatch": body.model_version != "mock-v1", "new_orders_today": len(db.scalars(select(PaperOrder).where(PaperOrder.account_id == account.id)).all()), "daily_loss_ratio": 0, "position_count": len(db.scalars(select(Position).where(Position.account_id == account.id)).all()), "order_weight": value / total if total else 1, "invested_weight": 1 - account.cash / total if total else 0, "sector_weight": 0}
    try: risk_engine.validate(body.model_dump(), context)
    except RiskRejected as exc:
        rejection_id = f"{client_id}:rejected:{uuid4()}"
        row = PaperOrder(account_id=account.id, status="REJECTED", client_order_id=rejection_id, payload=body.model_dump() | {"original_client_order_id": client_id, "reason": str(exc)}); db.add(row); db.add(AuditEvent(event_type="ORDER_REJECTED", payload={"reason": str(exc), "client_order_id": client_id})); db.commit(); raise HTTPException(422, str(exc)) from exc
    broker = paper_brokers.setdefault(account.id, PaperBroker(account.cash))
    fill = await broker.submit_order(body.model_dump())
    row = PaperOrder(account_id=account.id, status="FILLED", client_order_id=client_id, payload=fill); db.add(row); account.cash = broker.cash
    existing = db.scalar(select(Position).where(Position.account_id == account.id, Position.symbol == body.symbol)); pdata = next((p for p in await broker.get_positions(account.id) if p["symbol"] == body.symbol), None)
    if existing and pdata: existing.payload = pdata | {"market_price": body.price, "market_value": pdata["quantity"] * body.price, "unrealized_pnl": (body.price - pdata["average_price"]) * pdata["quantity"]}
    elif pdata: db.add(Position(account_id=account.id, symbol=body.symbol, payload=pdata | {"market_price": body.price, "market_value": pdata["quantity"] * body.price, "unrealized_pnl": 0.0}))
    db.add(AuditEvent(event_type="PAPER_ORDER_FILLED", payload={"client_order_id": client_id})); db.commit(); db.refresh(row); return _serialize(row)


@router.get("/paper/orders")
def paper_orders(db: Session = Depends(get_db)): return [_serialize(x) for x in db.scalars(select(PaperOrder).order_by(PaperOrder.id.desc())).all()]


@router.get("/paper/positions")
def paper_positions(account_id: int | None = None, db: Session = Depends(get_db)):
    q = select(Position); q = q.where(Position.account_id == account_id) if account_id else q
    return [_serialize(x) for x in db.scalars(q).all()]


@router.get("/risk/limits")
def risk_limits(): return risk_engine.as_dict()


@router.put("/risk/limits")
def update_risk_limits(body: RiskLimits, db: Session = Depends(get_db)):
    global risk_engine
    before = risk_engine.as_dict(); risk_engine = RiskEngine(body)
    row = db.scalar(select(RiskLimit).where(RiskLimit.scope == "default")) or RiskLimit(scope="default"); row.payload = risk_engine.as_dict(); db.add(row); db.add(AuditEvent(event_type="RISK_LIMITS_UPDATED", payload={"before": before, "after": row.payload})); db.commit(); return row.payload


@router.get("/risk/rejections")
def risk_rejections(db: Session = Depends(get_db)): return [_serialize(x) for x in db.scalars(select(AuditEvent).where(AuditEvent.event_type == "ORDER_REJECTED").order_by(AuditEvent.id.desc())).all()]


@router.get("/jobs")
def jobs(db: Session = Depends(get_db)): return [_serialize(x) for x in db.scalars(select(DataJob).order_by(DataJob.id.desc())).all()]


@router.get("/audit-events")
def audit_events(db: Session = Depends(get_db)): return [_serialize(x) for x in db.scalars(select(AuditEvent).order_by(AuditEvent.id.desc())).all()]
