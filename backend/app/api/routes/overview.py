"""Endpoint de visão geral — estatísticas do dashboard."""

from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utcnow
from app.core.database import get_session
from app.models.core import ApiUsage, Chain
from app.models.paper import PaperPosition, PaperTrade
from app.models.token import Token
from app.schemas.api import OverviewStats

router = APIRouter(tags=["overview"])


@router.get("/overview", response_model=OverviewStats)
async def overview(session: AsyncSession = Depends(get_session)):
    now = utcnow()
    h1 = now - timedelta(hours=1)
    h24 = now - timedelta(hours=24)

    async def count(q) -> int:
        return (await session.execute(q)).scalar() or 0

    total_tokens = await count(select(func.count(Token.id)))
    active_chains = await count(
        select(func.count(Chain.id)).where(Chain.enabled.is_(True))
    )
    new_1h = await count(
        select(func.count(Token.id)).where(Token.discovered_at >= h1)
    )
    new_24h = await count(
        select(func.count(Token.id)).where(Token.discovered_at >= h24)
    )
    opportunities = await count(
        select(func.count(Token.id)).where(Token.last_opportunity_score >= 75)
    )
    rejected = await count(
        select(func.count(Token.id)).where(Token.security_status == "rejected")
    )
    insufficient = await count(
        select(func.count(Token.id)).where(
            (Token.security_status == "insufficient_data")
            | (Token.security_status.is_(None))
        )
    )
    smart = await count(
        select(func.count(Token.id)).where(Token.smart_money_count > 0)
    )
    open_pos = await count(
        select(func.count(PaperPosition.id)).where(PaperPosition.status == "open")
    )
    virtual_pnl = (
        await session.execute(
            select(func.coalesce(func.sum(PaperTrade.pnl_usd), 0.0))
        )
    ).scalar() or 0.0

    last_snap = (
        await session.execute(select(func.max(Token.last_snapshot_at)))
    ).scalar()

    # Status dos workers
    try:
        from app.workers.runner import registry

        workers = registry.status()
        providers = {
            "dexscreener": registry.discovery_engine.dex.breaker_status(),
            "geckoterminal": registry.discovery_engine.gt.breaker_status(),
        }
    except Exception:
        workers, providers = [], {}

    # Uso de API na última hora por provedor (sucessos/falhas)
    api_usage = {}
    usage_rows = (
        await session.execute(
            select(ApiUsage.provider, ApiUsage.success, func.count(ApiUsage.id))
            .where(ApiUsage.created_at >= h1)
            .group_by(ApiUsage.provider, ApiUsage.success)
        )
    ).all()
    for provider, success, cnt in usage_rows:
        d = api_usage.setdefault(provider, {"ok": 0, "fail": 0})
        d["ok" if success else "fail"] += cnt
    providers["api_usage_1h"] = api_usage

    return OverviewStats(
        total_tokens=total_tokens,
        active_chains=active_chains,
        new_tokens_1h=new_1h,
        new_tokens_24h=new_24h,
        opportunities=opportunities,
        rejected_tokens=rejected,
        insufficient_data=insufficient,
        tokens_with_smart_money=smart,
        open_positions=open_pos,
        virtual_pnl_usd=round(virtual_pnl, 2),
        last_update=last_snap,
        workers=workers,
        providers=providers,
    )
