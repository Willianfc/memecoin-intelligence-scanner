"""Routers da API v1."""

from app.api.routes import (
    admin, alerts, misc, overview, paper, signals, strategies, tokens, wallets,
)

__all__ = [
    "admin", "alerts", "misc", "overview", "paper",
    "signals", "strategies", "tokens", "wallets",
]
