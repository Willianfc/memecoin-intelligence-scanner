"""Manipulation Risk Score — detecção heurística de manipulação.

Não é prova de manipulação — é sinal de risco investigável.
Retorna 0..1 (maior = mais suspeito) ou None se sem dados.
"""

from dataclasses import dataclass


@dataclass
class ManipulationInput:
    transactions_per_trader: float | None = None
    vmc: float | None = None                    # volume/mcap
    unique_traders: int | None = None
    total_transactions: int | None = None
    buy_sell_symmetry: float | None = None      # |buys - sells| / total
    top10_holders_pct: float | None = None
    price_change_24h: float | None = None


def manipulation_risk(inp: ManipulationInput) -> tuple[float | None, list[str]]:
    """Retorna (risco 0-1, lista de motivos)."""
    flags: list[str] = []
    score = 0.0
    signals = 0

    if inp.transactions_per_trader is not None:
        signals += 1
        if inp.transactions_per_trader > 10:
            score += 0.35
            flags.append(
                f"transações por trader muito alta ({inp.transactions_per_trader:.1f})"
            )
        elif inp.transactions_per_trader > 5:
            score += 0.15
            flags.append("transações por trader elevada")

    if inp.vmc is not None:
        signals += 1
        if inp.vmc > 10:
            score += 0.30
            flags.append(f"volume/mcap extremo ({inp.vmc:.1f}x) — possível wash trading")
        elif inp.vmc > 5:
            score += 0.15
            flags.append("volume/mcap anormal")

    if inp.buy_sell_symmetry is not None:
        signals += 1
        # simetria próxima de 0 com volume alto = possível wash
        if inp.buy_sell_symmetry < 0.05 and (inp.total_transactions or 0) > 500:
            score += 0.25
            flags.append("simetria extrema compra/venda com volume alto")

    if inp.top10_holders_pct is not None:
        signals += 1
        if inp.top10_holders_pct > 80:
            score += 0.25
            flags.append(f"concentração top10 de {inp.top10_holders_pct:.0f}%")
        elif inp.top10_holders_pct > 60:
            score += 0.10
            flags.append("concentração de holders elevada")

    if signals == 0:
        return None, []
    return min(1.0, score), flags
