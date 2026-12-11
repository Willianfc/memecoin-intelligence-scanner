"""Avaliador de estratégias — compara TokenFeatures contra parâmetros.

Cada estratégia retorna (passed: bool, reason: str, context: dict).
Parâmetros vêm de strategy_configurations — nada fixo em código.
"""

from typing import Any

from app.services.features import TokenFeatures


def _age_ok(f: TokenFeatures, params: dict) -> tuple[bool, str | None]:
    if f.age_minutes is None:
        return False, "idade desconhecida"
    minutes = f.age_minutes
    if "min_age_minutes" in params and minutes < params["min_age_minutes"]:
        return False, f"idade {minutes:.0f}min < mínima {params['min_age_minutes']}min"
    if "max_age_hours" in params and minutes > params["max_age_hours"] * 60:
        return False, f"idade {minutes / 60:.1f}h > máxima {params['max_age_hours']}h"
    if "min_age_hours" in params and minutes < params["min_age_hours"] * 60:
        return False, f"idade {minutes / 60:.1f}h < mínima {params['min_age_hours']}h"
    if "min_age_days" in params and minutes < params["min_age_days"] * 1440:
        return False, f"idade {minutes / 1440:.1f}d < mínima {params['min_age_days']}d"
    if "max_age_days" in params and minutes > params["max_age_days"] * 1440:
        return False, f"idade {minutes / 1440:.1f}d > máxima {params['max_age_days']}d"
    return True, None


def _mcap_ok(f: TokenFeatures, params: dict) -> tuple[bool, str | None]:
    if f.market_cap is None:
        return False, "market cap indisponível"
    if "min_market_cap" in params and f.market_cap < params["min_market_cap"]:
        return False, f"mcap {f.market_cap:.0f} < mínimo {params['min_market_cap']}"
    if "max_market_cap" in params and f.market_cap > params["max_market_cap"]:
        return False, f"mcap {f.market_cap:.0f} > máximo {params['max_market_cap']}"
    return True, None


def _check_common(f: TokenFeatures, params: dict) -> list[str]:
    """Verificações compartilhadas; retorna lista de motivos de rejeição."""
    fails: list[str] = []

    ok, reason = _mcap_ok(f, params)
    if not ok and ("min_market_cap" in params or "max_market_cap" in params):
        fails.append(reason)

    if "min_liquidity_usd" in params:
        if f.liquidity_usd is None:
            fails.append("liquidez indisponível")
        elif f.liquidity_usd < params["min_liquidity_usd"]:
            fails.append(
                f"liquidez {f.liquidity_usd:.0f} < {params['min_liquidity_usd']}"
            )

    if "min_volume_acceleration" in params:
        if f.volume_acceleration is None:
            fails.append("aceleração de volume indisponível")
        elif f.volume_acceleration < params["min_volume_acceleration"]:
            fails.append(
                f"aceleração {f.volume_acceleration:.2f}x < {params['min_volume_acceleration']}x"
            )

    if "min_buy_pressure" in params:
        if f.buy_pressure_used is None:
            fails.append("pressão compradora indisponível")
        elif f.buy_pressure_used < params["min_buy_pressure"]:
            fails.append(
                f"pressão {f.buy_pressure_used:.0%} < {params['min_buy_pressure']:.0%}"
            )

    if params.get("require_buyer_growth"):
        if f.buyer_growth is None:
            fails.append("crescimento de compradores indisponível")
        elif f.buyer_growth <= 0:
            fails.append(f"compradores sem crescimento ({f.buyer_growth:.0%})")

    if params.get("require_holder_growth"):
        if f.holder_growth_h1 is None:
            fails.append("crescimento de holders indisponível")
        elif f.holder_growth_h1 <= 0:
            fails.append("holders sem crescimento")

    if params.get("require_security_approved"):
        if f.security_status == "rejected":
            fails.append("reprovado em segurança")
        elif f.security_status == "high_risk":
            fails.append("alto risco em segurança")
        elif f.security_status in (None, "pending", "insufficient_data"):
            fails.append("verificação de segurança pendente/insuficiente")

    return fails


def _context(f: TokenFeatures) -> dict[str, Any]:
    return {
        "age_minutes": f.age_minutes,
        "market_cap": f.market_cap,
        "liquidity_usd": f.liquidity_usd,
        "volume_acceleration": f.volume_acceleration,
        "buy_pressure": f.buy_pressure_used,
        "buyer_growth": f.buyer_growth,
        "holder_growth_h1": f.holder_growth_h1,
        "smart_money_count": f.smart_money_count,
        "security_status": f.security_status,
        "price_usd": f.price_usd,
    }


# ------------------------------------------------------------------
# Avaliadores individuais
# ------------------------------------------------------------------

def eval_early_launch(f: TokenFeatures, params: dict) -> tuple[bool, str, dict]:
    fails = _check_common(f, params)
    ok, reason = _age_ok(f, params)
    if not ok:
        fails.append(reason)
    if fails:
        return False, "; ".join(fails), _context(f)
    return True, (
        f"lançamento recente ({f.age_minutes:.0f}min), aceleração "
        f"{f.volume_acceleration:.1f}x, pressão {f.buy_pressure_used:.0%}"
    ), _context(f)


