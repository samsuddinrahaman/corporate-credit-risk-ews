"""Derived financial ratio calculations with explicit zero-denominator and missing-value handling."""

from typing import Optional


def safe_divide(numerator: Optional[float], denominator: Optional[float]) -> Optional[float]:
    """Safely divide two numbers, returning None if inputs are missing or denominator is zero."""
    if numerator is None or denominator is None or denominator == 0:
        return None
    return round(float(numerator) / float(denominator), 4)


def compute_borrower_ratios(
    revenue_inr: Optional[float],
    ebitda_inr: Optional[float],
    ebit_inr: Optional[float],
    net_profit_inr: Optional[float],
    shareholder_equity_inr: Optional[float],
    current_assets_inr: Optional[float],
    current_liabilities_inr: Optional[float],
    total_debt_inr: Optional[float],
    interest_expense_inr: Optional[float],
    operating_cash_flow_inr: Optional[float],
    debt_service_obligation_inr: Optional[float],
    prior_year_revenue_inr: Optional[float] = None,
    inventory_inr: Optional[float] = None,
    outstanding_principal_inr: Optional[float] = None,
    collateral_value_inr: Optional[float] = None,
    sanctioned_amount_inr: Optional[float] = None,
    total_portfolio_outstanding_inr: Optional[float] = None,
) -> dict[str, Optional[float]]:
    """Compute all 12 standardized corporate credit financial ratios.

    Assumptions:
    - Zero or negative shareholder equity yields None for Debt-to-Equity (meaningless/insolvent).
    - Quick ratio uses (Current Assets - Inventory) / Current Liabilities when inventory is provided;
      otherwise falls back to 0.70 * Current Assets / Current Liabilities as an illustrative proxy.
    - Zero denominators return None rather than infinity.
    """
    debt_to_equity = (
        safe_divide(total_debt_inr, shareholder_equity_inr)
        if shareholder_equity_inr and shareholder_equity_inr > 0
        else None
    )
    current_ratio = safe_divide(current_assets_inr, current_liabilities_inr)

    if current_assets_inr is not None and current_liabilities_inr:
        liquid_assets = (
            current_assets_inr - inventory_inr
            if inventory_inr is not None
            else current_assets_inr * 0.70
        )
        quick_ratio = safe_divide(max(liquid_assets, 0.0), current_liabilities_inr)
    else:
        quick_ratio = None

    icr = (
        safe_divide(ebit_inr, interest_expense_inr)
        if interest_expense_inr and interest_expense_inr > 0
        else None
    )
    dscr = (
        safe_divide(ebitda_inr, debt_service_obligation_inr)
        if debt_service_obligation_inr and debt_service_obligation_inr > 0
        else None
    )
    ebitda_margin = safe_divide(ebitda_inr, revenue_inr) if revenue_inr and revenue_inr > 0 else None
    net_profit_margin = (
        safe_divide(net_profit_inr, revenue_inr) if revenue_inr and revenue_inr > 0 else None
    )

    revenue_growth_yoy = (
        safe_divide(revenue_inr - prior_year_revenue_inr, prior_year_revenue_inr)
        if (revenue_inr is not None and prior_year_revenue_inr and prior_year_revenue_inr > 0)
        else None
    )
    ocf_ratio = safe_divide(operating_cash_flow_inr, current_liabilities_inr)
    ltv_ratio = (
        safe_divide(outstanding_principal_inr, collateral_value_inr)
        if collateral_value_inr and collateral_value_inr > 0
        else None
    )
    credit_utilisation_ratio = (
        safe_divide(outstanding_principal_inr, sanctioned_amount_inr)
        if sanctioned_amount_inr and sanctioned_amount_inr > 0
        else None
    )
    exposure_concentration_ratio = (
        safe_divide(outstanding_principal_inr, total_portfolio_outstanding_inr)
        if total_portfolio_outstanding_inr and total_portfolio_outstanding_inr > 0
        else None
    )

    return {
        "debt_to_equity": debt_to_equity,
        "current_ratio": current_ratio,
        "quick_ratio": quick_ratio,
        "interest_coverage_ratio": icr,
        "dscr": dscr,
        "ebitda_margin": ebitda_margin,
        "net_profit_margin": net_profit_margin,
        "revenue_growth_yoy": revenue_growth_yoy,
        "operating_cash_flow_ratio": ocf_ratio,
        "ltv_ratio": ltv_ratio,
        "credit_utilisation_ratio": credit_utilisation_ratio,
        "exposure_concentration_ratio": exposure_concentration_ratio,
    }
