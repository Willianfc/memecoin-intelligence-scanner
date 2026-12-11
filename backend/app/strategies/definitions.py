"""Definições e parâmetros-padrão das 5 estratégias (seção 13).

Todos os parâmetros são hipóteses experimentais editáveis pelo admin —
nunca fixados em código na avaliação (vêm de strategy_configurations).
"""

STRATEGY_KEYS = [
    "early_launch",
    "accumulation_breakout",
    "reversal",
    "momentum_continuation",
    "smart_money_copy",
]

STRATEGY_DEFAULTS: dict[str, dict] = {
    "early_launch": {
        "name": "BOT 01 — Early Launch",
        "description": "Identifica tokens recém-lançados com demanda inicial mensurável.",
        "params": {
            "min_age_minutes": 5,
            "max_age_hours": 6,
            "min_market_cap": 20_000,
            "max_market_cap": 300_000,
            "min_liquidity_usd": 15_000,
            "min_volume_acceleration": 3.0,
            "min_buy_pressure": 0.70,
            "require_buyer_growth": True,
            "require_security_approved": True,
            "min_data_confidence": 0.5,
        },
    },
    "accumulation_breakout": {
        "name": "BOT 02 — Accumulation Breakout",
        "description": "Identifica acumulação antes de rompimentos.",
        "params": {
            "min_age_hours": 6,
            "max_age_days": 7,
            "min_market_cap": 30_000,
            "max_market_cap": 500_000,
            "min_liquidity_usd": 20_000,
            "min_volume_acceleration": 2.0,
            "min_buy_pressure": 0.65,
            "require_sideways_prior": True,
            "require_holder_growth": True,
            "require_buyer_growth": True,
            "require_breakout_or_retest": True,
            "require_security_approved": True,
            "min_data_confidence": 0.5,
        },
    },
    "reversal": {
        "name": "BOT 03 — Reversal",
        "description": "Identifica recuperação após correções.",
        "params": {
            "min_age_days": 1,
            "max_age_days": 30,
            "min_market_cap": 50_000,
            "max_market_cap": 1_000_000,
            "min_liquidity_usd": 25_000,
            "min_volume_acceleration": 2.0,
            "min_buy_pressure": 0.65,
            "require_prior_correction": True,
            "correction_min_pct": 30.0,
            "require_buy_flow_resumption": True,
            "require_security_approved": True,
            "min_data_confidence": 0.5,
        },
    },
    "momentum_continuation": {
        "name": "BOT 04 — Momentum Continuation",
        "description": "Identifica continuidade de tendências de alta.",
        "params": {
            "min_market_cap": 100_000,
            "max_market_cap": 3_000_000,
            "min_liquidity_usd": 40_000,
            "min_volume_acceleration": 1.5,
            "min_buy_pressure": 0.60,
            "require_uptrend": True,
            "max_pullback_pct": 40.0,
            "require_buyer_resumption": True,
            "require_security_approved": True,
            "min_data_confidence": 0.5,
        },
    },
    "smart_money_copy": {
        "name": "BOT 05 — Smart Money Copy",
        "description": "Replica acumulação de traders historicamente lucrativos.",
        "params": {
            "min_qualified_wallets": 2,
            "max_minutes_since_buys": 60,
            "min_liquidity_usd": 15_000,
            "min_buy_pressure": 0.55,
            "max_price_change_since_buys_pct": 50.0,
            "require_security_approved": True,
            "min_data_confidence": 0.4,
        },
    },
}
