"""Testes dos indicadores técnicos (EMA, RSI, ATR, breakout)."""

import pandas as pd
import pytest

from app.indicators.technical import (
    compute_technical_indicators,
    detect_breakout,
    realized_volatility,
)


def _candles(closes, volume=1000.0):
    """Candles como list[dict] — formato real consumido pelo agregador."""
    out = []
    for i, c in enumerate(closes):
        out.append(
            {
                "ts": f"2024-01-01T00:{i:02d}:00",
                "open": c,
                "high": c * 1.01,
                "low": c * 0.99,
                "close": c,
                "volume_usd": volume,
            }
        )
    return out


def _df(closes):
    return pd.DataFrame(
        {
            "high": [c * 1.01 for c in closes],
            "low": [c * 0.99 for c in closes],
            "close": closes,
        }
    )


class TestTechnical:
    def test_insufficient_candles(self):
        r = compute_technical_indicators(_candles([1.0] * 10))
        assert r["candles_used"] == 10
        assert r["rsi"] is None
        assert r["ema50"] is None

    def test_empty(self):
        r = compute_technical_indicators([])
        assert r["candles_used"] == 0
        assert r["rsi"] is None

    def test_rsi_bounds_uptrend(self):
        r = compute_technical_indicators(_candles([float(i) for i in range(1, 100)]))
        assert r["rsi"] is not None
        assert 0 <= r["rsi"] <= 100
        assert r["rsi"] > 90  # série crescente → RSI alto

    def test_ema_order_uptrend(self):
        r = compute_technical_indicators(_candles([float(i) for i in range(1, 80)]))
        assert r["ema9"] is not None and r["ema21"] is not None
        assert r["ema9"] > r["ema21"]

    def test_volatility_none_few_points(self):
        assert realized_volatility(pd.Series([1.0, 2.0])) is None

    def test_volatility_value(self):
        assert realized_volatility(pd.Series([1.0 + i * 0.01 for i in range(30)])) is not None

    def test_breakout_detected(self):
        # 25 candles laterais em 100 + rompimento em 115
        closes = [100.0] * 25 + [115.0]
        df = _df(closes)
        assert detect_breakout(df, 101.0) is True
        assert detect_breakout(df, 200.0) is False
        assert detect_breakout(df, None) is None

    def test_breakout_in_full_compute(self):
        closes = [100.0] * 30 + [115.0]
        r = compute_technical_indicators(_candles(closes))
        # resistência = máxima anterior ≈ 101 → 115 rompe
        assert r["breakout"] is True
        assert r["resistance"] is not None
