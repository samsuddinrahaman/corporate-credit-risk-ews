# Regulatory & Governance Mapping Matrix

| Metadata | Value |
|---|---|
| **Document ID** | DOC-REG-001 |
| **Version** | 1.0 |
| **Author** | Sheikh Samsuddin Rahaman |
| **Date** | 2026-11-25 |
| **Status** | Approved (Simulated Portfolio Sign-Off) |
| **Intended Audience** | Credit Risk Committee, CRO, IT Architecture, Risk Analysts, QA |

> **Disclaimer:** CreditWatch EWS is an independent portfolio project and is **not** a certified regulatory compliance system. Internal EWS thresholds are kept strictly separate from RBI regulatory asset classification.

| Regulatory / Governance Reference | Applicable Principle | System Control in CreditWatch EWS | Evidence / Limitation |
|---|---|---|---|
| RBI Prudential Norms on IRAC (Income Recognition, Asset Classification & Provisioning) | Monitoring of overdue days (SMA-0: 1-30d, SMA-1: 31-60d, SMA-2: 61-90d; NPA: >90d) | Tracks facility `days_past_due` & `delinquency_category` separately from internal EWS scores | Simulated data; not a core banking IRAC engine |
| RBI Fraud Risk Management / EWS & Red Flagged Accounts (RFA) Principles | Proactive monitoring of financial & non-financial early warning signals | 20 configurable EWS rules + synthetic NFR events + SLA escalation | Illustrative internal thresholds only |
| BCBS Principles for Sound Credit Risk Management & Model Risk | Independent model validation, explainability, human-in-the-loop | Model card, ROC/PR/Calibration evaluation, Model A contributor breakdown | Synthetic training data; no autonomous lending decisions |
| Internal Control / Maker-Checker Governance | Segregation of duties for sensitive policy/threshold changes | Backend check `approved_by != user.username` + `risk_rule_versions` + `audit_logs` | Portfolio-level RBAC demonstration |
