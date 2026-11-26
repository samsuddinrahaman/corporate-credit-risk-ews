"""Unit tests for financial ratio calculations."""

from src.financial_ratios.calculator import compute_borrower_ratios, safe_divide


def test_safe_divide_zero_and_none():
    assert safe_divide(100.0, 0.0) is None
    assert safe_divide(None, 50.0) is None
    assert safe_divide(100.0, None) is None
    assert safe_divide(100.0, 40.0) == 2.5


def test_compute_borrower_ratios_standard():
    r = compute_borrower_ratios(
        revenue_inr=1000.0,
        ebitda_inr=200.0,
        ebit_inr=160.0,
        net_profit_inr=90.0,
        shareholder_equity_inr=400.0,
        current_assets_inr=300.0,
        current_liabilities_inr=200.0,
        total_debt_inr=500.0,
        interest_expense_inr=40.0,
        operating_cash_flow_inr=150.0,
        debt_service_obligation_inr=100.0,
        prior_year_revenue_inr=800.0,
        outstanding_principal_inr=300.0,
        collateral_value_inr=400.0,
        sanctioned_amount_inr=500.0,
        total_portfolio_outstanding_inr=10000.0,
    )
    assert r["debt_to_equity"] == 1.25
    assert r["current_ratio"] == 1.5
    assert r["quick_ratio"] == 1.05
    assert r["interest_coverage_ratio"] == 4.0
    assert r["dscr"] == 2.0
    assert r["ebitda_margin"] == 0.2
    assert r["net_profit_margin"] == 0.09
    assert r["revenue_growth_yoy"] == 0.25
    assert r["operating_cash_flow_ratio"] == 0.75
    assert r["ltv_ratio"] == 0.75
    assert r["credit_utilisation_ratio"] == 0.6
    assert r["exposure_concentration_ratio"] == 0.03


def test_compute_borrower_ratios_negative_equity_and_zero_denominators():
    r = compute_borrower_ratios(
        revenue_inr=0.0,
        ebitda_inr=-10.0,
        ebit_inr=-20.0,
        net_profit_inr=-30.0,
        shareholder_equity_inr=-50.0,
        current_assets_inr=100.0,
        current_liabilities_inr=0.0,
        total_debt_inr=200.0,
        interest_expense_inr=0.0,
        operating_cash_flow_inr=-15.0,
        debt_service_obligation_inr=0.0,
    )
    assert r["debt_to_equity"] is None
    assert r["current_ratio"] is None
    assert r["interest_coverage_ratio"] is None
    assert r["dscr"] is None
    assert r["ebitda_margin"] is None
