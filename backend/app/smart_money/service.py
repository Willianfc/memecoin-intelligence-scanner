"""Smart Money Intelligence (seção 11).

Constrói base própria de carteiras a partir de transações observadas.
Calcula performance real (PnL realizado FIFO por token) e qualifica
carteiras SOMENTE com amostras suficientes.
"""

from datetime import timedelta

from sqlalchemy import func, select

from app.core.clock import utcnow
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.market import Transaction
from app.models.token import Token
from app.models.wallet import (
    Wallet, WalletPerformance, WalletPosition, WalletTransaction,
)

log = get_logger("smart_money")

MIN_TRADES_FOR_QUALIFICATION = 5
MIN_WIN_RATE = 0.5
MIN_PROFIT_FACTOR = 1.3


async def upsert_wallet(session, chain_id: str, address: str) -> Wallet:
    w = (
        await session.execute(
            select(Wallet).where(
                Wallet.chain_id == chain_id, Wallet.address == address
            )
        )
    ).scalar_one_or_none()
    if w is None:
        w = Wallet(
            chain_id=chain_id,
            address=address,
            first_seen_at=utcnow(),
        )
        session.add(w)
        await session.flush()
    return w


async def ingest_transactions_to_wallets() -> dict:
    """Converte transactions recentes em wallet_transactions + posições."""
    processed = 0
    async with SessionLocal() as session:
        # transactions sem wallet_transaction correspondente
        subq = select(WalletTransaction.transaction_id)
        txs = (
            (
                await session.execute(
                    select(Transaction)
                    .where(
                        Transaction.maker_address.isnot(None),
                        ~Transaction.id.in_(subq),
                    )
                    .order_by(Transaction.block_timestamp.desc())
                    .limit(1000)
                )
            )
            .scalars().all()
        )

        for tx in txs:
            # chain real via token — resolve ANTES do upsert para não violar
            # a constraint UNIQUE (chain_id, address)
            token = await session.get(Token, tx.token_id)
            chain_id = token.chain_id if token else "unknown"
            wallet = await upsert_wallet(session, chain_id, tx.maker_address)
            session.add(
                WalletTransaction(
                    wallet_id=wallet.id,
                    token_id=tx.token_id,
                    transaction_id=tx.id,
                    side=tx.side,
                    amount_usd=tx.amount_usd,
                    price_usd=tx.price_usd,
                    block_timestamp=tx.block_timestamp,
                )
            )
            wallet.last_activity_at = tx.block_timestamp
            await _update_position(session, wallet.id, tx)
            processed += 1
        await session.commit()
    return {"processed": processed}


async def _update_position(session, wallet_id: int, tx: Transaction) -> None:
    """Atualiza posição FIFO agregada da carteira no token."""
    pos = (
        await session.execute(
            select(WalletPosition).where(
                WalletPosition.wallet_id == wallet_id,
                WalletPosition.token_id == tx.token_id,
            )
        )
    ).scalar_one_or_none()
    amount = tx.amount_usd or 0.0
    if pos is None:
        if tx.side != "buy":
            return  # venda sem posição registrada — ignora para PnL
        pos = WalletPosition(
            wallet_id=wallet_id,
            token_id=tx.token_id,
            total_bought_usd=amount,
            opened_at=tx.block_timestamp,
        )
        session.add(pos)
        # autoflush está desligado — flush explícito para o select da
        # próxima transação do mesmo wallet/token enxergar a posição
        await session.flush()
        return
    if tx.side == "buy":
        pos.total_bought_usd += amount
    else:
        pos.total_sold_usd += amount
        # PnL realizado proporcional (método custo médio)
        if pos.total_bought_usd > 0:
            fraction_sold = min(1.0, pos.total_sold_usd / (
                pos.total_bought_usd + pos.total_sold_usd
            ))
            cost_basis = pos.total_bought_usd * fraction_sold
            realized = pos.total_sold_usd - cost_basis
            pos.realized_pnl_usd = realized
            if pos.total_sold_usd >= pos.total_bought_usd:
                pos.is_closed = True
                pos.closed_at = tx.block_timestamp


async def recompute_wallet_performance() -> dict:
    """Recalcula métricas agregadas e qualifica smart money."""
    updated = 0
    async with SessionLocal() as session:
        wallets = (await session.execute(select(Wallet))).scalars().all()
        for w in wallets:
            positions = (
                (
                    await session.execute(
                        select(WalletPosition).where(
                            WalletPosition.wallet_id == w.id,
                            WalletPosition.is_closed.is_(True),
                            WalletPosition.realized_pnl_usd.isnot(None),
                        )
                    )
                )
                .scalars().all()
            )
            closed = len(positions)
            w.sample_size = closed
            if closed == 0:
                continue

            wins = [p for p in positions if (p.realized_pnl_usd or 0) > 0]
            losses = [p for p in positions if (p.realized_pnl_usd or 0) <= 0]
            gross_win = sum(p.realized_pnl_usd for p in wins)
            gross_loss = abs(sum(p.realized_pnl_usd for p in losses))
            total_pnl = sum(p.realized_pnl_usd or 0 for p in positions)
            win_rate = len(wins) / closed
            pf = (gross_win / gross_loss) if gross_loss > 0 else (
                99.0 if gross_win > 0 else None
            )
            volume = sum(p.total_bought_usd for p in positions)
            holds = [
                (p.closed_at - p.opened_at).total_seconds() / 60
                for p in positions if p.closed_at and p.opened_at
            ]

            perf = (
                await session.execute(
                    select(WalletPerformance).where(
                        WalletPerformance.wallet_id == w.id
                    )
                )
            ).scalar_one_or_none()
            if perf is None:
                perf = WalletPerformance(wallet_id=w.id)
                session.add(perf)

            perf.closed_trades = closed
            perf.realized_pnl_usd = total_pnl
            perf.win_rate = win_rate
            perf.profit_factor = pf
            perf.roi_pct = (total_pnl / volume * 100) if volume > 0 else None
            perf.avg_hold_minutes = (
                sum(holds) / len(holds) if holds else None
            )
            perf.avg_win_usd = (gross_win / len(wins)) if wins else None
            perf.avg_loss_usd = (gross_loss / len(losses)) if losses else None
            perf.volume_traded_usd = volume
            perf.updated_at = utcnow()

            # Qualificação — só com amostras suficientes
            qualified = (
                closed >= MIN_TRADES_FOR_QUALIFICATION
                and win_rate >= MIN_WIN_RATE
                and (pf or 0) >= MIN_PROFIT_FACTOR
                and total_pnl > 0
            )
            w.is_smart_money = qualified
            w.smart_score = (
                round(min(100, (pf or 0) * 20 + win_rate * 40), 1)
                if qualified else None
            )
            updated += 1
        await session.commit()
    return {"updated": updated}


async def update_token_smart_counts() -> int:
    """Atualiza smart_money_count nos tokens (últimas 24h)."""
    cutoff = utcnow() - timedelta(hours=24)
    updated = 0
    async with SessionLocal() as session:
        rows = (
            await session.execute(
                select(
                    WalletTransaction.token_id,
                    func.count(func.distinct(WalletTransaction.wallet_id)),
                )
                .join(Wallet, Wallet.id == WalletTransaction.wallet_id)
                .where(
                    Wallet.is_smart_money.is_(True),
                    WalletTransaction.side == "buy",
                    WalletTransaction.block_timestamp >= cutoff,
                )
                .group_by(WalletTransaction.token_id)
            )
        ).all()
        for token_id, count in rows:
            token = await session.get(Token, token_id)
            if token:
                token.smart_money_count = count
                updated += 1
        await session.commit()
    return updated
