# Model Card — CreditWatch-PD-12M (Model B)

**Author:** Sheikh Samsuddin Rahaman  
**Model Version:** v1.0.0  
**Status:** Independent Portfolio Project — Simulated Banking Environment  

## 1. Intended Purpose
Estimate the 12-month probability of a **simulated** corporate borrower default (`simulated_default_12m`) to support risk-based prioritisation, early warning triage, and stress-testing sensitivity analysis.

> **Governance Guardrail:** This model is a decision-support tool only. It must **never** be used to autonomously approve, reject, or restructure a loan.

## 2. Target Definition & Prediction Horizon
- **Target:** `simulated_default_12m` (binary indicator generated in the synthetic banking simulation).
- **Horizon:** 12 months forward from the latest quarterly monitoring snapshot.

## 3. Features (17 Predictors)
Derived financial ratios (`debt_to_equity`, `current_ratio`, `quick_ratio`, `interest_coverage_ratio`, `dscr`, `ebitda_margin`, `net_profit_margin`, `revenue_growth_yoy`, `operating_cash_flow_ratio`, `ltv_ratio`, `credit_utilisation_ratio`), facility behaviour (`max_dpd`, `avg_utilisation_pct`, `covenant_breach_flag`), sector risk (`industry_stress_score`), and non-financial risk flags (`delayed_reporting_flag`, `high_severity_nfr_count`).

## 4. Methodology & Leakage Prevention
- **Models Compared:** Logistic Regression (`class_weight="balanced"`), Random Forest (`class_weight="balanced_subsample"`), Gradient Boosting (`GradientBoostingClassifier`).
- **Split Strategy:** Borrower-disjoint 60% Train / 20% Validation / 20% Holdout Test stratified on target. Only historical/latest snapshot features are used; future target information is strictly excluded.

## 5. Performance & Calibration
Actual measured metrics on the synthetic holdout test set are stored in `models/evaluation/model_metrics.json`, with ROC, Precision-Recall, Calibration, and Feature Importance charts in `models/evaluation/`.

## 6. Limitations & Bias Considerations
- **Synthetic Data:** Performance measured on synthetic data **does not establish real-world predictive validity**.
- **Calibration Drift:** Real-world corporate default rates fluctuate with macroeconomic cycles and RBI policy changes; periodic recalibration is mandatory before any production use.

## 7. Monitoring & Retraining Strategy
- Track Population Stability Index (PSI) on key ratios quarterly.
- Monitor Brier score and ROC-AUC drift monthly; trigger champion-challenger retraining if ROC-AUC drops > 0.05 or Brier score degrades > 0.03.
