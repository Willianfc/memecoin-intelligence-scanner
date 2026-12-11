"""Score Service — computa indicadores + Opportunity Score por token."""

from sqlalchemy import select

from app.core.clock import utcnow
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.scoring import OpportunityScore
from app.models.token import Token
from app.scoring.confidence import ManipulationInput, manipulation_risk
from app.scoring.engine import ScoreInput, compute_opportunity_score
from app.services.features import build_token_features

log = get_logger("scoring")


def _json_safe(obj):
    """Converte escalares NumPy em tipos nativos (dict/list recursivo)."""
    import numpy as np

    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(v) for v in obj]
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        return float(obj)
    return obj


async def compute_scores_for_active_tokens(limit: int = 200) -> dict:
    """Calcula e persiste OpportunityScore para tokens ativos recentes."""
    written = 0
    async with SessionLocal() as session:
        tokens = (
            (
                await session.execute(
                    select(Token)
                    .where(
                        Token.is_active.is_(True),
                        Token.last_snapshot_at.isnot(None),
                    )
                    .order_by(Token.collect_priority.desc())
                    .limit(limit)
                )
            )
            .scalars().all()
        )

        for token in tokens:
            f = await build_token_features(session, token)

            manip_score, manip_flags = manipulation_risk(
                ManipulationInput(
                    transactions_per_trader=f.transactions_per_trader,
                    vmc=f.vmc,
                    unique_traders=f.unique_traders_h1,
                    total_transactions=f.transactions_h1,
                    top10_holders_pct=f.top10_holders_pct,
                    price_change_24h=f.price_change_24h,
                )
            )

            result = compute_opportunity_score(
                ScoreInput(
                    buy_pressure=f.buy_pressure_used,
                    buy_pressure_is_approx=f.buy_pressure_is_approx,
                    volume_acceleration=f.volume_acceleration,
                    buyer_growth=f.buyer_growth,
                    smart_money_count=f.smart_money_count,
                    price_change_m5=f.price_change_m5,
                    price_change_h1=f.price_change_h1,
                    liquidity_usd=f.liquidity_usd,
                    liquidity_mcap_ratio=f.lmc,
                    holder_growth=f.holder_growth_h1,
                    websites=f.websites,
                    socials=f.socials,
                    security_score=f.security_score,
                    security_status=f.security_status,
                    manipulation_risk=manip_score,
                )
            )

            breakdown = _json_safe(dict(result.breakdown))
            breakdown["technical"] = _json_safe(f.technicals)
            breakdown["manipulation_flags"] = _json_safe(manip_flags)

            session.add(
                OpportunityScore(
                    token_id=token.id,
                    score=result.score,
                    adjusted_score=result.adjusted_score,
                    classification=result.classification,
                    buy_pressure_component=result.components["buy_pressure"],
                    volume_accel_component=result.components["volume_accel"],
                    buyer_growth_component=result.components["buyer_growth"],
                    smart_money_component=result.components["smart_money"],
                    price_behavior_component=result.components["price_behavior"],
                    liquidity_component=result.components["liquidity"],
                    holder_growth_component=result.components["holder_growth"],
                    social_component=result.components["social"],
                    security_score=f.security_score,
                    data_confidence=result.data_confidence,
                    manipulation_risk=manip_score,
                    breakdown=breakdown,
                    explanation=result.explanation,
                    missing_fields=result.missing,
                    calculated_at=utcnow(),
                )
            )

            token.last_opportunity_score = result.adjusted_score
            token.last_data_confidence = result.data_confidence
            written += 1

            # Alerta para oportunidades altas
            if result.adjusted_score >= 75 and result.signal_eligible:
                try:
                    from app.notifications.dispatcher import emit_alert

                    await emit_alert(
                        "opportunity_high",
                        f"Oportunidade: {token.symbol or token.address[:8]}",
                        result.explanation,
                        severity="high",
                        token_id=token.id,
                        context={
                            "score": result.adjusted_score,
                            "chain": token.chain_id,
                        },
                    )
                except Exception:
                    pass

        await session.commit()
    return {"scores_written": written}
