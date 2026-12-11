"""Indicadores fundamentais do spec (seção 9).

Regras:
- Dados indisponíveis -> retorna None (nunca inventa valores).
- Divisão por zero -> None.
- Amostras insuficientes -> None.
"""


def volume_mcap_ratio(
    volume_24h: float | None, market_cap: float | None
) -> float | None:
    """VMC = Volume_24h / Market_Cap. Intensidade de atividade."""
    if volume_24h is None or not market_cap or market_cap <= 0:
        return None
    return volume_24h / market_cap


def volume_acceleration(
    current_volume_5m: float | None,
    previous_volumes_5m: list[float],
    min_samples: int = 3,
) -> float | None:
    """AV = Volume_5m_atual / média dos intervalos anteriores de 5m.

    O intervalo atual NÃO entra na média histórica.
    Retorna None se amostras insuficientes ou média == 0.
    """
    if current_volume_5m is None or len(previous_volumes_5m) < min_samples:
        return None
    mean_prev = sum(previous_volumes_5m) / len(previous_volumes_5m)
    if mean_prev <= 0:
        return None
    return current_volume_5m / mean_prev


def classify_volume_acceleration(av: float | None) -> str | None:
    """Classificação do spec:
    <1 desaceleração | 1-1.5 normal | 1.5-2 crescimento | 2-3 forte | >3 muito forte
    """
    if av is None:
        return None
    if av < 1.0:
        return "deceleration"
    if av < 1.5:
        return "normal"
    if av < 2.0:
        return "growth"
    if av < 3.0:
        return "strong_acceleration"
    return "very_strong_acceleration"


def buy_pressure_usd(
    buy_volume_usd: float | None, sell_volume_usd: float | None
) -> float | None:
    """PC = Vol_compras / (Vol_compras + Vol_vendas) — valores financeiros em USD."""
    if buy_volume_usd is None or sell_volume_usd is None:
        return None
    total = buy_volume_usd + sell_volume_usd
    if total <= 0:
        return None
    return buy_volume_usd / total


def buy_pressure_count_approx(
    buys: int | None, sells: int | None
) -> float | None:
    """Aproximação por CONTAGEM de transações — identificada como aproximação."""
    if buys is None or sells is None:
        return None
    total = buys + sells
    if total <= 0:
        return None
    return buys / total


def net_flow_usd(
    buy_volume_usd: float | None, sell_volume_usd: float | None
) -> float | None:
    """FFL = Vol_compras - Vol_vendas. Desequilíbrio de fluxo de swaps."""
    if buy_volume_usd is None and sell_volume_usd is None:
        return None
    return (buy_volume_usd or 0.0) - (sell_volume_usd or 0.0)


def buyer_growth(
    current_buyers: int | None, previous_buyers: int | None
) -> float | None:
    """CC = (Compradores_atuais - anteriores) / anteriores.

    Janelas equivalentes e não sobrepostas são responsabilidade do chamador.
    """
    if (
        current_buyers is None
        or previous_buyers is None
        or previous_buyers <= 0
    ):
        return None
    return (current_buyers - previous_buyers) / previous_buyers


def liquidity_mcap_ratio(
    liquidity_usd: float | None, market_cap: float | None
) -> float | None:
    """LMC = Liquidez_USD / Market_Cap."""
    if liquidity_usd is None or not market_cap or market_cap <= 0:
        return None
    return liquidity_usd / market_cap


def holder_growth(
    current_holders: int | None, previous_holders: int | None
) -> float | None:
    """CH = (Holders_atuais - anteriores) / anteriores."""
    if (
        current_holders is None
        or previous_holders is None
        or previous_holders <= 0
    ):
        return None
    return (current_holders - previous_holders) / previous_holders


def transactions_per_trader(
    total_transactions: int | None, unique_traders: int | None
) -> float | None:
    """TT = Total_Transações / Traders_Únicos — sinal auxiliar de bots."""
    if (
        total_transactions is None
        or unique_traders is None
        or unique_traders <= 0
    ):
        return None
    return total_transactions / unique_traders
