"""Paper Trading Engine — gerencia contas, posições e gestão de risco.

DADOS REAIS: preço e liquidez vêm dos snapshots coletados ao vivo.
DINHEIRO VIRTUAL: saldos não representam fundos reais.
"""

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utcnow
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.paper import (
    PaperAccount, PaperOrder, PaperPosition, PaperTrade,
)
from app.models.strategy import Strategy, StrategySignal
from app.models.token import Token
from app.paper_trading.execution import ExecutionParams, simulate_execution

log = get_logger("paper_trading")


def default_execution_params() -> ExecutionParams:
    return ExecutionParams(
        fee_pct=settings.paper_fee_pct,
        base_slippage_pct=settings.paper_base_slippage_pct,
    )


async def ensure_accounts(session: AsyncSession) -> list[PaperAccount]:
    """Garante uma conta virtual por estratégia ativa."""
    strategies = (
        (await session.execute(select(Strategy).where(Strategy.enabled.is_(True))))
        .scalars().all()
    )
    accounts: list[PaperAccount] = []
    for s in strategies:
        acc = (
            await session.execute(
                select(PaperAccount).where(
                    PaperAccount.strategy_id == s.id,
                    PaperAccount.is_experimental.is_(False),
                )
            )
        ).scalars().first()
        if acc is None:
            acc = PaperAccount(
                strategy_id=s.id,
                name=f"Conta — {s.name}",
                starting_balance_usd=settings.paper_starting_balance_usd,
                balance_usd=settings.paper_starting_balance_usd,
                created_at=utcnow(),
            )
            session.add(acc)
            await session.flush()
        accounts.append(acc)
    return accounts


async def open_position(
    session: AsyncSession,
    signal: StrategySignal,
    token: Token,
) -> PaperPosition | None:
    """Abre posição a partir de um sinal. Aplica limites de risco."""
    account = (
        await session.execute(
            select(PaperAccount).where(
                PaperAccount.strategy_id == signal.strategy_id,
                PaperAccount.is_experimental.is_(False),
            )
        )
    ).scalars().first()
    if account is None:
        return None

    # --- Limites de risco ---
    open_count = (
        await session.execute(
            select(func.count(PaperPosition.id)).where(
                PaperPosition.account_id == account.id,
                PaperPosition.status == "open",
            )
        )
    ).scalar() or 0
    if open_count >= settings.paper_max_open_positions:
        log.info("paper_skip_max_positions", account=account.id)
        return None

    # Posição já aberta nesse token pela conta?
    existing = (
        await session.execute(
            select(PaperPosition.id).where(
                PaperPosition.account_id == account.id,
                PaperPosition.token_id == token.id,
                PaperPosition.status == "open",
            )
        )
    ).scalar_one_or_none()
    if existing:
        return None

    # Perda diária
    today = utcnow() - timedelta(hours=24)
    daily_loss = abs(
        (
            await session.execute(
                select(func.coalesce(func.sum(PaperTrade.pnl_usd), 0.0)).where(
                    PaperTrade.account_id == account.id,
                    PaperTrade.closed_at >= today,
                    PaperTrade.pnl_usd < 0,
                )
            )
        ).scalar() or 0.0
    )
    if daily_loss >= settings.paper_max_daily_loss_usd:
        log.info("paper_skip_daily_loss", account=account.id, loss=daily_loss)
        return None

    size = min(settings.paper_position_size_usd, account.balance_usd)
    if size <= 0:
        return None

    # --- Execução simulada com dados reais ---
    price = token.last_price_usd
    liquidity = token.last_liquidity_usd
    result = simulate_execution(
        side="buy",
        requested_usd=size,
        reference_price=price,
        liquidity_usd=liquidity,
        params=default_execution_params(),
    )

    order = PaperOrder(
        account_id=account.id,
        token_id=token.id,
        side="buy",
        requested_usd=size,
        filled_usd=result.filled_usd,
        price_usd=result.executed_price,
        status="filled" if result.success else "failed",
        failure_reason=result.failure_reason,
        simulated_latency_ms=result.latency_ms,
        created_at=utcnow(),
    )
    session.add(order)

    if not result.success:
        log.info(
            "paper_buy_failed", token=token.symbol,
            reason=result.failure_reason,
        )
        return None

    quantity = (result.filled_usd or 0) / (result.executed_price or 1)
    position = PaperPosition(
        account_id=account.id,
        token_id=token.id,
        strategy_id=signal.strategy_id,
        status="open",
        entry_price_usd=result.executed_price,
        entry_value_usd=size,
        quantity=quantity,
        remaining_quantity=quantity,
        entry_fees_usd=result.fee_usd or 0,
        entry_slippage_pct=result.slippage_pct,
        current_price_usd=result.executed_price,
        peak_price_usd=result.executed_price,
        stop_loss_pct=settings.paper_stop_loss_pct,
        take_profits=[
            settings.paper_take_profit_1_pct,
            settings.paper_take_profit_2_pct,
            settings.paper_take_profit_3_pct,
        ],
        trailing_stop_pct=settings.paper_trailing_stop_pct,
        tp_hits=[],
        max_hold_until=utcnow() + timedelta(hours=settings.paper_max_hold_hours),
        signal_id=signal.id,
        opened_at=utcnow(),
    )
    session.add(position)
    await session.flush()
    order.position_id = position.id

    account.balance_usd -= size
    account.open_positions_value_usd += size
    signal.acted_on = True

    log.info(
        "paper_position_opened",
        token=token.symbol, strategy=signal.strategy_id,
        price=result.executed_price, slippage=result.slippage_pct,
    )
    return position


