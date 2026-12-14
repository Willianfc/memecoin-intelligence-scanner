"""Endpoints de carteiras monitoradas e Smart Money."""

import asyncio

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utcnow
from app.core.database import get_session
from app.models.wallet import Wallet, WalletPerformance, WalletTransaction
from app.schemas.api import WalletCreate, WalletOut, WalletPatch, WalletTxOut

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
                is_monitored=w.is_monitored, source=w.source,
                identity_confidence=w.identity_confidence,
                last_activity_at=w.last_activity_at,
                closed_trades=perf.closed_trades if perf else None,
                realized_pnl_usd=perf.realized_pnl_usd if perf else None,
                win_rate=perf.win_rate if perf else None,
                profit_factor=perf.profit_factor if perf else None,
                roi_pct=perf.roi_pct if perf else None,
            )
        )
    return out


@router.post("", response_model=WalletOut, status_code=201)
async def create_wallet(
    body: WalletCreate, session: AsyncSession = Depends(get_session)
):
    """Cadastra wallet-alvo para monitoramento dedicado."""
    existing = (
        await session.execute(
            select(Wallet).where(
                Wallet.chain_id == body.chain_id,
                Wallet.address == body.address,
            )
        )
    ).scalar_one_or_none()
    if existing:
        # já descoberta organicamente — promove a monitorada
        existing.is_monitored = body.is_monitored
        existing.label = body.label or existing.label
        existing.source = body.source or existing.source
        existing.identity_confidence = body.identity_confidence
        existing.notes = body.notes or existing.notes
        w = existing
    else:
        w = Wallet(
            chain_id=body.chain_id,
            address=body.address,
            label=body.label,
            source=body.source,
            identity_confidence=body.identity_confidence,
            notes=body.notes,
            is_monitored=body.is_monitored,
            first_seen_at=utcnow(),
        )
        session.add(w)
    await session.commit()
    await session.refresh(w)
    return WalletOut(
        id=w.id, chain_id=w.chain_id, address=w.address, label=w.label,
        is_smart_money=w.is_smart_money, smart_score=w.smart_score,
        sample_size=w.sample_size, is_monitored=w.is_monitored,
        source=w.source, identity_confidence=w.identity_confidence,
        last_activity_at=w.last_activity_at,
    )


@router.patch("/{wallet_id}", response_model=WalletOut)
async def update_wallet(
    wallet_id: int,
    body: WalletPatch,
    session: AsyncSession = Depends(get_session),
):
    w = await session.get(Wallet, wallet_id)
    if w is None:
        raise HTTPException(404, "wallet não encontrada")
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(w, field, value)
    await session.commit()
    return WalletOut(
        id=w.id, chain_id=w.chain_id, address=w.address, label=w.label,
        is_smart_money=w.is_smart_money, smart_score=w.smart_score,
        sample_size=w.sample_size, is_monitored=w.is_monitored,
        source=w.source, identity_confidence=w.identity_confidence,
        last_activity_at=w.last_activity_at,
    )


@router.get("/{wallet_id}/transactions", response_model=list[WalletTxOut])
async def wallet_transactions(
    wallet_id: int,
    session: AsyncSession = Depends(get_session),
    limit: int = Query(200, le=1000),
):
    rows = (
        await session.execute(
            select(WalletTransaction)
            .where(WalletTransaction.wallet_id == wallet_id)
            .order_by(WalletTransaction.block_timestamp.desc())
            .limit(limit)
        )
    ).scalars().all()
    return rows


@router.post("/{wallet_id}/sync")
async def sync_wallet(
    wallet_id: int,
    days: int = Query(30, ge=1, le=365),
    session: AsyncSession = Depends(get_session),
):
    """Dispara backfill histórico da wallet (roda em background)."""
    w = await session.get(Wallet, wallet_id)
    if w is None:
        raise HTTPException(404, "wallet não encontrada")
    if w.chain_id != "solana":
        raise HTTPException(
            400, "sync histórico disponível só para Solana (Helius)"
        )
    from app.wallet_intel.service import sync_wallet_history
    from app.workers.runner import registry

    asyncio.create_task(
        sync_wallet_history(registry.helius, wallet_id, days=days)
    )
    return {"started": True, "wallet_id": wallet_id, "days": days}
