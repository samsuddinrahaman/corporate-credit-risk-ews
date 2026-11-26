"""Model A: Configurable Explainable Rule-Based Early Warning Risk Scorer (0-100)."""

import json
from typing import Any

from src.config import load_yaml_config


def _linear_risk(val: float | None, healthy: float, critical: float, higher_is_worse: bool = True) -> float:
    """Map a metric linearly to a 0-100 sub-score. Missing values receive a conservative 50.0."""
    if val is None:
        return 50.0
    if higher_is_worse:
        if val <= healthy:
            return 10.0
        if val >= critical:
            return 95.0
        return round(10.0 + 85.0 * (val - healthy) / (critical - healthy), 2)
    else:
        if val >= healthy:
            return 10.0
        if val <= critical:
            return 95.0
        return round(10.0 + 85.0 * (healthy - val) / (healthy - critical), 2)


def categorize_score(score: float, categories: list[dict[str, Any]] | None = None) -> str:
    """Map a 0-100 risk score to Low, Moderate, High, or Critical."""
    if categories is None:
        categories = load_yaml_config("risk_weights.yaml")["risk_categories"]
    for cat in categories:
        if cat["min_score"] <= score <= cat["max_score"]:
            return str(cat["name"])
    return "Critical" if score > 75.0 else "Low"


def score_borrower(features: dict[str, Any], config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Compute explainable 0-100 composite risk score and top risk contributors."""
    if config is None:
        config = load_yaml_config("risk_weights.yaml")

    weights = config["component_weights"]
    th = config["thresholds"]

    dpd = float(features.get("max_dpd", 0) or 0)
    missed = float(features.get("missed_repayment_count_6m", 0) or 0)
    repay_score = min(100.0, _linear_risk(dpd, 0.0, th["dpd_critical"], True) * 0.7 + min(missed * 15.0, 100.0) * 0.3)

    liq_score = _linear_risk(features.get("current_ratio"), th["current_ratio_healthy"], th["current_ratio_critical"], False)
    lev_de = _linear_risk(features.get("debt_to_equity"), th["debt_to_equity_healthy"], th["debt_to_equity_critical"], True)
    lev_icr = _linear_risk(features.get("interest_coverage_ratio"), th["icr_healthy"], th["icr_critical"], False)
    lev_score = round(0.5 * lev_de + 0.5 * lev_icr, 2)

    prof_score = _linear_risk(features.get("ebitda_margin"), th["ebitda_margin_healthy"], th["ebitda_margin_critical"], False)
    cf_dscr = _linear_risk(features.get("dscr"), th["dscr_healthy"], th["dscr_critical"], False)
    ocf = features.get("operating_cash_flow")
    cf_ocf = 90.0 if (ocf is not None and ocf < 0) else 20.0
    cf_score = round(0.65 * cf_dscr + 0.35 * cf_ocf, 2)

    util_val = float(features.get("credit_utilisation", 0.6) or 0.6)
    util_score = _linear_risk(util_val, th["utilisation_healthy"], th["utilisation_critical"], True)

    cov_breach = 1 if features.get("covenant_breach_flag", 0) else 0
    cov_score = 95.0 if cov_breach else 10.0

    col_score = _linear_risk(features.get("ltv_ratio"), th["ltv_healthy"], th["ltv_critical"], True)
    ind_score = float(features.get("industry_stress_score", 45.0) or 45.0)

    nfr_count = int(features.get("high_severity_nfr_count", 0) or 0)
    delayed = int(features.get("delayed_reporting_flag", 0) or 0)
    downgrade = int(features.get("rating_downgrade_notches", 0) or 0)
    nfr_score = min(100.0, 10.0 + nfr_count * 40.0 + delayed * 25.0 + downgrade * 25.0)

    component_scores = {
        "repayment_performance": round(repay_score, 2),
        "liquidity": round(liq_score, 2),
        "leverage": round(lev_score, 2),
        "profitability": round(prof_score, 2),
        "cash_flow": round(cf_score, 2),
        "credit_utilisation": round(util_score, 2),
        "covenant_compliance": round(cov_score, 2),
        "collateral_adequacy": round(col_score, 2),
        "industry_risk": round(ind_score, 2),
        "non_financial_risk": round(nfr_score, 2),
    }

    weighted_contributions = {
        k: round(component_scores[k] * float(weights[k]), 2) for k in weights
    }
    composite = round(min(100.0, max(0.0, sum(weighted_contributions.values()))), 2)
    category = categorize_score(composite, config["risk_categories"])

    top_contributors = sorted(
        [
            {"component": k, "sub_score": component_scores[k], "weighted_points": v}
            for k, v in weighted_contributions.items()
        ],
        key=lambda x: x["weighted_points"],
        reverse=True,
    )[:5]

    return {
        "composite_score": composite,
        "risk_category": category,
        "component_scores": component_scores,
        "top_contributors": top_contributors,
        "top_contributors_json": json.dumps(top_contributors),
        "scoring_version": config["scoring_version"],
    }
