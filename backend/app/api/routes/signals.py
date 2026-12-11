"""Endpoints de sinais de estratégias."""

from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utcnow
from app.core.database import get_session
from app.models.strategy import StrategySignal
from app.schemas.api import SignalOut

router = APIRouter(prefix="/signals", tags=["signals"])


@router.get("", response_model=list[SignalOut])
async def list_signals(
    session: AsyncSession = Depends(get_session),
    strategy_id: int | None = None,
    token_id: int | None = None,
    hours: int = Query(24, le=720),
    limit: int = Query(200, le=1000),
):
    cutoff = utcnow() - timedelta(hours=hours)
    q = (
        select(StrategySignal)
        .where(StrategySignal.created_at >= cutoff)
        .order_by(StrategySignal.created_at.desc())
        .limit(limit)
    )
    if strategy_id:
        q = q.where(StrategySignal.strategy_id == strategy_id)
    if token_id:
        q = q.where(StrategySignal.token_id == token_id)
    return (await session.execute(q)).scalars().all()
