"""Modelos de backtesting."""

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime


class BacktestRun(Base):
    __tablename__ = "backtest_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    strategy_id: Mapped[int] = mapped_column(ForeignKey("strategies.id"), index=True)
    params: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    period_start: Mapped[datetime | None] = mapped_column(
        UTCDateTime(), nullable=True
    )
    period_end: Mapped[datetime | None] = mapped_column(
        UTCDateTime(), nullable=True
    )
    status: Mapped[str] = mapped_column(String(16), default="pending")
    status_message: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime())
    finished_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime(), nullable=True
    )


class BacktestResult(Base):
    __tablename__ = "backtest_results"
    __table_args__ = (Index("ix_bres_run", "run_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("backtest_runs.id"), index=True)
    horizon: Mapped[str | None] = mapped_column(String(16), nullable=True)

    total_trades: Mapped[int] = mapped_column(Integer, default=0)
    net_return_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    win_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    profit_factor: Mapped[float | None] = mapped_column(Float, nullable=True)
    expectancy_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_drawdown_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    roi_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_win_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_loss_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_fees_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_hold_minutes: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_consecutive_losses: Mapped[int | None] = mapped_column(Integer, nullable=True)
    no_liquidity_count: Mapped[int] = mapped_column(Integer, default=0)
    total_loss_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    mfe_avg_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    mae_avg_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    equity_curve: Mapped[list | None] = mapped_column(JSON, nullable=True)
    warnings: Mapped[list | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime())