async def _close_position(
    session: AsyncSession,
    position: PaperPosition,
    account: PaperAccount,
    reason: str,
    sell_fraction: float = 1.0,
    reference_price: float | None = None,
    liquidity_usd: float | None = None,
) -> None:
    """Fecha (total ou parcial) uma posição com execução simulada."""
    qty = (position.remaining_quantity or 0) * sell_fraction
    if qty <= 0:
        return

    gross_usd = qty * (reference_price or position.current_price_usd or 0)
    result = simulate_execution(
        side="sell",
        requested_usd=gross_usd,
        reference_price=reference_price or position.current_price_usd,
        liquidity_usd=liquidity_usd,
        params=default_execution_params(),
    )

    session.add(
        PaperOrder(
            position_id=position.id,
            account_id=account.id,
            token_id=position.token_id,
            side="sell",
            requested_usd=gross_usd,
            filled_usd=result.filled_usd,
            price_usd=result.executed_price,
            status="filled" if result.success else "failed",
            failure_reason=result.failure_reason,
            simulated_latency_ms=result.latency_ms,
            created_at=utcnow(),
        )
    )

    if not result.success:
        # Liquidez sumiu: se posição totalmente ilíquida, marca perda realista
        if liquidity_usd is None or liquidity_usd < 1_000:
            position.remaining_quantity = 0
            position.realized_pnl_usd = -(position.entry_value_usd or 0)
            position.status = "closed"
            position.close_reason = "liquidity_gone_total_loss"
            position.closed_at = utcnow()
            account.realized_pnl_usd += position.realized_pnl_usd
            session.add(
                PaperTrade(
                    account_id=account.id,
                    position_id=position.id,
                    token_id=position.token_id,
                    strategy_id=position.strategy_id,
                    entry_price_usd=position.entry_price_usd,
                    exit_price_usd=0.0,
                    invested_usd=position.entry_value_usd,
                    returned_usd=0.0,
                    pnl_usd=-position.entry_value_usd,
                    pnl_pct=-100.0,
                    total_fees_usd=position.entry_fees_usd,
                    hold_minutes=(
                        utcnow() - position.opened_at
                    ).total_seconds() / 60,
                    close_reason="liquidity_gone_total_loss",
                    mfe_pct=position.peak_price_usd and position.entry_price_usd
                    and (position.peak_price_usd / position.entry_price_usd - 1) * 100,
                    closed_at=utcnow(),
                )
            )
            log.warning("paper_total_loss_no_liquidity", position=position.id)
        return

    returned = result.filled_usd or 0
    cost_basis = position.entry_value_usd * sell_fraction
    pnl = returned - cost_basis

    position.remaining_quantity = (position.remaining_quantity or 0) - qty
    position.realized_pnl_usd = (position.realized_pnl_usd or 0) + pnl
    account.balance_usd += returned
    account.realized_pnl_usd += pnl

    if position.remaining_quantity <= 1e-12:
        position.status = "closed"
        position.close_reason = reason
        position.exit_price_usd = result.executed_price
        position.closed_at = utcnow()
        account.open_positions_value_usd = max(
            0.0, account.open_positions_value_usd - cost_basis
        )
        session.add(
            PaperTrade(
                account_id=account.id,
                position_id=position.id,
                token_id=position.token_id,
                strategy_id=position.strategy_id,
                entry_price_usd=position.entry_price_usd,
                exit_price_usd=result.executed_price,
                invested_usd=cost_basis,
                returned_usd=returned,
                pnl_usd=pnl,
                pnl_pct=(pnl / cost_basis * 100) if cost_basis else None,
                total_fees_usd=position.entry_fees_usd + (result.fee_usd or 0),
                hold_minutes=(utcnow() - position.opened_at).total_seconds() / 60,
                close_reason=reason,
                mfe_pct=(
                    (position.peak_price_usd / position.entry_price_usd - 1) * 100
                    if position.peak_price_usd and position.entry_price_usd else None
                ),
                closed_at=utcnow(),
            )
        )
    else:
        # Parcial — registra TP hit
        tp_hits = position.tp_hits or []
        tp_hits.append({"reason": reason, "at": utcnow().isoformat()})
        position.tp_hits = tp_hits


