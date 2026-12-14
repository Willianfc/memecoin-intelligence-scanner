"""Modelos de carteiras monitoradas e Smart Money."""

from datetime import datetime

from sqlalchemy import (
    Boolean, DateTime, Float, ForeignKey, Index, Integer, String, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime


class Wallet(Base):
    __tablename__ = "wallets"
    __table_args__ = (
        UniqueConstraint("chain_id", "address", name="uq_wallet_chain_addr"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    chain_id: Mapped[str] = mapped_column(String(32), index=True)
    address: Mapped[str] = mapped_column(String(128), index=True)
    label: Mapped[str | None] = mapped_column(String(128), nullable=True)

    # Monitoramento dedicado (mod wallet_intel) — carteira-alvo cadastrada
    is_monitored: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    source: Mapped[str | None] = mapped_column(String(64), nullable=True)
    identity_confidence: Mapped[str | None] = mapped_column(
        String(32), nullable=True
    )  # confirmed|unverified|rumor
    notes: Mapped[str | None] = mapped_column(String(512), nullable=True)

    # Classificação — só após amostras suficientes
    is_smart_money: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    smart_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    sample_size: Mapped[int] = mapped_column(Integer, default=0)
    is_suspected_bot: Mapped[bool] = mapped_column(Boolean, default=False)
    cluster_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)

    first_seen_at: Mapped[datetime] = mapped_column(UTCDateTime())
    last_activity_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime(), nullable=True
    )


class WalletTransaction(Base):
    """Operação observada de uma carteira em um token."""

    __tablename__ = "wallet_transactions"
    __table_args__ = (
        Index("ix_wtx_wallet_time", "wallet_id", "block_timestamp"),
        Index("ix_wtx_token", "token_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    wallet_id: Mapped[int] = mapped_column(ForeignKey("wallets.id"), index=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"))
    transaction_id: Mapped[int | None] = mapped_column(
        ForeignKey("transactions.id"), nullable=True
    )
    side: Mapped[str] = mapped_column(String(8))  # buy|sell|none
    tx_type: Mapped[str] = mapped_column(
        String(32), default="swap"
    )  # swap|transfer_in|transfer_out|airdrop|unknown
    amount_token: Mapped[float | None] = mapped_column(Float, nullable=True)
    amount_sol: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )  # perna SOL do swap — PnL em SOL sem depender de preço USD
    amount_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    tx_signature: Mapped[str | None] = mapped_column(
        String(128), nullable=True, index=True
    )
    source: Mapped[str] = mapped_column(
        String(32), default="pool_trades"
    )  # pool_trades|helius|bitquery
    block_timestamp: Mapped[datetime] = mapped_column(UTCDateTime())


class WalletPosition(Base):
    """Posição estimada da carteira em um token (agregado FIFO)."""

    __tablename__ = "wallet_positions"
    __table_args__ = (
        UniqueConstraint("wallet_id", "token_id", name="uq_wpos"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    wallet_id: Mapped[int] = mapped_column(ForeignKey("wallets.id"), index=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"), index=True)
    total_bought_usd: Mapped[float] = mapped_column(Float, default=0)
    total_sold_usd: Mapped[float] = mapped_column(Float, default=0)
    realized_pnl_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_closed: Mapped[bool] = mapped_column(Boolean, default=False)
    opened_at: Mapped[datetime] = mapped_column(UTCDateTime())
    closed_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime(), nullable=True
    )


class WalletPerformance(Base):
    """Métricas agregadas recalculadas periodicamente."""

    __tablename__ = "wallet_performance"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    wallet_id: Mapped[int] = mapped_column(
        ForeignKey("wallets.id"), unique=True, index=True
    )
    closed_trades: Mapped[int] = mapped_column(Integer, default=0)
    realized_pnl_usd: Mapped[float] = mapped_column(Float, default=0)
    win_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    profit_factor: Mapped[float | None] = mapped_column(Float, nullable=True)
    roi_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_hold_minutes: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_win_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_loss_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_drawdown_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    volume_traded_usd: Mapped[float] = mapped_column(Float, default=0)
    new_token_buy_frequency: Mapped[float | None] = mapped_column(Float, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime())
