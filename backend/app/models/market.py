"""Modelos de dados de mercado: snapshots, candles, histórico, transações."""

from datetime import datetime

from sqlalchemy import (
    DateTime, Float, ForeignKey, Index, Integer, String, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime


class TokenSnapshot(Base):
    """Snapshot temporal do token — nunca sobrescrever (base histórica)."""

    __tablename__ = "token_snapshots"
    __table_args__ = (
        Index("ix_snap_token_time", "token_id", "collected_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"), index=True)
    pair_id: Mapped[int | None] = mapped_column(
        ForeignKey("token_pairs.id"), nullable=True
    )

    price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    market_cap: Mapped[float | None] = mapped_column(Float, nullable=True)
    fdv: Mapped[float | None] = mapped_column(Float, nullable=True)
    liquidity_usd: Mapped[float | None] = mapped_column(Float, nullable=True)

    volume_m5: Mapped[float | None] = mapped_column(Float, nullable=True)
    volume_h1: Mapped[float | None] = mapped_column(Float, nullable=True)
    volume_h6: Mapped[float | None] = mapped_column(Float, nullable=True)
    volume_24h: Mapped[float | None] = mapped_column(Float, nullable=True)

    buys_m5: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sells_m5: Mapped[int | None] = mapped_column(Integer, nullable=True)
    buys_h1: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sells_h1: Mapped[int | None] = mapped_column(Integer, nullable=True)
    buys_h6: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sells_h6: Mapped[int | None] = mapped_column(Integer, nullable=True)
    buys_24h: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sells_24h: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Fluxo financeiro por lado (só preenchido quando fonte fornece, ex: trades GT)
    buy_volume_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    sell_volume_usd: Mapped[float | None] = mapped_column(Float, nullable=True)

    price_change_m5: Mapped[float | None] = mapped_column(Float, nullable=True)
    price_change_h1: Mapped[float | None] = mapped_column(Float, nullable=True)
    price_change_h6: Mapped[float | None] = mapped_column(Float, nullable=True)
    price_change_24h: Mapped[float | None] = mapped_column(Float, nullable=True)

    source: Mapped[str] = mapped_column(String(64))
    collected_at: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)


class PriceHistory(Base):
    __tablename__ = "price_history"
    __table_args__ = (Index("ix_price_token_time", "token_id", "ts"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"), index=True)
    price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(64))
    ts: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)


class LiquidityHistory(Base):
    __tablename__ = "liquidity_history"
    __table_args__ = (Index("ix_liq_token_time", "token_id", "ts"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"), index=True)
    liquidity_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(64))
    ts: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)


class VolumeHistory(Base):
    __tablename__ = "volume_history"
    __table_args__ = (Index("ix_vol_token_time", "token_id", "ts"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"), index=True)
    window: Mapped[str] = mapped_column(String(8))  # m5|h1|h6|h24
    volume_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(64))
    ts: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)


class Candle(Base):
    """Candles OHLCV reais por pool (GeckoTerminal ohlcv)."""

    __tablename__ = "candles"
    __table_args__ = (
        UniqueConstraint(
            "pair_id", "timeframe", "ts", name="uq_candle_pair_tf_ts"
        ),
        Index("ix_candle_token_time", "token_id", "ts"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"), index=True)
    pair_id: Mapped[int] = mapped_column(ForeignKey("token_pairs.id"), index=True)
    timeframe: Mapped[str] = mapped_column(String(8))  # minute|hour|day
    open: Mapped[float | None] = mapped_column(Float, nullable=True)
    high: Mapped[float | None] = mapped_column(Float, nullable=True)
    low: Mapped[float | None] = mapped_column(Float, nullable=True)
    close: Mapped[float | None] = mapped_column(Float, nullable=True)
    volume_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    ts: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)


class Transaction(Base):
    """Swap individual — base para FFL/PC exatos, compradores únicos e smart money."""

    __tablename__ = "transactions"
    __table_args__ = (
        UniqueConstraint("pair_id", "tx_hash", "log_index", name="uq_tx_dedup"),
        Index("ix_tx_pair_time", "pair_id", "block_timestamp"),
        Index("ix_tx_maker", "maker_address"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"), index=True)
    pair_id: Mapped[int] = mapped_column(ForeignKey("token_pairs.id"), index=True)
    tx_hash: Mapped[str] = mapped_column(String(128), index=True)
    log_index: Mapped[int] = mapped_column(Integer, default=0)
    side: Mapped[str] = mapped_column(String(8))  # buy|sell
    maker_address: Mapped[str | None] = mapped_column(String(128), nullable=True)
    amount_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    block_timestamp: Mapped[datetime] = mapped_column(
        UTCDateTime(), index=True
    )
    source: Mapped[str] = mapped_column(String(64), default="geckoterminal")
