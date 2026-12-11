"""Modelos de Machine Learning — features, modelos versionados, previsões."""

from datetime import datetime

from sqlalchemy import (
    Boolean, DateTime, Float, ForeignKey, Index, Integer, JSON, String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime


class MLFeature(Base):
    """Vetor de features por token/timestamp — base de treino."""

    __tablename__ = "ml_features"
    __table_args__ = (
        Index("ix_mlf_token_time", "token_id", "feature_ts"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"), index=True)
    feature_ts: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)
    features: Mapped[dict] = mapped_column(JSON)
    feature_version: Mapped[str] = mapped_column(String(16), default="v1")
    # Labels calculados posteriormente com horizonte (preenchidos após maturação)
    labels: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    labels_ready: Mapped[bool] = mapped_column(Boolean, default=False, index=True)


class MLModel(Base):
    __tablename__ = "ml_models"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    version: Mapped[str] = mapped_column(String(32))
    algorithm: Mapped[str] = mapped_column(String(64))
    target: Mapped[str] = mapped_column(String(64))  # ex: gain_25pct_1h
    feature_version: Mapped[str] = mapped_column(String(16), default="v1")
    artifact_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    metrics: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    trained_on_samples: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    trained_at: Mapped[datetime] = mapped_column(UTCDateTime())


class MLPrediction(Base):
    __tablename__ = "ml_predictions"
    __table_args__ = (
        Index("ix_mlp_token_time", "token_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    model_id: Mapped[int] = mapped_column(ForeignKey("ml_models.id"), index=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("tokens.id"), index=True)
    target: Mapped[str] = mapped_column(String(64))
    probability: Mapped[float] = mapped_column(Float)
    horizon: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)
