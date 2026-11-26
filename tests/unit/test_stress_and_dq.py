"""Unit tests for stress testing engine and data quality validator."""

import pandas as pd

from src.data_generation.generator import generate_synthetic_dataset
from src.data_validation.validator import run_data_quality_checks
from src.stress_testing.engine import run_stress_scenario


def test_stress_scenario_ecl_and_migration():
    df_snap = pd.DataFrame(
        [
            {
                "borrower_id": "BRW-00001",
                "company_name": "Test Corp",
                "industry_name": "Steel & Metals",
                "industry_stress_score": 55.0,
                "baseline_score": 32.0,
                "baseline_category": "Moderate",
                "baseline_pd": 0.04,
                "revenue_inr": 100_000_000.0,
                "ebitda_inr": 15_000_000.0,
                "interest_expense_inr": 3_000_000.0,
                "total_debt_inr": 120_000_000.0,
                "shareholder_equity_inr": 80_000_000.0,
                "current_assets_inr": 60_000_000.0,
                "current_liabilities_inr": 45_000_000.0,
                "operating_cash_flow_inr": 10_000_000.0,
                "sanctioned_amount_inr": 100_000_000.0,
                "ead_inr": 80_000_000.0,
                "max_dpd": 0,
                "credit_utilisation": 0.80,
                "collateral_value_inr": 100_000_000.0,
                "lgd_pct": 0.45,
            }
        ]
    )
    severe = run_stress_scenario(
        df_snap,
        {
            "revenue_shock_pct": -0.25,
            "interest_rate_shock_bps": 300,
            "opex_shock_pct": 0.12,
            "collateral_shock_pct": -0.25,
            "cashflow_shock_pct": -0.35,
            "industry_risk_addon": 20.0,
            "dpd_shift_days": 20,
        },
    )
    row = severe["borrower_results"].iloc[0]
    assert row["stressed_score"] > row["baseline_score"]
    assert row["stressed_pd"] > row["baseline_pd"]
    assert row["stressed_ecl_inr"] > row["baseline_ecl_inr"]
    assert round(row["stressed_pd"] * row["lgd_pct"] * row["ead_inr"], 2) == row["stressed_ecl_inr"]


def test_data_quality_checks_pass_on_synthetic_dev():
    datasets = generate_synthetic_dataset(profile="dev", export_files=False)
    dq = run_data_quality_checks(datasets)
    assert len(dq) >= 8
    assert all(r["status"] == "PASS" for r in dq)
