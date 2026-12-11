"""Testes do Opportunity Score — componentes, confiança, explicabilidade."""

from app.scoring.confidence import ManipulationInput, manipulation_risk
from app.scoring.engine import ScoreInput, compute_opportunity_score


def _full_input(**over):
    base = dict(
        buy_pressure=0.8,
        buy_pressure_is_approx=False,
        volume_acceleration=2.5,
        buyer_growth=0.6,
        smart_money_count=3,
        price_change_m5=2.0,
        price_change_h1=10.0,
        liquidity_usd=80_000,
        liquidity_mcap_ratio=0.12,
        holder_growth=0.15,
        websites=["https://x.com/a"],
        socials={"twitter": "x"},
        security_score=85.0,
        security_status="approved",
        manipulation_risk=0.1,
    )
    base.update(over)
    return ScoreInput(**base)


class TestOpportunityScore:
    def test_high_quality_score(self):
        r = compute_opportunity_score(_full_input())
        assert 0 <= r.score <= 100
        assert r.score > 60  # dados fortes → score alto
        assert r.data_confidence > 0.9
        assert r.signal_eligible

    def test_missing_data_lowers_confidence(self):
        r = compute_opportunity_score(
            ScoreInput(
                buy_pressure=0.8,
                volume_acceleration=2.0,
                price_change_h1=5.0,
                liquidity_usd=50_000,
            )
        )
        assert r.data_confidence < 0.6
        assert len(r.missing) > 3
        assert "explicação" not in r.explanation.lower() or len(r.explanation) > 10

    def test_security_rejection_blocks_signal(self):
        r = compute_opportunity_score(_full_input(security_status="rejected"))
        assert not r.signal_eligible

    def test_manipulation_blocks_signal(self):
        # risco crítico de manipulação bloqueia sinal operacional
        # (o score em si é auxiliar — spec seção 12)
        low = compute_opportunity_score(_full_input(manipulation_risk=0.05))
        high = compute_opportunity_score(_full_input(manipulation_risk=0.9))
        assert low.signal_eligible
        assert not high.signal_eligible

    def test_score_never_negative(self):
        r = compute_opportunity_score(ScoreInput())
        assert r.score >= 0
        assert r.adjusted_score >= 0


class TestManipulationRisk:
    def test_none_when_no_data(self):
        risk, flags = manipulation_risk(ManipulationInput())
        assert risk is None
        assert flags == []  # sem sinais → sem flags

    def test_high_tx_per_trader_flagged(self):
        risk, flags = manipulation_risk(
            ManipulationInput(
                transactions_per_trader=50.0,
                unique_traders=10,
                total_transactions=500,
            )
        )
        assert risk is not None and risk >= 0.35
        assert any("trader" in f for f in flags)

    def test_normal_activity_low_risk(self):
        risk, flags = manipulation_risk(
            ManipulationInput(
                transactions_per_trader=2.0,
                unique_traders=500,
                total_transactions=1000,
                vmc=0.3,
            )
        )
        assert risk is not None and risk < 0.4
