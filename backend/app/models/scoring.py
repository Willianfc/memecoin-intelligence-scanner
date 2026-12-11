"""Modelo de Opportunity Score e componentes."""

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime


class OpportunityScore(Base):
    """Score 0-100 + componentes + confiança — histórico completo."""

    __tablename__ = "opportunity_scores"
    __table_args__ = (
        Index("ix_score_token_time", "token_id", "calculated_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"), index=True)

    score: Mapped[float] = mapped_column(Float)  # 0-100 observado
    adjusted_score: Mapped[float] = mapped_column(Float)  # ponderado pela confiança
    classification: Mapped[str] = mapped_column(String(32))

    # Componentes (0-1 normalizado, NULL se indisponível)
    buy_pressure_component: Mapped[float | None] = mapped_column(Float, nullable=True)
    volume_accel_component: Mapped[float | None] = mapped_column(Float, nullable=True)
    buyer_growth_component: Mapped[float | None] = mapped_column(Float, nullable=True)
    smart_money_component: Mapped[float | None] = mapped_column(Float, nullable=True)
    price_behavior_component: Mapped[float | None] = mapped_column(Float, nullable=True)
    liquidity_component: Mapped[float | None] = mapped_column(Float, nullable=True)
    holder_growth_component: Mapped[float | None] = mapped_column(Float, nullable=True)
    social_component: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Scores auxiliares
    security_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    data_confidence: Mapped[float] = mapped_column(Float)  # 0-1 cobertura
    manipulation_risk: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Explicabilidade
    breakdown: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    explanation: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    missing_fields: Mapped[list | None] = mapped_column(JSON, nullable=True)

    calculated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), index=True
    )
