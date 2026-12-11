"""Simulador de execução — NUNCA execução perfeita.

Modela: slippage base + impacto de preço sobre liquidez + latência +
probabilidade de falha + liquidez insuficiente.
"""

import random
from dataclasses import dataclass


@dataclass
class ExecutionParams:
    fee_pct: float = 0.3                # % fee por operação
    base_slippage_pct: float = 0.5      # slippage mínimo
    impact_factor: float = 1.0          # multiplicador do impacto
    latency_ms_min: int = 200
    latency_ms_max: int = 1500
    failure_probability: float = 0.02   # 2% falhas aleatórias
    min_liquidity_usd: float = 5_000    # abaixo disso, execução falha
    max_position_liquidity_pct: float = 5.0  # ordem > 5% da liquidez falha


@dataclass
class ExecutionResult:
    success: bool
    executed_price: float | None
    filled_usd: float | None
    slippage_pct: float | None
    fee_usd: float | None
    latency_ms: int
    failure_reason: str | None = None


def simulate_execution(
    *,
    side: str,
    requested_usd: float,
    reference_price: float | None,
    liquidity_usd: float | None,
    params: ExecutionParams,
    rng: random.Random | None = None,
) -> ExecutionResult:
    """Simula execução de uma ordem.

    - side="buy": paga mais caro (slippage positivo)
    - side="sell": recebe menos (slippage positivo contra)
    """
    rng = rng or random.Random()
    latency = rng.randint(params.latency_ms_min, params.latency_ms_max)

    if reference_price is None or reference_price <= 0:
        return ExecutionResult(
            success=False, executed_price=None, filled_usd=None,
            slippage_pct=None, fee_usd=None, latency_ms=latency,
            failure_reason="preço de referência indisponível",
        )

    if liquidity_usd is None or liquidity_usd < params.min_liquidity_usd:
        return ExecutionResult(
            success=False, executed_price=None, filled_usd=None,
            slippage_pct=None, fee_usd=None, latency_ms=latency,
            failure_reason=(
                f"liquidez insuficiente ({liquidity_usd or 0:.0f} USD)"
            ),
        )

    # Ordem maior que X% da liquidez -> falha realista
    if requested_usd > liquidity_usd * (params.max_position_liquidity_pct / 100):
        return ExecutionResult(
            success=False, executed_price=None, filled_usd=None,
            slippage_pct=None, fee_usd=None, latency_ms=latency,
            failure_reason="ordem excede fração máxima da liquidez",
        )

    if rng.random() < params.failure_probability:
        return ExecutionResult(
            success=False, executed_price=None, filled_usd=None,
            slippage_pct=None, fee_usd=None, latency_ms=latency,
            failure_reason="falha simulada de execução (rede/DEX)",
        )

    # Impacto de preço ~ sqrt(size/liquidez) — modelagem AMM simplificada
    size_ratio = requested_usd / liquidity_usd
    impact_pct = params.impact_factor * (size_ratio ** 0.5) * 100
    slippage = params.base_slippage_pct + impact_pct + rng.uniform(0, 0.3)

    if side == "buy":
        executed_price = reference_price * (1 + slippage / 100)
    else:
        executed_price = reference_price * (1 - slippage / 100)

    fee = requested_usd * (params.fee_pct / 100)

    return ExecutionResult(
        success=True,
        executed_price=executed_price,
        filled_usd=requested_usd - fee,
        slippage_pct=round(slippage, 4),
        fee_usd=round(fee, 6),
        latency_ms=latency,
    )
