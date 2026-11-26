"""Unit tests for Model A risk scoring and EWS alert engine."""

from src.alert_engine.engine import can_transition, evaluate_borrower_rules, make_dedup_key
from src.risk_engine.scorer import categorize_score, score_borrower


def test_risk_category_boundaries():
    assert categorize_score(0.0) == "Low"
    assert categorize_score(25.0) == "Low"
    assert categorize_score(25.5) == "Moderate"
    assert categorize_score(50.0) == "Moderate"
    assert categorize_score(50.5) == "High"
    assert categorize_score(75.0) == "High"
    assert categorize_score(75.5) == "Critical"
    assert categorize_score(100.0) == "Critical"


def test_score_borrower_healthy_vs_distressed():
    healthy = score_borrower(
        {
            "max_dpd": 0,
            "missed_repayment_count_6m": 0,
            "current_ratio": 1.8,
            "debt_to_equity": 0.9,
            "interest_coverage_ratio": 4.0,
            "ebitda_margin": 0.20,
            "dscr": 2.0,
            "operating_cash_flow": 50_000_000,
            "credit_utilisation": 0.50,
            "covenant_breach_flag": 0,
            "ltv_ratio": 0.55,
            "industry_stress_score": 25.0,
        }
    )
    distressed = score_borrower(
        {
            "max_dpd": 65,
            "missed_repayment_count_6m": 4,
            "current_ratio": 0.75,
            "debt_to_equity": 4.2,
            "interest_coverage_ratio": 0.8,
            "ebitda_margin": 0.02,
            "dscr": 0.75,
            "operating_cash_flow": -10_000_000,
            "credit_utilisation": 0.98,
            "covenant_breach_flag": 1,
            "ltv_ratio": 0.98,
            "industry_stress_score": 80.0,
            "high_severity_nfr_count": 2,
            "delayed_reporting_flag": 1,
        }
    )
    assert healthy["risk_category"] == "Low"
    assert distressed["risk_category"] == "Critical"
    assert len(distressed["top_contributors"]) == 5


def test_ews_alert_trigger_and_deduplication():
    metrics = {"max_dpd": 35, "dscr": 0.95, "covenant_breach_flag": 1}
    alerts = evaluate_borrower_rules("BRW-00001", metrics)
    rule_ids = {a["rule_id"] for a in alerts}
    assert {"EWS-001", "EWS-002", "EWS-013", "EWS-016"}.issubset(rule_ids)

    # Deduplication prevents duplicate active alerts
    dedup_keys = {make_dedup_key("BRW-00001", "EWS-002")}
    alerts_dedup = evaluate_borrower_rules("BRW-00001", metrics, existing_open_dedup_keys=dedup_keys)
    assert "EWS-002" not in {a["rule_id"] for a in alerts_dedup}


def test_alert_lifecycle_transitions():
    assert can_transition("New Alert", "Assigned") is True
    assert can_transition("Assigned", "Under Review") is True
    assert can_transition("Under Review", "Escalated") is True
    assert can_transition("Resolved", "Under Review") is True  # Reopen
    assert can_transition("New Alert", "Resolved") is False
