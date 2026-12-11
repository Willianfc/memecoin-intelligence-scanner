"""Endpoints de carteiras monitoradas e Smart Money."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.models.wallet import Wallet, WalletPerformance
from app.schemas.api import WalletOut

router = APIRouter(prefix="/wallets", tags=["wallets"])


@router.get("", response_model=list[WalletOut])
async def list_wallets(
    session: AsyncSession = Depends(get_session),
    smart_only: bool = False,
    limit: int = Query(200, le=1000),
):
    q = select(Wallet).order_by(Wallet.smart_score.desc().nullslast()).limit(limit)
    if smart_only:
        q = q.where(Wallet.is_smart_money.is_(True))
    wallets = (await session.execute(q)).scalars().all()
    out = []
    for w in wallets:
        perf = (
            await session.execute(
                select(WalletPerformance).where(
                    WalletPerformance.wallet_id == w.id
                )
            )
        ).scalar_one_or_none()
        out.append(
            WalletOut(
                id=w.id, chain_id=w.chain_id, address=w.address,
                label=w.label, is_smart_money=w.is_smart_money,
                smart_score=w.smart_score, sample_size=w.sample_size,
                closed_trades=perf.closed_trades if perf else None,
                realized_pnl_usd=perf.realized_pnl_usd if perf else None,
                win_rate=perf.win_rate if perf else None,
                profit_factor=perf.profit_factor if perf else None,
                roi_pct=perf.roi_pct if perf else None,
            )
        )
    return out
