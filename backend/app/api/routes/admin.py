"""Endpoints administrativos — chains, configs, status de integrações."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.core.config import settings
from app.core.database import get_session
from app.models.core import ApiConfiguration, ApiUsage, Chain, SystemLog

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("/chains")
async def list_chains(session: AsyncSession = Depends(get_session)):
    rows = (await session.execute(select(Chain))).scalars().all()
    return [
        {
            "id": c.id, "chain_id": c.chain_id, "name": c.name,
            "chain_type": c.chain_type, "native_chain_id": c.native_chain_id,
            "enabled": c.enabled, "verified": c.verified,
            "explorer_url": c.explorer_url,
        }
        for c in rows
    ]


class ChainUpdate(BaseModel):
    enabled: bool | None = None
    rpc_url: str | None = None


@router.patch("/chains/{chain_id}")
async def update_chain(
    chain_id: str,
    body: ChainUpdate,
    session: AsyncSession = Depends(get_session),
):
    chain = (
        await session.execute(select(Chain).where(Chain.chain_id == chain_id))
    ).scalar_one_or_none()
    if not chain:
        raise HTTPException(404, "chain não encontrada")
    if body.enabled is not None:
        chain.enabled = body.enabled
    if body.rpc_url is not None:
        chain.rpc_url = body.rpc_url
    await session.commit()
    return {"ok": True, "chain_id": chain_id, "enabled": chain.enabled}


@router.get("/integrations")
async def integrations(session: AsyncSession = Depends(get_session)):
    """Status das integrações — credenciais NUNCA expostas."""
    configured = {
        "dexscreener": {"enabled": True, "requires_key": False},
        "geckoterminal": {"enabled": True, "requires_key": False},
        "goplus": {"enabled": settings.goplus_enabled, "requires_key": False},
        "rugcheck": {"enabled": settings.rugcheck_enabled, "requires_key": False},
        "birdeye": {
            "enabled": bool(settings.birdeye_api_key),
            "requires_key": True,
            "configured": bool(settings.birdeye_api_key),
        },
        "helius": {
            "enabled": bool(settings.helius_api_key),
            "requires_key": True,
            "configured": bool(settings.helius_api_key),
        },
        "bitquery": {
            "enabled": bool(settings.bitquery_api_key),
            "requires_key": True,
            "configured": bool(settings.bitquery_api_key),
        },
        "bubblemaps": {
            "enabled": bool(settings.bubblemaps_api_key),
            "requires_key": True,
            "configured": bool(settings.bubblemaps_api_key),
        },
        "dextools": {
            "enabled": bool(settings.dextools_api_key),
            "requires_key": True,
            "configured": bool(settings.dextools_api_key),
        },
        "telegram": {"enabled": bool(settings.telegram_bot_token)},
        "discord": {"enabled": bool(settings.discord_webhook_url)},
    }
    try:
        from app.workers.runner import registry

        configured["dexscreener"]["breaker"] = (
            registry.discovery_engine.dex.breaker_status()
        )
        configured["geckoterminal"]["breaker"] = (
            registry.discovery_engine.gt.breaker_status()
        )
    except Exception:
        pass
    return configured


@router.get("/api-usage")
async def api_usage(
    session: AsyncSession = Depends(get_session), hours: int = 24
):
    from datetime import timedelta

    from sqlalchemy import func

    cutoff = utcnow() - timedelta(hours=hours)
    rows = (
        await session.execute(
            select(
                ApiUsage.provider,
                ApiUsage.success,
                func.count(ApiUsage.id),
            )
            .where(ApiUsage.created_at >= cutoff)
            .group_by(ApiUsage.provider, ApiUsage.success)
        )
    ).all()
    out: dict = {}
    for provider, success, cnt in rows:
        d = out.setdefault(provider, {"ok": 0, "fail": 0})
        d["ok" if success else "fail"] += cnt
    return out


from app.core.clock import utcnow  # noqa: E402


@router.get("/logs")
async def system_logs(
    session: AsyncSession = Depends(get_session),
    level: str | None = None,
    component: str | None = None,
    limit: int = 200,
):
    q = select(SystemLog).order_by(SystemLog.created_at.desc()).limit(limit)
    if level:
        q = q.where(SystemLog.level == level)
    if component:
        q = q.where(SystemLog.component == component)
    return (await session.execute(q)).scalars().all()


@router.get("/settings")
async def public_settings():
    """Configurações não-sensíveis para o painel."""
    return {
        "enabled_chains": settings.enabled_chain_list,
        "intervals": {
            "discovery": settings.discovery_interval_sec,
            "snapshot": settings.snapshot_interval_sec,
            "score": settings.score_interval_sec,
            "holders": settings.holders_interval_sec,
        },
        "paper": {
            "starting_balance": settings.paper_starting_balance_usd,
            "position_size": settings.paper_position_size_usd,
            "max_positions": settings.paper_max_open_positions,
            "stop_loss_pct": settings.paper_stop_loss_pct,
            "take_profits": [
                settings.paper_take_profit_1_pct,
                settings.paper_take_profit_2_pct,
                settings.paper_take_profit_3_pct,
            ],
            "trailing_stop_pct": settings.paper_trailing_stop_pct,
            "fee_pct": settings.paper_fee_pct,
        },
    }
