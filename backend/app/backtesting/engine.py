"""Backtesting engine — seção 13.

Replay honesto sobre `token_snapshots` reais:

- Para cada snapshot no tempo T, reconstrói um subset point-in-time das
  features (pressão compradora, aceleração de volume, idade, mcap,
  liquidez). Features que exigem dados fora do replay (smart money,
  holders, segurança) ficam como None — a regra é desativada e um
  warning é registrado.
- Quando os filtros da estratégia passam em T, simula entrada em T+ε com
  slippage/fees e acompanha snapshots posteriores: stop loss, take
  profits parciais, trailing stop e tempo máximo.
- Nunca apresenta resultados como garantia — warnings descrevem as
  aproximações feitas.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from sqlalchemy import select

from app.core.clock import utcnow
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.backtest import BacktestResult, BacktestRun
from app.models.market import TokenSnapshot
from app.models.strategy import Strategy, StrategyConfiguration
from app.models.token import Token

log = get_logger("backtesting")

# Limites honestos — abaixo disso o resultado é insuficiente
MIN_SNAPSHOTS_PER_TOKEN = 10
MIN_TRADES_FOR_RESULT = 3
TAKER_FEE_PCT = 0.01        # DEX swap ~1% (taxa estimada, não real)
SLIPPAGE_BASE_PCT = 0.02    # slippage estimado por slippage_real_pct ausente
MAX_POSITION_USD = 100.0    # stake por trade (virtual)


@dataclass
class SimPosition:
    token_id: int
    entry_ts: datetime
    entry_price: float
    invested_usd: float
    stop_loss_pct: float | None
    take_profits: list[float] | None
    trailing_stop_pct: float | None
    max_hold_until: datetime | None
    peak_price: float
    quantity: float
    tp_hits: list[float] = field(default_factory=list)
    mfe_pct: float = 0.0
    mae_pct: float = 0.0


@dataclass
class SimTrade:
    token_id: int
    entry_ts: datetime
    exit_ts: datetime
    entry_price: float
    exit_price: float
    invested_usd: float
    fees_usd: float
    pnl_usd: float
    pnl_pct: float
    close_reason: str
    hold_minutes: float
    mfe_pct: float
    mae_pct: float


def _snapshot_features(snap: TokenSnapshot, token: Token) -> dict:
    """Reconstrói features point-in-time disponíveis num snapshot."""
    age_minutes = None
    if token.pair_created_at and snap.collected_at:
        age_minutes = (
            snap.collected_at - token.pair_created_at
        ).total_seconds() / 60

    buys = (snap.buys_m5 or 0) or 0
    sells = (snap.sells_m5 or 0) or 0
    buy_pressure = None
    if buys + sells > 0:
        buy_pressure = buys / (buys + sells)

    volume_acceleration = None
    if snap.volume_m5 and snap.volume_h1 and snap.volume_h1 > 0:
        # aprox: média 5m projetada vs média da hora
        volume_acceleration = (snap.volume_m5 * 12) / snap.volume_h1

    return {
        "age_minutes": age_minutes,
        "market_cap": snap.market_cap,
        "liquidity_usd": snap.liquidity_usd,
        "price_usd": snap.price_usd,
        "buy_pressure": buy_pressure,
        "volume_acceleration": volume_acceleration,
        "price_change_m5": snap.price_change_m5,
        "price_change_h1": snap.price_change_h1,
    }


def _passes_strategy(key: str, f: dict, params: dict) -> tuple[bool, str]:
    """Versão simplificada dos avaliadores para replay de snapshots."""
    age = f["age_minutes"]
    if "max_age_hours" in params and age is not None and age > params["max_age_hours"] * 60:
        return False, "idade máxima excedida"
    if "min_age_minutes" in params and (age is None or age < params["min_age_minutes"]):
        return False, "idade mínima não atingida"
    if "min_market_cap" in params and (f["market_cap"] is None or f["market_cap"] < params["min_market_cap"]):
        return False, "mcap baixo"
    if "max_market_cap" in params and f["market_cap"] is not None and f["market_cap"] > params["max_market_cap"]:
        return False, "mcap alto"
    if "min_liquidity_usd" in params and (f["liquidity_usd"] is None or f["liquidity_usd"] < params["min_liquidity_usd"]):
        return False, "liquidez baixa"
    if "min_volume_acceleration" in params and (
        f["volume_acceleration"] is None or f["volume_acceleration"] < params["min_volume_acceleration"]
    ):
        return False, "aceleração baixa"
    if "min_buy_pressure" in params and (
        f["buy_pressure"] is None or f["buy_pressure"] < params["min_buy_pressure"]
    ):
        return False, "pressão compradora baixa"

    if key == "reversal":
        if (f["price_change_h1"] or 0) > -(params.get("correction_min_pct", 30.0)):
            return False, "sem correção prévia"
        if (f["price_change_m5"] or 0) <= 0:
            return False, "sem retomada de fluxo"
    elif key == "momentum_continuation":
        if (f["price_change_h1"] or 0) < params.get("min_price_change_h1_pct", 5.0):
            return False, "sem tendência de alta"
    elif key == "smart_money_copy":
        return False, "smart money indisponível no replay de snapshots"

    return True, "sinal"


def _manage_position(
    pos: SimPosition, snap: TokenSnapshot, params: dict
) -> str | None:
    """Retorna motivo de saída ou None se continuar."""
    price = snap.price_usd
    if price is None or pos.entry_price <= 0:
        return None
    pct = (price / pos.entry_price - 1) * 100
    pos.peak_price = max(pos.peak_price, price)
    pos.mfe_pct = max(pos.mfe_pct, pct)
    pos.mae_pct = min(pos.mae_pct, pct)

    if pos.stop_loss_pct is not None and pct <= -abs(pos.stop_loss_pct):
        return "stop_loss"
    if pos.take_profits:
        remaining = [tp for tp in pos.take_profits if tp not in pos.tp_hits]
        for tp in remaining:
            if pct >= tp:
                pos.tp_hits.append(tp)
        if len(pos.tp_hits) >= len(pos.take_profits):
            return "take_profit"
    if pos.trailing_stop_pct is not None and pos.peak_price > pos.entry_price:
        trail_pct = (price / pos.peak_price - 1) * 100
        if trail_pct <= -abs(pos.trailing_stop_pct):
            return "trailing_stop"
    if pos.max_hold_until and snap.collected_at >= pos.max_hold_until:
        return "max_time"
    return None


async def run_backtest(strategy_id: int) -> dict:
    """Executa backtest de uma estratégia sobre snapshots reais."""
    async with SessionLocal() as session:
        strategy = await session.get(Strategy, strategy_id)
        if strategy is None:
            return {"error": "estrategia nao encontrada"}

        cfg = (
            await session.execute(
                select(StrategyConfiguration)
                .where(
                    StrategyConfiguration.strategy_id == strategy_id,
                    StrategyConfiguration.is_active.is_(True),
                )
                .order_by(StrategyConfiguration.version.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        params = dict(cfg.params) if cfg and cfg.params else {}

        run = BacktestRun(
            strategy_id=strategy_id,
            params=params,
            status="running",
            created_at=utcnow(),
        )
        session.add(run)
        await session.flush()

        warnings: list[str] = [
            "features reconstruídas a partir de snapshots (aproximação)",
            "slippage/fees estimados — não há execução real on-chain",
            "smart money, holders e segurança não disponíveis no replay",
        ]

        tokens = (
            (
                await session.execute(
                    select(Token).where(Token.is_active.is_(True)).limit(500)
                )
            )
            .scalars().all()
        )

        trades: list[SimTrade] = []
        equity = [0.0]
        peak_equity = 0.0
        max_dd = 0.0
        consec_losses = 0
        max_consec = 0
        no_liq = 0

        for token in tokens:
            snaps = (
                (
                    await session.execute(
                        select(TokenSnapshot)
                        .where(TokenSnapshot.token_id == token.id)
                        .order_by(TokenSnapshot.collected_at.asc())
                    )
                )
                .scalars().all()
            )
            if len(snaps) < MIN_SNAPSHOTS_PER_TOKEN:
                continue

            pos: SimPosition | None = None
            cooldown_until: datetime | None = None

            for snap in snaps:
                if pos is not None:
                    reason = _manage_position(pos, snap, params)
                    if reason:
                        exit_price = (snap.price_usd or pos.entry_price) * (
                            1 - SLIPPAGE_BASE_PCT
                        )
                        gross = pos.quantity * exit_price
                        fees = (
                            pos.invested_usd * TAKER_FEE_PCT
                            + gross * TAKER_FEE_PCT
                        )
                        pnl = gross - fees - pos.invested_usd
                        pnl_pct = (exit_price / pos.entry_price - 1) * 100
                        hold = (
                            snap.collected_at - pos.entry_ts
                        ).total_seconds() / 60
                        trades.append(
                            SimTrade(
                                token_id=token.id,
                                entry_ts=pos.entry_ts,
                                exit_ts=snap.collected_at,
                                entry_price=pos.entry_price,
                                exit_price=exit_price,
                                invested_usd=pos.invested_usd,
                                fees_usd=fees,
                                pnl_usd=pnl,
                                pnl_pct=pnl_pct,
                                close_reason=reason,
                                hold_minutes=hold,
                                mfe_pct=pos.mfe_pct,
                                mae_pct=pos.mae_pct,
                            )
                        )
                        pos = None
                        cooldown_until = snap.collected_at + timedelta(
                            minutes=params.get("signal_cooldown_minutes", 30)
                        )
                    continue

                if cooldown_until and snap.collected_at < cooldown_until:
                    continue

                f = _snapshot_features(snap, token)
                passed, _reason = _passes_strategy(strategy.key, f, params)
                if not passed:
                    continue

                liq = f["liquidity_usd"]
                if liq is not None and liq < 500:
                    no_liq += 1
                    continue
                price = f["price_usd"]
                if not price or price <= 0:
                    continue

                entry_price = price * (1 + SLIPPAGE_BASE_PCT)
                invested = min(MAX_POSITION_USD, (liq or 0) * 0.05)
                if invested <= 0:
                    continue
                qty = invested / entry_price

                pos = SimPosition(
                    token_id=token.id,
                    entry_ts=snap.collected_at,
                    entry_price=entry_price,
                    invested_usd=invested,
                    stop_loss_pct=params.get("stop_loss_pct"),
                    take_profits=params.get("take_profits"),
                    trailing_stop_pct=params.get("trailing_stop_pct"),
                    max_hold_until=(
                        snap.collected_at
                        + timedelta(minutes=params["max_hold_minutes"])
                        if params.get("max_hold_minutes")
                        else None
                    ),
                    peak_price=entry_price,
                    quantity=qty,
                )

        # Fecha posições abertas ao fim do histórico? Não — descarta
        # (sem preço de saída confiável).

        total_trades = len(trades)
        if total_trades < MIN_TRADES_FOR_RESULT:
            run.status = "insufficient_data"
            run.status_message = (
                f"{total_trades} trades simulados < {MIN_TRADES_FOR_RESULT} "
                "mínimo — histórico insuficiente"
            )
            warnings.append("histórico insuficiente para resultado estatístico")
            run.finished_at = utcnow()
            session.add(
                BacktestResult(
                    run_id=run.id,
                    horizon="snapshots",
                    total_trades=total_trades,
                    warnings=warnings,
                    created_at=utcnow(),
                )
            )
            await session.commit()
            return {"run_id": run.id, "status": run.status, "trades": total_trades}

        wins = [t for t in trades if t.pnl_usd > 0]
        losses = [t for t in trades if t.pnl_usd <= 0]
        gross_win = sum(t.pnl_usd for t in wins)
        gross_loss = abs(sum(t.pnl_usd for t in losses))
        total_pnl = sum(t.pnl_usd for t in trades)

        for t in trades:
            equity.append(equity[-1] + t.pnl_usd)
            peak_equity = max(peak_equity, equity[-1])
            max_dd = max(max_dd, peak_equity - equity[-1])
            if t.pnl_usd <= 0:
                consec_losses += 1
                max_consec = max(max_consec, consec_losses)
            else:
                consec_losses = 0

        invested_total = sum(t.invested_usd for t in trades)
        total_fees = sum(t.fees_usd for t in trades)

        run.status = "completed"
        run.period_start = min(t.entry_ts for t in trades)
        run.period_end = max(t.exit_ts for t in trades)
        run.finished_at = utcnow()

        session.add(
            BacktestResult(
                run_id=run.id,
                horizon="snapshots",
                total_trades=total_trades,
                net_return_usd=round(total_pnl, 4),
                win_rate=round(len(wins) / total_trades, 4),
                profit_factor=round(gross_win / gross_loss, 3)
                if gross_loss > 0
                else (99.0 if gross_win > 0 else None),
                expectancy_usd=round(total_pnl / total_trades, 4),
                max_drawdown_pct=round(max_dd, 4),
                roi_pct=round(total_pnl / invested_total * 100, 2)
                if invested_total > 0
                else None,
                avg_win_pct=round(
                    sum(t.pnl_pct for t in wins) / len(wins), 2
                ) if wins else None,
                avg_loss_pct=round(
                    sum(t.pnl_pct for t in losses) / len(losses), 2
                ) if losses else None,
                total_fees_usd=round(total_fees, 4),
                avg_hold_minutes=round(
                    sum(t.hold_minutes for t in trades) / total_trades, 1
                ),
                max_consecutive_losses=max_consec,
                no_liquidity_count=no_liq,
                mfe_avg_pct=round(sum(t.mfe_pct for t in trades) / total_trades, 2),
                mae_avg_pct=round(sum(t.mae_pct for t in trades) / total_trades, 2),
                equity_curve=[round(e, 4) for e in equity[-200:]],
                warnings=warnings,
                created_at=utcnow(),
            )
        )
        await session.commit()
        log.info(
            "backtest_done",
            strategy=strategy.key,
            trades=total_trades,
            pnl=round(total_pnl, 2),
        )
        return {
            "run_id": run.id,
            "status": "completed",
            "trades": total_trades,
            "pnl": round(total_pnl, 2),
        }
