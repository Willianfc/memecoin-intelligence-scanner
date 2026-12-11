"""Memecoin Opportunity Score (seção 12 do spec).

Pesos padrão (configuráveis):
- fluxo financeiro comprador: 20
- aceleração de volume: 15
- crescimento de compradores únicos: 15
- smart money: 15
- comportamento do preço: 10
- liquidez e profundidade: 10
- crescimento de holders: 10
- crescimento social orgânico: 5

Regras:
- Componente indisponível -> None; NÃO conta como positivo nem negativo.
- data_confidence = cobertura de componentes (ponderada pelos pesos).
- adjusted_score = score observado ponderado pela confiança relativa.
- Score alto + confiança baixa/risco crítico -> não gera sinal operacional.
"""

import math
from dataclasses import dataclass, field
from typing import Any

DEFAULT_WEIGHTS: dict[str, float] = {
    "buy_pressure": 20.0,
    "volume_accel": 15.0,
    "buyer_growth": 15.0,
    "smart_money": 15.0,
    "price_behavior": 10.0,
    "liquidity": 10.0,
    "holder_growth": 10.0,
    "social": 5.0,
}

CLASSIFICATIONS = [
    (95, "maximum_priority"),
    (85, "high_priority"),
    (75, "potential_opportunity"),
    (60, "monitoring"),
    (40, "low_priority"),
    (0, "very_low_priority"),
]


def classify_score(score: float) -> str:
    for threshold, label in CLASSIFICATIONS:
        if score >= threshold:
            return label
    return "very_low_priority"


# ------------------------------------------------------------------
# Normalizações documentadas — todas retornam 0..1 ou None
# ------------------------------------------------------------------

def norm_buy_pressure(pc: float | None) -> float | None:
    """PC já é 0..1. Abaixo de 0.5 = vendedor dominante -> 0."""
    if pc is None:
        return None
    return min(1.0, max(0.0, (pc - 0.5) / 0.5)) if pc > 0.5 else 0.0


def norm_volume_accel(av: float | None) -> float | None:
    """AV: 1x=0, 3x=0.5, 5x+=1.0 (sat). Desaceleração (<1) -> 0."""
    if av is None:
        return None
    if av <= 1.0:
        return 0.0
    return min(1.0, (av - 1.0) / 4.0)


def norm_growth(rate: float | None, sat: float = 1.0) -> float | None:
    """Crescimento (CC/CH): 0%=0, sat*100%=1.0 saturado."""
    if rate is None:
        return None
    if rate <= 0:
        return 0.0
    return min(1.0, rate / sat)


def norm_smart_money(count: int | None) -> float | None:
    """N carteiras smart: 0->0, 1->0.4, 2->0.7, 3+->1.0."""
    if count is None:
        return None
    if count <= 0:
        return 0.0
    return min(1.0, 0.4 + 0.3 * (count - 1))


def norm_price_behavior(
    price_change_m5: float | None,
    price_change_h1: float | None,
) -> float | None:
    """Momentum saudável: 5m >0 e 1h em faixa positiva sem parabólico.

    1h > +300% = euforia tardia -> penaliza (movimento já ocorrido).
    """
    if price_change_m5 is None and price_change_h1 is None:
        return None
    score = 0.5
    m5 = price_change_m5 or 0.0
    h1 = price_change_h1
    if m5 > 0:
        score += min(0.25, m5 / 100)
    else:
        score += max(-0.25, m5 / 100)
    if h1 is not None:
        if 0 < h1 <= 150:
            score += 0.25
        elif h1 > 300:
            score -= 0.3  # movimento já realizado — não é o alvo
        elif h1 < -50:
            score -= 0.2
    return min(1.0, max(0.0, score))


def norm_liquidity(
    liquidity_usd: float | None, lmc: float | None
) -> float | None:
    """Liquidez absoluta + razão LMC. Mínimo saudável ~10k USD."""
    if liquidity_usd is None:
        return None
    abs_score = min(1.0, math.log10(max(liquidity_usd, 1)) / 6)  # 1M -> 1.0
    if lmc is None:
        return abs_score
    lmc_score = min(1.0, (lmc or 0) / 0.5)  # LMC 50%+ -> 1.0
    return 0.6 * abs_score + 0.4 * lmc_score


def norm_social(websites: list | None, socials: dict | None) -> float | None:
    """Presença social básica. None se sem dados; presença -> 0.5-1.0."""
    if websites is None and socials is None:
        return None
    count = len(websites or []) + len(socials or {})
    if count == 0:
        return 0.0
    return min(1.0, 0.4 + count * 0.15)


# ------------------------------------------------------------------
# Engine principal
# ------------------------------------------------------------------

@dataclass
class ScoreInput:
    """Entrada para cálculo — todos os campos opcionais."""
    buy_pressure: float | None = None          # 0..1 (USD exato ou aprox)
    buy_pressure_is_approx: bool = True
    volume_acceleration: float | None = None   # x
    buyer_growth: float | None = None          # fração
    smart_money_count: int | None = None
    price_change_m5: float | None = None       # %
    price_change_h1: float | None = None       # %
    liquidity_usd: float | None = None
    liquidity_mcap_ratio: float | None = None
    holder_growth: float | None = None         # fração
    websites: list | None = None
    socials: dict | None = None
    security_score: float | None = None        # 0-100
    security_status: str | None = None
    manipulation_risk: float | None = None     # 0-1


