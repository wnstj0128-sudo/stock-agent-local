from collections.abc import Generator
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Instrument(Base, TimestampMixin):
    __tablename__ = "instruments"
    id: Mapped[int] = mapped_column(primary_key=True)
    market: Mapped[str] = mapped_column(String(8), index=True)
    exchange: Mapped[str] = mapped_column(String(16))
    symbol: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    instrument_type: Mapped[str] = mapped_column(String(30), default="STOCK")
    sector: Mapped[str] = mapped_column(String(80), default="General")
    market_cap: Mapped[float] = mapped_column(Float, default=0)
    currency: Mapped[str] = mapped_column(String(8))
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Strategy(Base, TimestampMixin):
    __tablename__ = "strategies"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="")
    conditions: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    condition_group: Mapped[str] = mapped_column(String(8), default="AND")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)


class StrategyCondition(Base, TimestampMixin):
    __tablename__ = "strategy_conditions"
    id: Mapped[int] = mapped_column(primary_key=True)
    strategy_id: Mapped[int] = mapped_column(ForeignKey("strategies.id", ondelete="CASCADE"))
    group_index: Mapped[int] = mapped_column(Integer, default=0)
    field: Mapped[str] = mapped_column(String(64))
    operator: Mapped[str] = mapped_column(String(16))
    value: Mapped[Any] = mapped_column(JSON)


class JsonRecord(Base, TimestampMixin):
    __abstract__ = True
    id: Mapped[int] = mapped_column(primary_key=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class Signal(JsonRecord): __tablename__ = "signals"
class Prediction(JsonRecord): __tablename__ = "predictions"
class BacktestRun(JsonRecord): __tablename__ = "backtest_runs"
class BacktestTrade(JsonRecord):
    __tablename__ = "backtest_trades"
    run_id: Mapped[int | None] = mapped_column(ForeignKey("backtest_runs.id"), nullable=True)
class ModelVersion(JsonRecord):
    __tablename__ = "model_versions"
    status: Mapped[str] = mapped_column(String(16), default="DRAFT")
class ModelMetric(JsonRecord): __tablename__ = "model_metrics"
class PaperAccount(JsonRecord):
    __tablename__ = "paper_accounts"
    name: Mapped[str] = mapped_column(String(100), default="Paper Account")
    cash: Mapped[float] = mapped_column(Float, default=100_000_000)
class PaperOrder(JsonRecord):
    __tablename__ = "paper_orders"
    account_id: Mapped[int] = mapped_column(ForeignKey("paper_accounts.id"))
    status: Mapped[str] = mapped_column(String(24), default="CREATED")
    client_order_id: Mapped[str] = mapped_column(String(80), unique=True)
class PaperFill(JsonRecord): __tablename__ = "paper_fills"
class Position(JsonRecord):
    __tablename__ = "positions"
    account_id: Mapped[int] = mapped_column(ForeignKey("paper_accounts.id"))
    symbol: Mapped[str] = mapped_column(String(24), index=True)
class PortfolioSnapshot(JsonRecord): __tablename__ = "portfolio_snapshots"
class RiskLimit(JsonRecord):
    __tablename__ = "risk_limits"
    scope: Mapped[str] = mapped_column(String(40), unique=True, default="default")
class DataJob(JsonRecord):
    __tablename__ = "data_jobs"
    status: Mapped[str] = mapped_column(String(24), default="PENDING")
class AuditEvent(JsonRecord):
    __tablename__ = "audit_events"
    event_type: Mapped[str] = mapped_column(String(80), index=True, default="UNKNOWN")


def make_engine(url: str | None = None):
    value = url or get_settings().database_url
    return create_engine(value, connect_args={"check_same_thread": False} if value.startswith("sqlite") else {})


engine = make_engine()
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def init_db() -> None:
    Base.metadata.create_all(engine)


def get_db() -> Generator[Session, None, None]:
    with SessionLocal() as session:
        yield session

