"""Indicadores técnicos sobre candles reais.

Todas as funções exigem amostras mínimas; retornam None/dict com None
quando insuficientes. Usa pandas/numpy.
"""

from typing import Any

import numpy as np
import pandas as pd


def _to_df(candles: list[dict]) -> pd.DataFrame | None:
    if not candles:
        return None
    df = pd.DataFrame(candles)
    if df.empty or "close" not in df.columns:
        return None
    return df.sort_values("ts").reset_index(drop=True)


def ema(series: pd.Series, period: int) -> float | None:
    """EMA do último ponto; None se amostras < period."""
    if len(series) < period:
        return None
    return float(series.ewm(span=period, adjust=False).mean().iloc[-1])


def rsi(series: pd.Series, period: int = 14) -> float | None:
    """RSI clássico (Wilder). None se amostras insuficientes."""
    if len(series) < period + 1:
        return None
    delta = series.diff().dropna()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False).mean().iloc[-1]
    avg_loss = loss.ewm(alpha=1 / period, adjust=False).mean().iloc[-1]
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return float(100 - (100 / (1 + rs)))


def macd(
    series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9
) -> dict[str, float | None] | None:
    """MACD line, signal, histogram. None se amostras < slow+signal."""
    if len(series) < slow + signal:
        return None
    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    hist = macd_line - signal_line
    return {
        "macd": float(macd_line.iloc[-1]),
        "signal": float(signal_line.iloc[-1]),
        "histogram": float(hist.iloc[-1]),
    }


def atr(df: pd.DataFrame, period: int = 14) -> float | None:
    """Average True Range. Requer high/low/close."""
    if len(df) < period + 1 or not {"high", "low", "close"} <= set(df.columns):
        return None
    high_low = df["high"] - df["low"]
    high_close = (df["high"] - df["close"].shift()).abs()
    low_close = (df["low"] - df["close"].shift()).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return float(tr.ewm(alpha=1 / period, adjust=False).mean().iloc[-1])


def vwap(df: pd.DataFrame) -> float | None:
    """VWAP sobre a janela fornecida (preço típico ponderado por volume)."""
    if df.empty or not {"high", "low", "close", "volume_usd"} <= set(df.columns):
        return None
    typical = (df["high"] + df["low"] + df["close"]) / 3
    vol = df["volume_usd"].fillna(0)
    total_vol = vol.sum()
    if total_vol <= 0:
        return None
    return float((typical * vol).sum() / total_vol)


def bollinger_bands(
    series: pd.Series, period: int = 20, num_std: float = 2.0
) -> dict[str, float | None] | None:
    """Bandas de Bollinger (média, superior, inferior, %B, largura)."""
    if len(series) < period:
        return None
    mid = series.rolling(period).mean().iloc[-1]
    std = series.rolling(period).std().iloc[-1]
    if np.isnan(mid) or np.isnan(std):
        return None
    upper = mid + num_std * std
    lower = mid - num_std * std
    last = series.iloc[-1]
    pct_b = (last - lower) / (upper - lower) if upper != lower else None
    width = (upper - lower) / mid if mid else None
    return {
        "middle": float(mid),
        "upper": float(upper),
        "lower": float(lower),
        "pct_b": float(pct_b) if pct_b is not None else None,
        "width": float(width) if width is not None else None,
    }


def support_resistance(
    df: pd.DataFrame, window: int = 20
) -> dict[str, float | None] | None:
    """Suporte = mínima recente; resistência = máxima recente (exclui último candle)."""
    if len(df) < 5:
        return None
    recent = df.tail(window + 1).iloc[:-1]  # exclui candle atual
    if recent.empty:
        return None
    return {
        "support": float(recent["low"].min()),
        "resistance": float(recent["high"].max()),
    }


def realized_volatility(series: pd.Series, period: int = 20) -> float | None:
    """Volatilidade realizada — desvio padrão de retornos log."""
    if len(series) < period + 1:
        return None
    returns = np.log(series / series.shift()).dropna().tail(period)
    if returns.empty:
        return None
    return float(returns.std())


def detect_breakout(
    df: pd.DataFrame, resistance: float | None
) -> bool | None:
    """True se último close > resistência. None se dados insuficientes."""
    if resistance is None or df.empty:
        return None
    return bool(df["close"].iloc[-1] > resistance)


def detect_retest(
    df: pd.DataFrame, level: float | None, tolerance_pct: float = 3.0
) -> bool | None:
    """True se preço retornou próximo ao nível após toque anterior."""
    if level is None or len(df) < 3:
        return None
    last = df["close"].iloc[-1]
    return abs(last - level) / level * 100 <= tolerance_pct


def compute_technical_indicators(candles: list[dict]) -> dict[str, Any]:
    """Calcula todos os indicadores técnicos sobre candles ordenados por ts.

    Retorna dict com None onde amostras insuficientes.
    """
    df = _to_df(candles)
    out: dict[str, Any] = {
        "ema9": None, "ema21": None, "ema50": None,
        "rsi": None, "macd": None, "atr": None, "vwap": None,
        "bollinger": None, "support": None, "resistance": None,
        "breakout": None, "retest": None, "realized_volatility": None,
        "recent_high": None, "recent_low": None,
        "candles_used": 0,
    }
    if df is None or df.empty:
        return out

    close = df["close"].dropna()
    out["candles_used"] = len(df)
    out["ema9"] = ema(close, 9)
    out["ema21"] = ema(close, 21)
    out["ema50"] = ema(close, 50)
    out["rsi"] = rsi(close)
    out["macd"] = macd(close)
    out["atr"] = atr(df)
    out["vwap"] = vwap(df)
    out["bollinger"] = bollinger_bands(close)
    out["realized_volatility"] = realized_volatility(close)
    out["recent_high"] = float(df["high"].max())
    out["recent_low"] = float(df["low"].min())

    sr = support_resistance(df)
    if sr:
        out["support"] = sr["support"]
        out["resistance"] = sr["resistance"]
        out["breakout"] = detect_breakout(df, sr["resistance"])
        out["retest"] = detect_retest(df, sr["resistance"])
    return out
