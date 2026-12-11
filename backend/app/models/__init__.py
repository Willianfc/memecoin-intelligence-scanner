"""Registro central de models — importado por init_db e Alembic futuro."""

from app.models.core import (
    ApiConfiguration,
    ApiUsage,
    Chain,
    CollectorState,
    Dex,
    SystemLog,
    User,
)
from app.models.token import Token, TokenHolder, TokenPair
from app.models.market import (
    Candle,
    LiquidityHistory,
    PriceHistory,
    TokenSnapshot,
    Transaction,
    VolumeHistory,
)
from app.models.wallet import (
    Wallet,
    WalletPerformance,
    WalletPosition,
    WalletTransaction,
)
from app.models.security import SecurityCheck
from app.models.scoring import OpportunityScore
from app.models.strategy import Strategy, StrategyConfiguration, StrategySignal
from app.models.paper import PaperAccount, PaperOrder, PaperPosition, PaperTrade
from app.models.backtest import BacktestResult, BacktestRun
from app.models.ml import MLFeature, MLModel, MLPrediction
from app.models.alert import Alert

__all__ = [
    "ApiConfiguration", "ApiUsage", "Chain", "CollectorState", "Dex",
    "SystemLog", "User",
    "Token", "TokenHolder", "TokenPair",
    "Candle", "LiquidityHistory", "PriceHistory", "TokenSnapshot",
    "Transaction", "VolumeHistory",
    "Wallet", "WalletPerformance", "WalletPosition", "WalletTransaction",
    "SecurityCheck",
    "OpportunityScore",
    "Strategy", "StrategyConfiguration", "StrategySignal",
    "PaperAccount", "PaperOrder", "PaperPosition", "PaperTrade",
    "BacktestResult", "BacktestRun",
    "MLFeature", "MLModel", "MLPrediction",
    "Alert",
]
