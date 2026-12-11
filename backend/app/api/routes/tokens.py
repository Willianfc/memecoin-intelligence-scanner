"""Endpoints de tokens — listagem, oportunidades, detalhe, histórico."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utcnow
from app.core.database import get_session
from app.models.market import Candle, TokenSnapshot
from app.models.scoring import OpportunityScore
from app.models.strategy import Strategy, StrategySignal
from app.models.token import Token, TokenPair
from app.schemas.api import (
    CandleOut, OpportunityRow, SnapshotOut, TokenListItem,
)

router = APIRouter(prefix="/tokens", tags=["tokens"])

EXPLORER_TX = {
    "solana": ("https://solscan.io/token/", "solana"),
    "base": ("https://basescan.org/token/", "base"),
    "bsc": ("https://bscscan.com/token/", "bsc"),
    "eth": ("https://etherscan.io/token/", "ethereum"),
    "avax": ("https://snowtrace.io/token/", "avalanche"),
    "arbitrum": ("https://arbiscan.io/token/", "arbitrum"),
    "polygon_pos": ("https://polygonscan.com/token/", "polygon"),
}


def _urls(chain_id: str, address: str, pair_address: str | None) -> tuple[str | None, str | None]:
    dex_url = (
        f"https://dexscreener.com/{EXPLORER_TX.get(chain_id, ('', ''))[1]}/{pair_address}"
        if pair_address else None
    )
    exp_base = EXPLORER_TX.get(chain_id)
    exp_url = f"{exp_base[0]}{address}" if exp_base else None
    return dex_url, exp_url


def _age_minutes(token: Token) -> float | None:
    ref = token.pair_created_at or token.discovered_at
    if ref is None:
        return None
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    return (utcnow() - ref).total_seconds() / 60


async def _to_list_item(session: AsyncSession, token: Token) -> TokenListItem:
    pair = (
        await session.execute(
            select(TokenPair).where(
                TokenPair.token_id == token.id, TokenPair.is_primary.is_(True)
            )
        )
    ).scalar_one_or_none()
    dex_url, exp_url = _urls(
        token.chain_id, token.address,
        pair.pair_address if pair else None,
    )
    return TokenListItem(
        id=token.id, chain_id=token.chain_id, address=token.address,
        name=token.name, symbol=token.symbol, image_url=token.image_url,
        discovered_at=token.discovered_at,
        pair_created_at=token.pair_created_at,
        age_minutes=_age_minutes(token),
        last_price_usd=token.last_price_usd,
        last_market_cap=token.last_market_cap,
        last_liquidity_usd=token.last_liquidity_usd,
        last_volume_24h=token.last_volume_24h,
        last_opportunity_score=token.last_opportunity_score,
        last_data_confidence=token.last_data_confidence,
        security_status=token.security_status,
        smart_money_count=token.smart_money_count,
        collect_priority=token.collect_priority,
        dex_id=pair.dex_id if pair else None,
        pair_address=pair.pair_address if pair else None,
        dexscreener_url=dex_url,
        explorer_url=exp_url,
    )


@router.get("", response_model=list[TokenListItem])
async def list_tokens(
    session: AsyncSession = Depends(get_session),
    chain: str | None = None,
    min_score: float | None = None,
    security_status: str | None = None,
    order_by: str = Query("score", pattern="^(score|discovered|mcap|liquidity|priority)$"),
    limit: int = Query(100, le=500),
    offset: int = 0,
):
    q = select(Token).where(Token.is_active.is_(True))
    if chain:
        q = q.where(Token.chain_id == chain)
    if min_score is not None:
        q = q.where(Token.last_opportunity_score >= min_score)
    if security_status:
        q = q.where(Token.security_status == security_status)

    order_map = {
        "score": Token.last_opportunity_score.desc().nullslast(),
        "discovered": Token.discovered_at.desc(),
        "mcap": Token.last_market_cap.desc().nullslast(),
        "liquidity": Token.last_liquidity_usd.desc().nullslast(),
        "priority": Token.collect_priority.desc(),
    }
    q = q.order_by(order_map[order_by]).limit(limit).offset(offset)
    tokens = (await session.execute(q)).scalars().all()
    return [await _to_list_item(session, t) for t in tokens]


@router.get("/opportunities", response_model=list[OpportunityRow])
async def opportunities(
    session: AsyncSession = Depends(get_session),
    chain: str | None = None,
    min_score: float = 0,
    limit: int = Query(100, le=500),
):
    """Tabela principal do scanner — tokens ordenados por score ajustado."""
    q = (
        select(Token)
        .where(
            Token.is_active.is_(True),
            Token.last_opportunity_score.isnot(None),
            Token.last_opportunity_score >= min_score,
        )
        .order_by(Token.last_opportunity_score.desc())
        .limit(limit)
    )
    if chain:
        q = q.where(Token.chain_id == chain)
    tokens = (await session.execute(q)).scalars().all()

    rows: list[OpportunityRow] = []
    for token in tokens:
        item = await _to_list_item(session, token)
        snap = (
            await session.execute(
                select(TokenSnapshot)
                .where(TokenSnapshot.token_id == token.id)
                .order_by(TokenSnapshot.collected_at.desc())
                .limit(14)
            )
        ).scalars().all()

        latest = snap[0] if snap else None
        prev_vols = [s.volume_m5 for s in snap[1:13] if s.volume_m5 is not None]
        av = None
        if latest and latest.volume_m5 is not None and len(prev_vols) >= 3:
            mean_prev = sum(prev_vols) / len(prev_vols)
            if mean_prev > 0:
                av = latest.volume_m5 / mean_prev

        pc = None
        if latest and latest.buys_m5 is not None and latest.sells_m5 is not None:
            total = latest.buys_m5 + latest.sells_m5
            if total > 0:
                pc = latest.buys_m5 / total

        # sinal mais recente
        sig = (
            await session.execute(
                select(Strategy.name)
                .join(StrategySignal, StrategySignal.strategy_id == Strategy.id)
                .where(
                    StrategySignal.token_id == token.id,
                    StrategySignal.signal_type == "entry",
                )
                .order_by(StrategySignal.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()

        score_row = (
            await session.execute(
                select(OpportunityScore)
                .where(OpportunityScore.token_id == token.id)
                .order_by(OpportunityScore.calculated_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()

        rows.append(
            OpportunityRow(
                **item.model_dump(),
                volume_m5=latest.volume_m5 if latest else None,
                volume_h1=latest.volume_h1 if latest else None,
                volume_acceleration=av,
                buy_pressure=pc,
                buy_pressure_is_approx=True,
                price_change_m5=latest.price_change_m5 if latest else None,
                price_change_h1=latest.price_change_h1 if latest else None,
                price_change_24h=latest.price_change_24h if latest else None,
                score_classification=(
                    score_row.classification if score_row else None
                ),
                strategy_signal=sig,
            )
        )
    return rows


@router.get("/new", response_model=list[TokenListItem])
async def new_tokens(
    session: AsyncSession = Depends(get_session),
    hours: int = Query(24, le=168),
    limit: int = Query(100, le=500),
):
    cutoff = utcnow() - timedelta(hours=hours)
    q = (
        select(Token)
        .where(Token.is_active.is_(True), Token.discovered_at >= cutoff)
        .order_by(Token.discovered_at.desc())
        .limit(limit)
    )
    tokens = (await session.execute(q)).scalars().all()
    return [await _to_list_item(session, t) for t in tokens]


@router.get("/{token_id}")
async def token_detail(
    token_id: int, session: AsyncSession = Depends(get_session)
):
    token = await session.get(Token, token_id)
    if not token:
        raise HTTPException(404, "token não encontrado")
    item = await _to_list_item(session, token)

    score = (
        await session.execute(
            select(OpportunityScore)
            .where(OpportunityScore.token_id == token.id)
            .order_by(OpportunityScore.calculated_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    pairs = (
        await session.execute(
            select(TokenPair).where(TokenPair.token_id == token.id)
        )
    ).scalars().all()

    from app.models.security import SecurityCheck
    sec = (
        await session.execute(
            select(SecurityCheck)
            .where(SecurityCheck.token_id == token.id)
            .order_by(SecurityCheck.checked_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    signals = (
        await session.execute(
            select(StrategySignal)
            .where(StrategySignal.token_id == token.id)
            .order_by(StrategySignal.created_at.desc())
            .limit(20)
        )
    ).scalars().all()

    return {
        "token": item,
        "score": score,
        "security": sec,
        "pairs": [
            {
                "pair_address": p.pair_address,
                "dex_id": p.dex_id,
                "liquidity_usd": p.liquidity_usd,
                "is_primary": p.is_primary,
                "url": p.url,
            }
            for p in pairs
        ],
        "signals": signals,
    }


@router.get("/{token_id}/snapshots", response_model=list[SnapshotOut])
async def token_snapshots(
    token_id: int,
    session: AsyncSession = Depends(get_session),
    hours: int = Query(24, le=720),
    limit: int = Query(500, le=5000),
):
    cutoff = utcnow() - timedelta(hours=hours)
    rows = (
        await session.execute(
            select(TokenSnapshot)
            .where(
                TokenSnapshot.token_id == token_id,
                TokenSnapshot.collected_at >= cutoff,
            )
            .order_by(TokenSnapshot.collected_at.asc())
            .limit(limit)
        )
    ).scalars().all()
    return rows


@router.get("/{token_id}/candles", response_model=list[CandleOut])
async def token_candles(
    token_id: int,
    session: AsyncSession = Depends(get_session),
    timeframe: str = Query("minute"),
    limit: int = Query(500, le=2000),
):
    rows = (
        await session.execute(
            select(Candle)
            .where(Candle.token_id == token_id, Candle.timeframe == timeframe)
            .order_by(Candle.ts.asc())
            .limit(limit)
        )
    ).scalars().all()
    return rows


@router.get("/{token_id}/score-history", response_model=list[dict])
async def token_score_history(
    token_id: int,
    session: AsyncSession = Depends(get_session),
    limit: int = Query(200, le=1000),
):
    rows = (
        await session.execute(
            select(OpportunityScore)
            .where(OpportunityScore.token_id == token_id)
            .order_by(OpportunityScore.calculated_at.asc())
            .limit(limit)
        )
    ).scalars().all()
    return [
        {
            "ts": r.calculated_at,
            "score": r.score,
            "adjusted_score": r.adjusted_score,
            "data_confidence": r.data_confidence,
        }
        for r in rows
    ]
