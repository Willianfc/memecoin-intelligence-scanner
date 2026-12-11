"""Modelos de paper trading — simulação financeira sem dinheiro real."""

from datetime import datetime

from sqlalchemy import (
    Boolean, DateTime, Float, ForeignKey, Index, Integer, JSON, String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime


class PaperAccount(Base):
    """Conta virtual por estratégia (saldo inicial US$ 1.000)."""

    __tablename__ = "paper_accounts"
    __table_args__ = (
        Index("ix_pacc_strategy", "strategy_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    strategy_id: Mapped[int] = mapped_column(ForeignKey("strategies.id"), index=True)
    name: Mapped[str] = mapped_column(String(128))
    starting_balance_usd: Mapped[float] = mapped_column(Float, default=1000.0)
    balance_usd: Mapped[float] = mapped_column(Float, default=1000.0)
    realized_pnl_usd: Mapped[float] = mapped_column(Float, default=0.0)
    open_positions_value_usd: Mapped[float] = mapped_column(Float, default=0.0)
    is_experimental: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime())


class PaperPosition(Base):
    """Posição virtual aberta/encerrada."""

    __tablename__ = "paper_positions"
    __table_args__ = (
        Index("ix_ppos_account", "account_id", "status"),
        Index("ix_ppos_token", "token_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("paper_accounts.id"), index=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"), index=True)
    strategy_id: Mapped[int] = mapped_column(ForeignKey("strategies.id"), index=True)

    status: Mapped[str] = mapped_column(String(16), default="open", index=True)
    entry_price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    entry_value_usd: Mapped[float] = mapped_column(Float)
    quantity: Mapped[float | None] = mapped_column(Float, nullable=True)
    entry_fees_usd: Mapped[float] = mapped_column(Float, default=0)
    entry_slippage_pct: Mapped[float | None] = mapped_column(Float, nullable=True)

    current_price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    unrealized_pnl_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    realized_pnl_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    remaining_quantity: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Gestão de risco
    stop_loss_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    take_profits: Mapped[list | None] = mapped_column(JSON, nullable=True)
    trailing_stop_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    peak_price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    tp_hits: Mapped[list | None] = mapped_column(JSON, nullable=True)
    max_hold_until: Mapped[datetime | None] = mapped_column(
        UTCDateTime(), nullable=True
    )

    close_reason: Mapped[str | None] = mapped_column(String(64), nullable=True)
    exit_price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)

    signal_id: Mapped[int | None] = mapped_column(
        ForeignKey("strategy_signals.id"), nullable=True
    )
    opened_at: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)
    closed_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime(), nullable=True
    )


class PaperOrder(Base):
    """Ordem simulada — pode falhar por liquidez/latência."""

    __tablename__ = "paper_orders"
    __table_args__ = (Index("ix_porder_position", "position_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    position_id: Mapped[int | None] = mapped_column(
        ForeignKey("paper_positions.id"), nullable=True
    )
    account_id: Mapped[int] = mapped_column(ForeignKey("paper_accounts.id"), index=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"), index=True)
    side: Mapped[str] = mapped_column(String(8))  # buy|sell
    requested_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    filled_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="filled")
    failure_reason: Mapped[str | None] = mapped_column(String(128), nullable=True)
    simulated_latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)


class PaperTrade(Base):
    """Trade fechado consolidado para métricas."""

    __tablename__ = "paper_trades"
    __table_args__ = (
        Index("ix_ptrade_account", "account_id", "closed_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("paper_accounts.id"), index=True)
    position_id: Mapped[int] = mapped_column(ForeignKey("paper_positions.id"))
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"), index=True)
    strategy_id: Mapped[int] = mapped_column(ForeignKey("strategies.id"), index=True)

    entry_price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    exit_price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    invested_usd: Mapped[float] = mapped_column(Float)
    returned_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    pnl_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    pnl_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_fees_usd: Mapped[float] = mapped_column(Float, default=0)
    hold_minutes: Mapped[float | None] = mapped_column(Float, nullable=True)
    close_reason: Mapped[str | None] = mapped_column(String(64), nullable=True)
    mfe_pct: Mapped[float | None] = mapped_column(Float, nullable=True)  # max favorable
    mae_pct: Mapped[float | None] = mapped_column(Float, nullable=True)  # max adverse
    closed_at: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)
