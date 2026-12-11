"""Modelo de verificações de segurança de tokens."""

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime


class SecurityCheck(Base):
    """Resultado de uma rodada de verificações de segurança.

    Níveis: approved | attention | high_risk | rejected | insufficient_data
    """

    __tablename__ = "security_checks"
    __table_args__ = (
        Index("ix_sec_token_time", "token_id", "checked_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"), index=True)
    status: Mapped[str] = mapped_column(String(32), index=True)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)  # 0-100

    # Flags — NULL quando verificação indisponível para a chain
    is_honeypot: Mapped[bool | None] = mapped_column(nullable=True)
    can_sell: Mapped[bool | None] = mapped_column(nullable=True)
    has_mint_authority: Mapped[bool | None] = mapped_column(nullable=True)
    has_freeze_authority: Mapped[bool | None] = mapped_column(nullable=True)
    has_blacklist: Mapped[bool | None] = mapped_column(nullable=True)
    is_proxy_upgradable: Mapped[bool | None] = mapped_column(nullable=True)
    buy_tax_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    sell_tax_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    tax_modifiable: Mapped[bool | None] = mapped_column(nullable=True)
    lp_burned: Mapped[bool | None] = mapped_column(nullable=True)
    lp_locked: Mapped[bool | None] = mapped_column(nullable=True)
    top10_holders_pct: Mapped[float | None] = mapped_column(Float, nullable=True)

    flags: Mapped[list | None] = mapped_column(JSON, nullable=True)
    providers_used: Mapped[list | None] = mapped_column(JSON, nullable=True)
    checked_at: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)