@dataclass
class ScoreResult:
    score: float
    adjusted_score: float
    classification: str
    data_confidence: float
    components: dict[str, float | None]
    missing: list[str]
    breakdown: dict[str, Any]
    explanation: str
    signal_eligible: bool


def compute_opportunity_score(
    inp: ScoreInput, weights: dict[str, float] | None = None
) -> ScoreResult:
    w = weights or DEFAULT_WEIGHTS

    components: dict[str, float | None] = {
        "buy_pressure": norm_buy_pressure(inp.buy_pressure),
        "volume_accel": norm_volume_accel(inp.volume_acceleration),
        "buyer_growth": norm_growth(inp.buyer_growth, sat=1.0),
        "smart_money": norm_smart_money(inp.smart_money_count),
        "price_behavior": norm_price_behavior(
            inp.price_change_m5, inp.price_change_h1
        ),
        "liquidity": norm_liquidity(inp.liquidity_usd, inp.liquidity_mcap_ratio),
        "holder_growth": norm_growth(inp.holder_growth, sat=0.5),
        "social": norm_social(inp.websites, inp.socials),
    }

    missing = [k for k, v in components.items() if v is None]
    available_weight = sum(w[k] for k in components if components[k] is not None)
    total_weight = sum(w.values())

    # Confiança = peso disponível / peso total
    data_confidence = available_weight / total_weight if total_weight else 0.0

    # Score observado: renormaliza componentes disponíveis para 0-100
    if available_weight <= 0:
        observed = 0.0
    else:
        observed = sum(
            (components[k] or 0.0) * w[k] for k in components
        ) / available_weight * 100

    # Ajustado pela confiança — score alto com poucos dados é reduzido
    adjusted = observed * data_confidence

    breakdown = {
        "weights": w,
        "available_weight": available_weight,
        "total_weight": total_weight,
        "raw_inputs": {
            "buy_pressure": inp.buy_pressure,
            "buy_pressure_is_approx": inp.buy_pressure_is_approx,
            "volume_acceleration": inp.volume_acceleration,
            "buyer_growth": inp.buyer_growth,
            "smart_money_count": inp.smart_money_count,
            "price_change_m5": inp.price_change_m5,
            "price_change_h1": inp.price_change_h1,
            "liquidity_usd": inp.liquidity_usd,
            "holder_growth": inp.holder_growth,
        },
    }

    explanation = _explain(inp, components, missing, observed, data_confidence)

    # Elegibilidade para sinal operacional
    signal_eligible = (
        adjusted >= 60
        and data_confidence >= 0.5
        and inp.security_status not in ("rejected", "high_risk")
        and (inp.manipulation_risk is None or inp.manipulation_risk < 0.7)
    )

    return ScoreResult(
        score=round(observed, 2),
        adjusted_score=round(adjusted, 2),
        classification=classify_score(adjusted),
        data_confidence=round(data_confidence, 3),
        components=components,
        missing=missing,
        breakdown=breakdown,
        explanation=explanation,
        signal_eligible=signal_eligible,
    )


def _explain(
    inp: ScoreInput,
    components: dict[str, float | None],
    missing: list[str],
    observed: float,
    confidence: float,
) -> str:
    """Explicação em pt-BR baseada nos dados efetivamente disponíveis."""
    parts: list[str] = []
    if components.get("volume_accel") and inp.volume_acceleration:
        parts.append(f"aceleração de volume de {inp.volume_acceleration:.1f}x")
    if components.get("buy_pressure") and inp.buy_pressure is not None:
        suffix = " (aprox. por contagem)" if inp.buy_pressure_is_approx else ""
        parts.append(f"pressão compradora de {inp.buy_pressure * 100:.0f}%{suffix}")
    if components.get("buyer_growth") and inp.buyer_growth is not None:
        parts.append(
            f"crescimento de compradores únicos de {inp.buyer_growth * 100:.0f}%"
        )
    if components.get("smart_money") and inp.smart_money_count:
        parts.append(f"{inp.smart_money_count} carteira(s) smart money")
    if components.get("holder_growth") and inp.holder_growth is not None:
        parts.append(f"crescimento de holders de {inp.holder_growth * 100:.0f}%")

    if observed >= 60:
        intro = "Token recebeu pontuação elevada"
    elif observed >= 40:
        intro = "Token recebeu pontuação intermediária"
    else:
        intro = "Token recebeu pontuação baixa"

    if parts:
        text = f"{intro} devido a " + ", ".join(parts) + "."
    else:
        text = f"{intro}; componentes insuficientes para justificar o valor."

    if missing:
        labels = {
            "buy_pressure": "pressão compradora",
            "volume_accel": "aceleração de volume",
            "buyer_growth": "compradores únicos",
            "smart_money": "smart money",
            "price_behavior": "comportamento de preço",
            "liquidity": "liquidez",
            "holder_growth": "crescimento de holders",
            "social": "dados sociais",
        }
        miss = ", ".join(labels.get(m, m) for m in missing)
        text += f" Dados indisponíveis: {miss}."
    text += f" Confiança dos dados: {confidence * 100:.0f}%."
    return text
