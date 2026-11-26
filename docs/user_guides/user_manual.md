# CreditWatch EWS — User Manual

**Document ID:** DOC-USER-001  
**Target Audience:** Risk Analysts, Relationship Managers, Credit Risk Managers, Senior Management, Auditors, Administrators  

---

## 1. Signing In
Launch the Streamlit UI (`http://127.0.0.1:8501`). In the left sidebar, select a **Demo Account Preset** (e.g., `analyst_demo`, `crm_demo`, `admin_demo`) or enter credentials manually and click **Sign In**.

---

## 2. Application Modules (8 Pages)

1. **Executive Risk Dashboard:** View total borrowers, sanctioned/outstanding exposure (₹ Cr), High/Critical exposure at risk, open EWS alerts, illustrative ECL, and industry concentration charts.
2. **Borrower 360:** Search by Borrower ID or Company Name, filter by risk category, and inspect Model A score contributors, Model B 12-month PD, facilities, 12-quarter ratio trends, and synthetic non-financial risk events.
3. **Early Warning Centre:** Filter alerts by severity, status, and SLA breach. Authorized roles can transition alerts (`New Alert → Assigned → Under Review → Escalated / Action Required → Resolved → Closed`) and record investigation notes.
4. **Portfolio Risk Analysis:** Analyze regional exposure shares, internal credit rating distributions, and Top 15 borrower exposures.
5. **Scenario & Stress Testing:** Select Baseline, Moderate Stress, Severe Stress, or Custom sliders (Revenue, Interest Rate bps, Collateral, DPD shift) and run non-mutating ECL & migration simulations with CSV export.
6. **Model Performance & Explainability:** Inspect Model B holdout metrics (ROC-AUC, PR-AUC, Brier Score) and ROC/PR, Calibration, and Feature Importance charts.
7. **Management Information System (MIS):** Generate and download High-Risk Watchlist, Monthly Portfolio Summary, Industry Exposure, and SLA Breaches in **CSV** or formatted **Excel (.xlsx)**.
8. **Administration & Audit:** View all 20 EWS rules, update thresholds (with audit logging for Administrators), inspect immutable `audit_logs`, and review Data Quality check results.
