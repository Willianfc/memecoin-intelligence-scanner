"""Strategy Runner — avalia tokens contra as 5 estratégias e emite sinais."""

from sqlalchemy import select

from app.core.clock import utcnow
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.strategy import (
    Strategy, StrategyConfiguration, StrategySignal,
)
from app.models.token import Token
from app.services.features import build_token_features
from app.strategies.definitions import STRATEGY_DEFAULTS
from app.strategies.evaluator import EVALUATORS

log = get_logger("strategies")

# Cooldown: não reemitir sinal de entrada para mesmo token+estratégia em X min
SIGNAL_COOLDOWN_MIN = 60


async def seed_strategies() -> int:
    """Garante as 5 estratégias + config v1 no banco. Idempotente."""
    created = 0
    async with SessionLocal() as session:
        for key, spec in STRATEGY_DEFAULTS.items():
            existing = (
                await session.execute(
                    select(Strategy).where(Strategy.key == key)
                )
            ).scalar_one_or_none()
            if existing is None:
                s = Strategy(
                    key=key,
                    name=spec["name"],
                    description=spec["description"],
                    enabled=True,
                    created_at=utcnow(),
                )
                session.add(s)
                await session.flush()
                session.add(
                    StrategyConfiguration(
                        strategy_id=s.id,
                        version=1,
                        params=spec["params"],
                        is_active=True,
                        updated_at=utcnow(),
                    )
                )
                created += 1
        await session.commit()
    return created


async def get_active_params(session, strategy_id: int) -> dict:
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
    return cfg.params if cfg else {}


async def run_strategy_cycle(limit: int = 150) -> dict:
    """Avalia tokens ativos contra todas as estratégias habilitadas."""
    from datetime import timedelta

    signals_created = 0
    async with SessionLocal() as session:
        strategies = (
            (
                await session.execute(
                    select(Strategy).where(Strategy.enabled.is_(True))
                )
            )
            .scalars().all()
        )
        if not strategies:
            return {"signals": 0}

        params_by_strategy = {
            s.id: await get_active_params(session, s.id) for s in strategies
        }

        # Tokens candidatos: com snapshot recente e score mínimo
        tokens = (
            (
                await session.execute(
                    select(Token)
                    .where(
                        Token.is_active.is_(True),
                        Token.last_snapshot_at.isnot(None),
                    )
                    .order_by(Token.last_opportunity_score.desc().nullslast())
                    .limit(limit)
                )
            )
            .scalars().all()
        )

        for token in tokens:
            f = await build_token_features(session, token)
            for strategy in strategies:
                evaluator = EVALUATORS.get(strategy.key)
                if evaluator is None:
                    continue
                params = params_by_strategy.get(strategy.id) or {}

                # Confiança mínima de dados por estratégia
                min_conf = params.get("min_data_confidence", 0.5)
                if (
                    token.last_data_confidence is not None
                    and token.last_data_confidence < min_conf
                ):
                    continue

                passed, reason, context = evaluator(f, params)
                if not passed:
                    continue

                # Deduplicação por cooldown
                cutoff = utcnow() - timedelta(minutes=SIGNAL_COOLDOWN_MIN)
                recent = (
                    await session.execute(
                        select(StrategySignal.id).where(
                            StrategySignal.strategy_id == strategy.id,
                            StrategySignal.token_id == token.id,
                            StrategySignal.signal_type == "entry",
                            StrategySignal.created_at >= cutoff,
                        )
                    )
                ).scalar_one_or_none()
                if recent:
                    continue

                session.add(
                    StrategySignal(
                        strategy_id=strategy.id,
                        token_id=token.id,
                        signal_type="entry",
                        opportunity_score=token.last_opportunity_score,
                        price_usd=f.price_usd,
                        reason=reason,
                        context=context,
                        created_at=utcnow(),
                    )
                )
                signals_created += 1
                log.info(
                    "strategy_signal",
                    strategy=strategy.key, token=token.symbol, reason=reason,
                )

        await session.commit()
    return {"signals": signals_created}


async def execute_pending_signals() -> dict:
    """Abre posições paper para sinais de entrada não executados."""
    from app.paper_trading.engine import open_position

    opened = 0
    async with SessionLocal() as session:
        signals = (
            (
                await session.execute(
                    select(StrategySignal)
                    .where(
                        StrategySignal.signal_type == "entry",
                        StrategySignal.acted_on.is_(False),
                    )
                    .order_by(StrategySignal.created_at.asc())
                    .limit(20)
                )
            )
            .scalars().all()
        )
        for signal in signals:
            token = await session.get(Token, signal.token_id)
            if token is None or token.last_price_usd is None:
                signal.acted_on = True  # sem preço — descarta
                continue
            # Tokens reprovados não geram entrada na conta principal
            if token.security_status in ("rejected", "high_risk"):
                signal.acted_on = True
                continue
            pos = await open_position(session, signal, token)
            if pos:
                opened += 1
                try:
                    from app.notifications.dispatcher import emit_alert

                    await emit_alert(
                        "paper_buy",
                        f"Compra virtual: {token.symbol or token.address[:8]}",
                        f"Estratégia abriu posição de US$ {pos.entry_value_usd:.2f} "
                        f"a US$ {pos.entry_price_usd:.8f}",
                        severity="info",
                        token_id=token.id,
                    )
                except Exception:
                    pass
            else:
                signal.acted_on = True  # rejeitado por risco/execução
        await session.commit()
    return {"opened": opened}