def eval_accumulation_breakout(
    f: TokenFeatures, params: dict
) -> tuple[bool, str, dict]:
    fails = _check_common(f, params)
    ok, reason = _age_ok(f, params)
    if not ok:
        fails.append(reason)

    tech = f.technicals or {}
    if params.get("require_sideways_prior") and f.sideways_prior is not True:
        fails.append("sem lateralização prévia detectada")
    if params.get("require_breakout_or_retest"):
        if tech.get("breakout") is not True and tech.get("retest") is not True:
            fails.append("sem rompimento nem reteste de resistência")

    if fails:
        return False, "; ".join(fails), _context(f)
    return True, (
        f"acumulação com rompimento/reteste, aceleração "
        f"{f.volume_acceleration:.1f}x, pressão {f.buy_pressure_used:.0%}"
    ), _context(f)


def eval_reversal(f: TokenFeatures, params: dict) -> tuple[bool, str, dict]:
    fails = _check_common(f, params)
    ok, reason = _age_ok(f, params)
    if not ok:
        fails.append(reason)

    if params.get("require_prior_correction"):
        min_corr = params.get("correction_min_pct", 30.0)
        if f.prior_correction_pct is None:
            fails.append("correção prévia indisponível")
        elif f.prior_correction_pct < min_corr:
            fails.append(
                f"correção {f.prior_correction_pct:.0f}% < {min_corr}% exigida"
            )

    if params.get("require_buy_flow_resumption"):
        resumed = (
            (f.net_flow_m5_usd is not None and f.net_flow_m5_usd > 0)
            or (f.buy_pressure_used is not None
                and f.buy_pressure_used >= params.get("min_buy_pressure", 0.65))
        )
        if not resumed:
            fails.append("sem retomada de fluxo comprador")

    if fails:
        return False, "; ".join(fails), _context(f)
    return True, (
        f"reversão após correção de {f.prior_correction_pct:.0f}%, "
        f"fluxo comprador retomado"
    ), _context(f)


def eval_momentum_continuation(
    f: TokenFeatures, params: dict
) -> tuple[bool, str, dict]:
    fails = _check_common(f, params)

    tech = f.technicals or {}
    if params.get("require_uptrend"):
        ema9, ema21 = tech.get("ema9"), tech.get("ema21")
        pc1h = f.price_change_h1
        uptrend = (
            (ema9 is not None and ema21 is not None and ema9 > ema21)
            or (pc1h is not None and pc1h > 5)
        )
        if not uptrend:
            fails.append("sem tendência de alta confirmada")

    max_pullback = params.get("max_pullback_pct", 40.0)
    if f.prior_correction_pct is not None and f.prior_correction_pct > max_pullback:
        fails.append(
            f"pullback {f.prior_correction_pct:.0f}% > {max_pullback}% máximo"
        )

    if params.get("require_buyer_resumption"):
        if f.buyer_growth is not None and f.buyer_growth <= 0:
            fails.append("compradores não retomaram")

    if fails:
        return False, "; ".join(fails), _context(f)
    return True, "tendência de alta com correção controlada e compradores retomando", _context(f)


def eval_smart_money_copy(
    f: TokenFeatures, params: dict
) -> tuple[bool, str, dict]:
    fails: list[str] = []

    min_wallets = params.get("min_qualified_wallets", 2)
    if f.recent_smart_buys_1h is None:
        fails.append("dados de smart money indisponíveis")
    elif f.recent_smart_buys_1h < min_wallets:
        fails.append(
            f"{f.recent_smart_buys_1h or 0} carteiras smart < {min_wallets} exigidas"
        )

    if "min_liquidity_usd" in params:
        if f.liquidity_usd is None or f.liquidity_usd < params["min_liquidity_usd"]:
            fails.append("liquidez insuficiente/indisponível")

    if "min_buy_pressure" in params and f.buy_pressure_used is not None:
        if f.buy_pressure_used < params["min_buy_pressure"]:
            fails.append(f"pressão {f.buy_pressure_used:.0%} baixa")

    max_run = params.get("max_price_change_since_buys_pct", 50.0)
    if f.price_change_h1 is not None and f.price_change_h1 > max_run:
        fails.append(
            f"valorização {f.price_change_h1:.0f}% já ocorreu após compras"
        )

    if params.get("require_security_approved"):
        if f.security_status in ("rejected", "high_risk"):
            fails.append("reprovado em segurança")
        elif f.security_status in (None, "pending"):
            fails.append("segurança pendente")

    if fails:
        return False, "; ".join(fails), _context(f)
    return True, (
        f"{f.recent_smart_buys_1h} carteiras smart comprando na última hora"
    ), _context(f)


EVALUATORS = {
    "early_launch": eval_early_launch,
    "accumulation_breakout": eval_accumulation_breakout,
    "reversal": eval_reversal,
    "momentum_continuation": eval_momentum_continuation,
    "smart_money_copy": eval_smart_money_copy,
}
