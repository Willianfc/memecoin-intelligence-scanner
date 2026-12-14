"""Schemas de saída da API — todos os campos opcionais refletem dados reais."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class TokenListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    chain_id: str
    address: str
    name: str | None = None
    symbol: str | None = None
    image_url: str | None = None
    discovered_at: datetime
    pair_created_at: datetime | None = None
    age_minutes: float | None = None
    last_price_usd: float | None = None
    last_market_cap: float | None = None
    last_liquidity_usd: float | None = None
    last_volume_24h: float | None = None
    last_opportunity_score: float | None = None
    last_data_confidence: float | None = None
    security_status: str | None = None
    smart_money_count: int = 0
    collect_priority: int = 0
    dex_id: str | None = None
    pair_address: str | None = None
    dexscreener_url: str | None = None
    explorer_url: str | None = None


class OpportunityRow(TokenListItem):
    volume_m5: float | None = None
    volume_h1: float | None = None
    volume_acceleration: float | None = None
    buy_pressure: float | None = None
    buy_pressure_is_approx: bool = True
    unique_buyers_m5: int | None = None
    price_change_m5: float | None = None
    price_change_h1: float | None = None
    price_change_24h: float | None = None
    score_classification: str | None = None
    strategy_signal: str | None = None


class ScoreOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    token_id: int
    score: float
    adjusted_score: float
    classification: str
    data_confidence: float
    security_score: float | None = None
    manipulation_risk: float | None = None
    explanation: str | None = None
    missing_fields: list | None = None
    breakdown: dict | None = None
    calculated_at: datetime


class SnapshotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    price_usd: float | None = None
    market_cap: float | None = None
    liquidity_usd: float | None = None
    volume_m5: float | None = None
    volume_h1: float | None = None
    volume_24h: float | None = None
    buys_m5: int | None = None
    sells_m5: int | None = None
    price_change_m5: float | None = None
    price_change_h1: float | None = None
    price_change_24h: float | None = None
    collected_at: datetime


class CandleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ts: datetime
    open: float | None = None
    high: float | None = None
    low: float | None = None
    close: float | None = None
    volume_usd: float | None = None


class SignalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    strategy_id: int
    token_id: int
    signal_type: str
    opportunity_score: float | None = None
    price_usd: float | None = None
    reason: str | None = None
    context: dict | None = None
    acted_on: bool
    created_at: datetime


class PaperPositionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    account_id: int
    token_id: int
    strategy_id: int
    status: str
    entry_price_usd: float | None = None
    entry_value_usd: float
    current_price_usd: float | None = None
    unrealized_pnl_usd: float | None = None
    realized_pnl_usd: float | None = None
    pnl_pct: float | None = None
    close_reason: str | None = None
    opened_at: datetime
    closed_at: datetime | None = None
    token_symbol: str | None = None
    token_address: str | None = None
    chain_id: str | None = None


class PaperAccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    strategy_id: int
    name: str
    starting_balance_usd: float
    balance_usd: float
    realized_pnl_usd: float
    open_positions_value_usd: float
    open_positions: int = 0
    total_trades: int = 0


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    alert_type: str
    severity: str
    title: str
    message: str
    token_id: int | None = None
    context: dict | None = None
    acknowledged: bool
    created_at: datetime


class StrategyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    key: str
    name: str
    description: str | None = None
    enabled: bool
    params: dict | None = None
    open_positions: int = 0
    total_signals: int = 0
    total_trades: int = 0
    realized_pnl_usd: float = 0.0


class WalletOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    chain_id: str
    address: str
    label: str | None = None
    is_smart_money: bool
    smart_score: float | None = None
    sample_size: int
    is_monitored: bool = False
    source: str | None = None
    identity_confidence: str | None = None
    last_activity_at: datetime | None = None
    closed_trades: int | None = None
    realized_pnl_usd: float | None = None
    win_rate: float | None = None
    profit_factor: float | None = None
    roi_pct: float | None = None


class WalletCreate(BaseModel):
    """Cadastro manual de wallet-alvo para monitoramento."""

    chain_id: str
    address: str
    label: str | None = None
    source: str | None = None
    identity_confidence: str = "unverified"  # confirmed|unverified|rumor
    notes: str | None = None
    is_monitored: bool = True


class WalletPatch(BaseModel):
    label: str | None = None
    is_monitored: bool | None = None
    identity_confidence: str | None = None
    notes: str | None = None


class WalletTxOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    wallet_id: int
    token_id: int
    side: str
    tx_type: str
    amount_token: float | None = None
    amount_usd: float | None = None
    price_usd: float | None = None
    tx_signature: str | None = None
    source: str
    block_timestamp: datetime


class OverviewStats(BaseModel):
    total_tokens: int
    active_chains: int
    new_tokens_1h: int
    new_tokens_24h: int
    opportunities: int
    rejected_tokens: int
    insufficient_data: int
    tokens_with_smart_money: int
    open_positions: int
    virtual_pnl_usd: float
    last_update: datetime | None = None
    workers: list[dict[str, Any]] = []
    providers: dict[str, Any] = {}
