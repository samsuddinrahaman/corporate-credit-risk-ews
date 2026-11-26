"""Scenario and Stress Testing Engine with Simplified ECL = PD * LGD * EAD.

Disclaimer: Uses a simplified illustrative ECL formula (PD * LGD * EAD).
Not an IFRS 9 or Ind AS 109 compliant impairment engine.
"""

from typing import Any

import numpy as np
import pandas as pd

from src.config import load_yaml_config
from src.financial_ratios.calculator import compute_borrower_ratios
from src.risk_engine.scorer import score_borrower


def run_stress_scenario(
    borrower_snapshots: pd.DataFrame,
    scenario_params: dict[str, Any],
) -> dict[str, Any]:
    """Simulate a stress scenario on borrower snapshots without mutating baseline data."""
    cfg_risk = load_yaml_config("risk_weights.yaml")
    rev_shock = float(scenario_params.get("revenue_shock_pct", 0.0))
    rate_bps = float(scenario_params.get("interest_rate_shock_bps", 0.0))
    opex_shock = float(scenario_params.get("opex_shock_pct", 0.0))
    col_shock = float(scenario_params.get("collateral_shock_pct", 0.0))
    cf_shock = float(scenario_params.get("cashflow_shock_pct", 0.0))
    ind_addon = float(scenario_params.get("industry_risk_addon", 0.0))
    dpd_shift = int(scenario_params.get("dpd_shift_days", 0))

    results = []
    for _, row in borrower_snapshots.iterrows():
        rev = float(row["revenue_inr"]) * (1.0 + rev_shock)
        # Opex shock compresses EBITDA further
        base_ebitda = float(row["ebitda_inr"])
        base_opex = max(0.0, float(row["revenue_inr"]) - base_ebitda)
        stressed_ebitda = rev - base_opex * (1.0 + opex_shock)
        stressed_ebit = stressed_ebitda - float(row["revenue_inr"]) * 0.025
        stressed_interest = float(row["interest_expense_inr"]) + float(row["total_debt_inr"]) * (rate_bps / 10000.0) / 4.0
        stressed_net_profit = (stressed_ebit - stressed_interest) * 0.75
        stressed_ocf = float(row["operating_cash_flow_inr"]) * (1.0 + cf_shock)
        stressed_dso = stressed_interest + float(row["total_debt_inr"]) * 0.045
        stressed_col = (
            float(row["collateral_value_inr"]) * (1.0 + col_shock)
            if pd.notna(row.get("collateral_value_inr")) and row.get("collateral_value_inr", 0) > 0
            else None
        )

        stressed_ratios = compute_borrower_ratios(
            revenue_inr=rev,
            ebitda_inr=stressed_ebitda,
            ebit_inr=stressed_ebit,
            net_profit_inr=stressed_net_profit,
            shareholder_equity_inr=float(row["shareholder_equity_inr"]),
            current_assets_inr=float(row["current_assets_inr"]),
            current_liabilities_inr=float(row["current_liabilities_inr"]),
            total_debt_inr=float(row["total_debt_inr"]),
            interest_expense_inr=stressed_interest,
            operating_cash_flow_inr=stressed_ocf,
            debt_service_obligation_inr=stressed_dso,
            outstanding_principal_inr=float(row["ead_inr"]),
            collateral_value_inr=stressed_col,
            sanctioned_amount_inr=float(row["sanctioned_amount_inr"]),
        )

        stressed_features = {
            "max_dpd": int(row["max_dpd"]) + dpd_shift,
            "missed_repayment_count_6m": int(row.get("missed_repayment_count_6m", 0)),
            "current_ratio": stressed_ratios["current_ratio"],
            "debt_to_equity": stressed_ratios["debt_to_equity"],
            "interest_coverage_ratio": stressed_ratios["interest_coverage_ratio"],
            "ebitda_margin": stressed_ratios["ebitda_margin"],
            "dscr": stressed_ratios["dscr"],
            "operating_cash_flow": stressed_ocf,
            "credit_utilisation": float(row.get("credit_utilisation", 0.6)),
            "covenant_breach_flag": int(row.get("covenant_breach_flag", 0)),
            "ltv_ratio": stressed_ratios["ltv_ratio"],
            "industry_stress_score": min(100.0, float(row.get("industry_stress_score", 45.0)) + ind_addon),
            "high_severity_nfr_count": int(row.get("high_severity_nfr_count", 0)),
            "delayed_reporting_flag": int(row.get("delayed_reporting_flag", 0)),
            "rating_downgrade_notches": int(row.get("rating_downgrade_notches", 0)),
        }

        scored = score_borrower(stressed_features, cfg_risk)
        base_score = float(row["baseline_score"])
        # Adverse stress scenarios should not improve a borrower's risk score
        is_adverse = rev_shock <= 0 and rate_bps >= 0 and col_shock <= 0 and dpd_shift >= 0
        stressed_score = max(base_score, scored["composite_score"]) if is_adverse else scored["composite_score"]
        score_delta = stressed_score - base_score

        base_pd = float(row["baseline_pd"])
        # Logit-space PD shift proportional to risk score deterioration
        base_pd_clipped = float(np.clip(base_pd, 0.001, 0.999))
        base_logit = np.log(base_pd_clipped / (1.0 - base_pd_clipped))
        stressed_logit = base_logit + 0.045 * score_delta
        stressed_pd = round(float(1.0 / (1.0 + np.exp(-stressed_logit))), 4)

        ead = float(row["ead_inr"])
        lgd = float(row.get("lgd_pct", 0.45))
        base_ecl = round(base_pd * lgd * ead, 2)
        stressed_ecl = round(stressed_pd * lgd * ead, 2)

        results.append(
            {
                "borrower_id": row["borrower_id"],
                "company_name": row.get("company_name", ""),
                "industry_name": row.get("industry_name", ""),
                "baseline_score": base_score,
                "stressed_score": stressed_score,
                "baseline_category": row["baseline_category"],
                "stressed_category": scored["risk_category"],
                "baseline_pd": base_pd,
                "stressed_pd": stressed_pd,
                "ead_inr": ead,
                "lgd_pct": lgd,
                "baseline_ecl_inr": base_ecl,
                "stressed_ecl_inr": stressed_ecl,
            }
        )

    df_res = pd.DataFrame(results)
    high_crit_mask = df_res["stressed_category"].isin(["High", "Critical"])
    base_hc_mask = df_res["baseline_category"].isin(["High", "Critical"])

    summary = {
        "borrower_count": len(df_res),
        "total_ead_inr": round(float(df_res["ead_inr"].sum()), 2),
        "baseline_ecl_inr": round(float(df_res["baseline_ecl_inr"].sum()), 2),
        "stressed_ecl_inr": round(float(df_res["stressed_ecl_inr"].sum()), 2),
        "ecl_increase_inr": round(float(df_res["stressed_ecl_inr"].sum() - df_res["baseline_ecl_inr"].sum()), 2),
        "baseline_high_critical_count": int(base_hc_mask.sum()),
        "stressed_high_critical_count": int(high_crit_mask.sum()),
        "baseline_exposure_at_risk_inr": round(float(df_res.loc[base_hc_mask, "ead_inr"].sum()), 2),
        "stressed_exposure_at_risk_inr": round(float(df_res.loc[high_crit_mask, "ead_inr"].sum()), 2),
        "downgraded_borrowers": int((df_res["stressed_score"] > df_res["baseline_score"] + 5.0).sum()),
    }
    return {"summary": summary, "borrower_results": df_res}
