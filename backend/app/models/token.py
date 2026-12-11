"""Modelos de tokens, pares/pools e holders."""

from datetime import datetime

from sqlalchemy import (
    Boolean, DateTime, Float, ForeignKey, Index, Integer, JSON, String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime


class Token(Base):
    """Identidade única = (chain_id, address). Nunca por símbolo."""

    __tablename__ = "tokens"
    __table_args__ = (
        UniqueConstraint("chain_id", "address", name="uq_token_chain_addr"),
        Index("ix_token_discovered", "discovered_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    chain_id: Mapped[str] = mapped_column(String(32), index=True)
    address: Mapped[str] = mapped_column(String(128), index=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    symbol: Mapped[str | None] = mapped_column(String(64), nullable=True)
    decimals: Mapped[int | None] = mapped_column(Integer, nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    websites: Mapped[list | None] = mapped_column(JSON, nullable=True)
    socials: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    first_seen_at: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)
    discovered_at: Mapped[datetime] = mapped_column(UTCDateTime())
    pair_created_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime(), nullable=True, index=True
    )
    discovery_source: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Estado operacional
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    collect_priority: Mapped[int] = mapped_column(Integer, default=50, index=True)
    security_status: Mapped[str | None] = mapped_column(
        String(32), nullable=True, index=True
    )  # approved|attention|high_risk|rejected|insufficient_data|pending
    smart_money_count: Mapped[int] = mapped_column(Integer, default=0)

    # Snapshot desnormalizado (cache do último estado p/ listagens rápidas)
    last_price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_market_cap: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_liquidity_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_volume_24h: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_opportunity_score: Mapped[float | None] = mapped_column(Float, nullable=True, index=True)
    last_data_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_snapshot_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime(), nullable=True
    )


class TokenPair(Base):
    """Pool/DEX pair — um token pode ter múltiplas pools."""

    __tablename__ = "token_pairs"
    __table_args__ = (
        UniqueConstraint("chain_id", "pair_address", name="uq_pair_chain_addr"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"), index=True)
    chain_id: Mapped[str] = mapped_column(String(32), index=True)
    pair_address: Mapped[str] = mapped_column(String(128), index=True)
    dex_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    base_token_address: Mapped[str | None] = mapped_column(String(128), nullable=True)
    quote_token_address: Mapped[str | None] = mapped_column(String(128), nullable=True)
    base_symbol: Mapped[str | None] = mapped_column(String(64), nullable=True)
    quote_symbol: Mapped[str | None] = mapped_column(String(64), nullable=True)
    liquidity_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    pair_created_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime(), nullable=True
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    first_seen_at: Mapped[datetime] = mapped_column(UTCDateTime())


class TokenHolder(Base):
    """Snapshot de distribuição de holders (quando a fonte disponibiliza)."""

    __tablename__ = "token_holders"
    __table_args__ = (
        Index("ix_holder_token_time", "token_id", "collected_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"), index=True)
    holders_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    top10_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    top_holder_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    holders: Mapped[list | None] = mapped_column(JSON, nullable=True)
    source: Mapped[str | None] = mapped_column(String(64), nullable=True)
    collected_at: Mapped[datetime] = mapped_column(UTCDateTime())
