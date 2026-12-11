"""Endpoints de paper trading — contas, posições, trades."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.models.paper import (
    PaperAccount, PaperPosition, PaperTrade,
)
from app.models.token import Token
from app.schemas.api import PaperAccountOut, PaperPositionOut

router = APIRouter(prefix="/paper", tags=["paper_trading"])


def _pnl_pct(pos: PaperPosition) -> float | None:
    if not pos.entry_price_usd or not pos.current_price_usd:
        return None
    return (pos.current_price_usd / pos.entry_price_usd - 1) * 100


async def _pos_out(session: AsyncSession, pos: PaperPosition) -> PaperPositionOut:
    token = await session.get(Token, pos.token_id)
    return PaperPositionOut(
        id=pos.id, account_id=pos.account_id, token_id=pos.token_id,
        strategy_id=pos.strategy_id, status=pos.status,
        entry_price_usd=pos.entry_price_usd,
        entry_value_usd=pos.entry_value_usd,
        current_price_usd=pos.current_price_usd,
        unrealized_pnl_usd=pos.unrealized_pnl_usd,
        realized_pnl_usd=pos.realized_pnl_usd,
        pnl_pct=_pnl_pct(pos),
        close_reason=pos.close_reason,
        opened_at=pos.opened_at, closed_at=pos.closed_at,
        token_symbol=token.symbol if token else None,
        token_address=token.address if token else None,
        chain_id=token.chain_id if token else None,
    )


@router.get("/accounts", response_model=list[PaperAccountOut])
async def accounts(session: AsyncSession = Depends(get_session)):
    rows = (await session.execute(select(PaperAccount))).scalars().all()
    out = []
    for acc in rows:
        open_count = (
            await session.execute(
                select(func.count(PaperPosition.id)).where(
                    PaperPosition.account_id == acc.id,
                    PaperPosition.status == "open",
                )
            )
        ).scalar() or 0
        trades = (
            await session.execute(
                select(func.count(PaperTrade.id)).where(
                    PaperTrade.account_id == acc.id
                )
            )
        ).scalar() or 0
        out.append(
            PaperAccountOut(
                id=acc.id, strategy_id=acc.strategy_id, name=acc.name,
                starting_balance_usd=acc.starting_balance_usd,
                balance_usd=round(acc.balance_usd, 2),
                realized_pnl_usd=round(acc.realized_pnl_usd, 2),
                open_positions_value_usd=round(acc.open_positions_value_usd, 2),
                open_positions=open_count, total_trades=trades,
            )
        )
    return out


@router.get("/positions", response_model=list[PaperPositionOut])
async def positions(
    session: AsyncSession = Depends(get_session),
    status: str | None = Query(None, pattern="^(open|closed)$"),
    strategy_id: int | None = None,
    limit: int = Query(200, le=1000),
):
    q = select(PaperPosition).order_by(PaperPosition.opened_at.desc()).limit(limit)
    if status:
        q = q.where(PaperPosition.status == status)
    if strategy_id:
        q = q.where(PaperPosition.strategy_id == strategy_id)
    rows = (await session.execute(q)).scalars().all()
    return [await _pos_out(session, p) for p in rows]


@router.get("/trades")
async def trades(
    session: AsyncSession = Depends(get_session),
    strategy_id: int | None = None,
    limit: int = Query(200, le=1000),
):
    q = select(PaperTrade).order_by(PaperTrade.closed_at.desc()).limit(limit)
    if strategy_id:
        q = q.where(PaperTrade.strategy_id == strategy_id)
    rows = (await session.execute(q)).scalars().all()
    out = []
    for t in rows:
        token = await session.get(Token, t.token_id)
        out.append(
            {
                "id": t.id, "account_id": t.account_id,
                "strategy_id": t.strategy_id,
                "token_symbol": token.symbol if token else None,
                "chain_id": token.chain_id if token else None,
                "entry_price_usd": t.entry_price_usd,
                "exit_price_usd": t.exit_price_usd,
                "invested_usd": t.invested_usd,
                "returned_usd": t.returned_usd,
                "pnl_usd": t.pnl_usd, "pnl_pct": t.pnl_pct,
                "total_fees_usd": t.total_fees_usd,
                "hold_minutes": t.hold_minutes,
                "close_reason": t.close_reason,
                "mfe_pct": t.mfe_pct, "mae_pct": t.mae_pct,
                "closed_at": t.closed_at,
            }
        )
    return out


@router.get("/summary")
async def summary(session: AsyncSession = Depends(get_session)):
    """Resumo agregado por estratégia — ranking de desempenho."""
    rows = (
        await session.execute(
            select(
                PaperTrade.strategy_id,
                func.count(PaperTrade.id),
                func.coalesce(func.sum(PaperTrade.pnl_usd), 0.0),
                func.avg(PaperTrade.pnl_pct),
            ).group_by(PaperTrade.strategy_id)
        )
    ).all()
    out = []
    for strategy_id, count, pnl, avg_pct in rows:
        wins = (
            await session.execute(
                select(func.count(PaperTrade.id)).where(
                    PaperTrade.strategy_id == strategy_id,
                    PaperTrade.pnl_usd > 0,
                )
            )
        ).scalar() or 0
        out.append(
            {
                "strategy_id": strategy_id,
                "total_trades": count,
                "realized_pnl_usd": round(pnl, 2),
                "win_rate": round(wins / count, 4) if count else None,
                "avg_pnl_pct": round(avg_pct, 2) if avg_pct else None,
            }
        )
    return out
