"""Testes dos indicadores fundamentais — valores exatos e Nones."""

import pytest

from app.indicators.metrics import (
    buy_pressure_count_approx,
    buy_pressure_usd,
    buyer_growth,
    classify_volume_acceleration,
    holder_growth,
    liquidity_mcap_ratio,
    net_flow_usd,
    transactions_per_trader,
    volume_acceleration,
    volume_mcap_ratio,
)


class TestVMC:
    def test_normal(self):
        assert volume_mcap_ratio(1_000_000, 5_000_000) == pytest.approx(0.2)

    def test_missing(self):
        assert volume_mcap_ratio(None, 100) is None
        assert volume_mcap_ratio(100, None) is None
        assert volume_mcap_ratio(100, 0) is None


class TestVolumeAcceleration:
    def test_ratio(self):
        # atual 240 vs média anterior 100 → 2.4x
        assert volume_acceleration(240, [100, 100, 100]) == pytest.approx(2.4)

    def test_insufficient_samples(self):
        assert volume_acceleration(100, [50, 60]) is None  # < 3 amostras
        assert volume_acceleration(None, [100] * 5) is None
        assert volume_acceleration(100, [0, 0, 0]) is None

    def test_classification(self):
        assert classify_volume_acceleration(0.5) == "deceleration"
        assert classify_volume_acceleration(1.2) == "normal"
        assert classify_volume_acceleration(1.8) == "growth"
        assert classify_volume_acceleration(2.5) == "strong_acceleration"
        assert classify_volume_acceleration(4.0) == "very_strong_acceleration"
        assert classify_volume_acceleration(None) is None


class TestBuyPressure:
    def test_usd(self):
        assert buy_pressure_usd(800, 200) == pytest.approx(0.8)

    def test_usd_missing(self):
        assert buy_pressure_usd(None, 100) is None
        assert buy_pressure_usd(100, None) is None
        assert buy_pressure_usd(0, 0) is None

    def test_count_approx(self):
        assert buy_pressure_count_approx(80, 20) == pytest.approx(0.8)
        assert buy_pressure_count_approx(0, 0) is None
        assert buy_pressure_count_approx(None, 5) is None


class TestNetFlow:
    def test_flow(self):
        assert net_flow_usd(5000, 2000) == 3000

    def test_one_side_missing_uses_zero(self):
        # apenas AMBOS None retornam None — lado ausente vira 0
        assert net_flow_usd(None, 100) == -100
        assert net_flow_usd(100, None) == 100
        assert net_flow_usd(None, None) is None


class TestGrowth:
    def test_buyer_growth(self):
        assert buyer_growth(150, 100) == pytest.approx(0.5)

    def test_buyer_growth_zero_prev(self):
        assert buyer_growth(10, 0) is None
        assert buyer_growth(10, None) is None

    def test_holder_growth(self):
        assert holder_growth(1100, 1000) == pytest.approx(0.1)
        assert holder_growth(100, None) is None


class TestLMC:
    def test_ratio(self):
        assert liquidity_mcap_ratio(50_000, 1_000_000) == pytest.approx(0.05)


class TestTxPerTrader:
    def test_ratio(self):
        assert transactions_per_trader(1000, 200) == 5.0

    def test_zero_traders(self):
        assert transactions_per_trader(100, 0) is None
        assert transactions_per_trader(100, None) is None
