"""Extrator de features por token — insumo único para score e estratégias.

Monta um TokenFeatures consolidado a partir de:
- últimos snapshots (preço/vol/liq/txns)
- transações reais (fluxo USD, makers únicos) quando disponíveis
- candles (técnicos)
- holders, segurança, smart money
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utcnow
from app.indicators import metrics
from app.indicators.technical import compute_technical_indicators
from app.models.market import Candle, TokenSnapshot, Transaction
from app.models.security import SecurityCheck
from app.models.token import Token, TokenHolder, TokenPair
from app.models.wallet import WalletTransaction, Wallet


@dataclass
class TokenFeatures:
    token_id: int
    chain_id: str
    address: str
    symbol: str | None = None
    name: str | None = None
    websites: list | None = None
    socials: dict | None = None
    age_minutes: float | None = None

    # snapshot mais recente
    price_usd: float | None = None
    market_cap: float | None = None
    fdv: float | None = None
    liquidity_usd: float | None = None
    volume_m5: float | None = None
    volume_h1: float | None = None
    volume_24h: float | None = None
    buys_m5: int | None = None
    sells_m5: int | None = None
    buys_h1: int | None = None
    sells_h1: int | None = None
    price_change_m5: float | None = None
    price_change_h1: float | None = None
    price_change_h6: float | None = None
    price_change_24h: float | None = None
    last_snapshot_at: datetime | None = None

    # indicadores calculados
    vmc: float | None = None
    lmc: float | None = None
    volume_acceleration: float | None = None
    volume_accel_class: str | None = None
    buy_pressure_usd: float | None = None        # exato (trades GT)
    buy_pressure_approx: float | None = None     # por contagem
    buy_pressure_used: float | None = None
    buy_pressure_is_approx: bool = True
    net_flow_m5_usd: float | None = None
    net_flow_h1_usd: float | None = None
    unique_buyers_m5: int | None = None
    unique_buyers_prev_m5: int | None = None
    buyer_growth: float | None = None
    unique_traders_h1: int | None = None
    transactions_h1: int | None = None
    transactions_per_trader: float | None = None
    holder_growth_h1: float | None = None
    holders_count: int | None = None
    top10_holders_pct: float | None = None
    smart_money_count: int | None = None
    security_status: str | None = None
    security_score: float | None = None
    technicals: dict[str, Any] = field(default_factory=dict)

    # derivados para estratégias
    sideways_prior: bool | None = None
    prior_correction_pct: float | None = None
    recent_smart_buys_1h: int | None = None


WINDOW_5M = timedelta(minutes=5)
WINDOW_1H = timedelta(hours=1)


async def build_token_features(
    session: AsyncSession, token: Token
) -> TokenFeatures:
    now = utcnow()
    f = TokenFeatures(
        token_id=token.id,
        chain_id=token.chain_id,
        address=token.address,
        symbol=token.symbol,
        name=token.name,
        websites=token.websites,
        socials=token.socials,
    )
    if token.pair_created_at:
        f.age_minutes = (now - token.pair_created_at).total_seconds() / 60
    elif token.discovered_at:
        f.age_minutes = (now - token.discovered_at).total_seconds() / 60

    # ---- últimos snapshots (janela ~1h para aceleração) ----
    snaps = (
        (
            await session.execute(
                select(TokenSnapshot)
                .where(TokenSnapshot.token_id == token.id)
                .order_by(TokenSnapshot.collected_at.desc())
                .limit(15)
            )
        )
        .scalars()
        .all()
    )
    latest = snaps[0] if snaps else None
    if latest:
        f.price_usd = latest.price_usd
        f.market_cap = latest.market_cap
        f.fdv = latest.fdv
        f.liquidity_usd = latest.liquidity_usd
        f.volume_m5 = latest.volume_m5
        f.volume_h1 = latest.volume_h1
        f.volume_24h = latest.volume_24h
        f.buys_m5 = latest.buys_m5
        f.sells_m5 = latest.sells_m5
        f.buys_h1 = latest.buys_h1
        f.sells_h1 = latest.sells_h1
        f.price_change_m5 = latest.price_change_m5
        f.price_change_h1 = latest.price_change_h1
        f.price_change_h6 = latest.price_change_h6
        f.price_change_24h = latest.price_change_24h
        f.last_snapshot_at = latest.collected_at

        # Aceleração: volume_m5 atual vs média dos snapshots anteriores
        prev_vols = [s.volume_m5 for s in snaps[1:13] if s.volume_m5 is not None]
        f.volume_acceleration = metrics.volume_acceleration(
            latest.volume_m5, prev_vols
        )
        from app.indicators.metrics import classify_volume_acceleration
        f.volume_accel_class = classify_volume_acceleration(f.volume_acceleration)

    f.vmc = metrics.volume_mcap_ratio(f.volume_24h, f.market_cap)
    f.lmc = metrics.liquidity_mcap_ratio(f.liquidity_usd, f.market_cap)

    # ---- fluxo USD real via transações (GeckoTerminal) ----
    cutoff_5m = now - WINDOW_5M
    cutoff_10m = now - 2 * WINDOW_5M
    cutoff_1h = now - WINDOW_1H
    tx_rows = (
        (
            await session.execute(
                select(Transaction)
                .where(
                    Transaction.token_id == token.id,
                    Transaction.block_timestamp >= cutoff_1h,
                )
            )
        )
        .scalars()
        .all()
    )
    if tx_rows:
        buy_usd_5m = sum(
            t.amount_usd or 0 for t in tx_rows
            if t.side == "buy" and t.block_timestamp >= cutoff_5m
        )
        sell_usd_5m = sum(
            t.amount_usd or 0 for t in tx_rows
            if t.side == "sell" and t.block_timestamp >= cutoff_5m
        )
        buy_usd_1h = sum(t.amount_usd or 0 for t in tx_rows if t.side == "buy")
        sell_usd_1h = sum(t.amount_usd or 0 for t in tx_rows if t.side == "sell")

        has_usd = any(t.amount_usd is not None for t in tx_rows)
        if has_usd:
            f.buy_pressure_usd = metrics.buy_pressure_usd(buy_usd_5m, sell_usd_5m)
            f.net_flow_m5_usd = metrics.net_flow_usd(buy_usd_5m, sell_usd_5m)
            f.net_flow_h1_usd = metrics.net_flow_usd(buy_usd_1h, sell_usd_1h)

        buyers_now = {
            t.maker_address for t in tx_rows
            if t.side == "buy" and t.maker_address and t.block_timestamp >= cutoff_5m
        }
        buyers_prev = {
            t.maker_address for t in tx_rows
            if t.side == "buy" and t.maker_address
            and cutoff_10m <= t.block_timestamp < cutoff_5m
        }
        f.unique_buyers_m5 = len(buyers_now) if buyers_now else 0
        f.unique_buyers_prev_m5 = len(buyers_prev) if buyers_prev else 0
        f.buyer_growth = metrics.buyer_growth(
            f.unique_buyers_m5, f.unique_buyers_prev_m5
        )
        makers = {t.maker_address for t in tx_rows if t.maker_address}
        f.unique_traders_h1 = len(makers)
        f.transactions_h1 = len(tx_rows)
        f.transactions_per_trader = metrics.transactions_per_trader(
            f.transactions_h1, f.unique_traders_h1
        )

    # pressão usada: exata se existir, senão aproximação por contagem (m5)
    f.buy_pressure_approx = metrics.buy_pressure_count_approx(f.buys_m5, f.sells_m5)
    if f.buy_pressure_usd is not None:
        f.buy_pressure_used = f.buy_pressure_usd
        f.buy_pressure_is_approx = False
    else:
        f.buy_pressure_used = f.buy_pressure_approx
        f.buy_pressure_is_approx = True

    # ---- holders ----
    holder_rows = (
        (
            await session.execute(
                select(TokenHolder)
                .where(TokenHolder.token_id == token.id)
                .order_by(TokenHolder.collected_at.desc())
                .limit(2)
            )
        )
        .scalars()
        .all()
    )
    if holder_rows:
        f.holders_count = holder_rows[0].holders_count
        f.top10_holders_pct = holder_rows[0].top10_pct
        if len(holder_rows) > 1:
            f.holder_growth_h1 = metrics.holder_growth(
                holder_rows[0].holders_count, holder_rows[1].holders_count
            )

    # ---- segurança (última verificação) ----
    sec = (
        (
            await session.execute(
                select(SecurityCheck)
                .where(SecurityCheck.token_id == token.id)
                .order_by(SecurityCheck.checked_at.desc())
                .limit(1)
            )
        )
        .scalars()
        .first()
    )
    if sec:
        f.security_status = sec.status
        f.security_score = sec.score
    else:
        f.security_status = token.security_status

    # ---- smart money: compras de carteiras qualificadas na última hora ----
    smart_buys = (
        await session.execute(
            select(func.count(func.distinct(WalletTransaction.wallet_id)))
            .join(Wallet, Wallet.id == WalletTransaction.wallet_id)
            .where(
                WalletTransaction.token_id == token.id,
                WalletTransaction.side == "buy",
                Wallet.is_smart_money.is_(True),
                WalletTransaction.block_timestamp >= cutoff_1h,
            )
        )
    ).scalar() or 0
    f.recent_smart_buys_1h = smart_buys
    f.smart_money_count = smart_buys if smart_buys > 0 else token.smart_money_count

    # ---- técnicos (candles minute) ----
    candles = (
        (
            await session.execute(
                select(Candle)
                .where(
                    Candle.token_id == token.id, Candle.timeframe == "minute"
                )
                .order_by(Candle.ts.desc())
                .limit(120)
            )
        )
        .scalars()
        .all()
    )
    candle_dicts = [
        {"ts": c.ts, "open": c.open, "high": c.high, "low": c.low,
         "close": c.close, "volume_usd": c.volume_usd}
        for c in reversed(candles)
    ]
    f.technicals = compute_technical_indicators(candle_dicts)

    # ---- derivados p/ estratégias ----
    _derive(f, snaps)
    return f


def _derive(f: TokenFeatures, snaps: list[TokenSnapshot]) -> None:
    """Derivados: lateralização prévia, correção prévia (drawdown desde máxima)."""
    # Lateralização: desvio de price_change_1h pequeno nos últimos snapshots
    changes = [
        abs(s.price_change_h1) for s in snaps[1:6] if s.price_change_h1 is not None
    ]
    if len(changes) >= 3:
        f.sideways_prior = (sum(changes) / len(changes)) < 10.0

    # Correção prévia: queda do preço atual vs máxima histórica vista em snaps
    prices = [s.price_usd for s in snaps if s.price_usd is not None]
    if f.price_usd and prices:
        peak = max(prices)
        if peak > 0:
            f.prior_correction_pct = (peak - f.price_usd) / peak * 100
