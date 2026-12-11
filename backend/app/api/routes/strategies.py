"""Endpoints de estratégias — listagem e configuração."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utcnow
from app.core.database import get_session
from app.models.paper import PaperPosition, PaperTrade
from app.models.strategy import (
    Strategy, StrategyConfiguration, StrategySignal,
)
from app.schemas.api import StrategyOut
from app.services.strategy_service import get_active_params, seed_strategies

router = APIRouter(prefix="/strategies", tags=["strategies"])


@router.get("", response_model=list[StrategyOut])
async def list_strategies(session: AsyncSession = Depends(get_session)):
    strategies = (await session.execute(select(Strategy))).scalars().all()
    out = []
    for s in strategies:
        open_pos = (
            await session.execute(
                select(func.count(PaperPosition.id)).where(
                    PaperPosition.strategy_id == s.id,
                    PaperPosition.status == "open",
                )
            )
        ).scalar() or 0
        total_signals = (
            await session.execute(
                select(func.count(StrategySignal.id)).where(
                    StrategySignal.strategy_id == s.id
                )
            )
        ).scalar() or 0
        total_trades = (
            await session.execute(
                select(func.count(PaperTrade.id)).where(
                    PaperTrade.strategy_id == s.id
                )
            )
        ).scalar() or 0
        pnl = (
            await session.execute(
                select(func.coalesce(func.sum(PaperTrade.pnl_usd), 0.0)).where(
                    PaperTrade.strategy_id == s.id
                )
            )
        ).scalar() or 0.0
        out.append(
            StrategyOut(
                id=s.id, key=s.key, name=s.name,
                description=s.description, enabled=s.enabled,
                params=await get_active_params(session, s.id),
                open_positions=open_pos,
                total_signals=total_signals,
                total_trades=total_trades,
                realized_pnl_usd=round(pnl, 2),
            )
        )
    return out


@router.post("/seed")
async def seed(session: AsyncSession = Depends(get_session)):
    created = await seed_strategies()
    return {"created": created}


class StrategyUpdate(BaseModel):
    enabled: bool | None = None
    params: dict | None = None


@router.patch("/{strategy_id}", response_model=StrategyOut)
async def update_strategy(
    strategy_id: int,
    body: StrategyUpdate,
    session: AsyncSession = Depends(get_session),
):
    s = await session.get(Strategy, strategy_id)
    if not s:
        raise HTTPException(404, "estratégia não encontrada")
    if body.enabled is not None:
        s.enabled = body.enabled
    if body.params is not None:
        # Nova versão de config — nunca edita histórico
        current = (
            await session.execute(
                select(StrategyConfiguration)
                .where(
                    StrategyConfiguration.strategy_id == s.id,
                    StrategyConfiguration.is_active.is_(True),
                )
                .order_by(StrategyConfiguration.version.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if current:
            current.is_active = False
            version = current.version + 1
        else:
            version = 1
        session.add(
            StrategyConfiguration(
                strategy_id=s.id, version=version,
                params=body.params, is_active=True,
                updated_at=utcnow(),
            )
        )
    await session.commit()
    params = await get_active_params(session, s.id)
    return StrategyOut(
        id=s.id, key=s.key, name=s.name, description=s.description,
        enabled=s.enabled, params=params,
    )