async def manage_open_positions() -> dict:
    """Ciclo de gestão: SL, TPs, trailing stop, tempo máximo — dados reais."""
    closed = 0
    updated = 0
    async with SessionLocal() as session:
        positions = (
            (
                await session.execute(
                    select(PaperPosition).where(PaperPosition.status == "open")
                )
            )
            .scalars().all()
        )

        for pos in positions:
            token = await session.get(Token, pos.token_id)
            account = await session.get(PaperAccount, pos.account_id)
            if not token or not account:
                continue

            price = token.last_price_usd
            liquidity = token.last_liquidity_usd
            if price is None:
                continue

            pos.current_price_usd = price
            entry = pos.entry_price_usd or price
            pnl_pct = (price / entry - 1) * 100

            if price > (pos.peak_price_usd or 0):
                pos.peak_price_usd = price

            pos.unrealized_pnl_usd = (
                (pos.remaining_quantity or 0) * price
                - pos.entry_value_usd * ((pos.remaining_quantity or 0) / (pos.quantity or 1))
            )

            now = utcnow()
            # --- Stop Loss ---
            if pos.stop_loss_pct and pnl_pct <= -pos.stop_loss_pct:
                # SL não garante execução — simula contra liquidez real
                await _close_position(
                    session, pos, account, "stop_loss",
                    reference_price=price, liquidity_usd=liquidity,
                )
                if pos.status == "closed":
                    closed += 1
                continue

            # --- Take Profits parciais (25%/50%/100% vende 1/3 cada) ---
            tps = pos.take_profits or []
            hits = pos.tp_hits or []
            for tp in tps:
                already = any(
                    h.get("reason") == f"take_profit_{tp}" for h in hits
                )
                if not already and pnl_pct >= tp:
                    await _close_position(
                        session, pos, account, f"take_profit_{tp}",
                        sell_fraction=min(1.0, 1 / max(len(tps), 1)),
                        reference_price=price, liquidity_usd=liquidity,
                    )
                    updated += 1
                    break  # um TP por ciclo
            if pos.status == "closed":
                closed += 1
                continue

            # --- Trailing stop ---
            if pos.trailing_stop_pct and pos.peak_price_usd:
                drop_from_peak = (
                    (pos.peak_price_usd - price) / pos.peak_price_usd * 100
                )
                if drop_from_peak >= pos.trailing_stop_pct:
                    await _close_position(
                        session, pos, account, "trailing_stop",
                        reference_price=price, liquidity_usd=liquidity,
                    )
                    if pos.status == "closed":
                        closed += 1
                    continue

            # --- Tempo máximo ---
            if pos.max_hold_until and now >= pos.max_hold_until:
                await _close_position(
                    session, pos, account, "max_hold_time",
                    reference_price=price, liquidity_usd=liquidity,
                )
                if pos.status == "closed":
                    closed += 1
                continue

            updated += 1

        await session.commit()
    return {"closed": closed, "updated": updated}
