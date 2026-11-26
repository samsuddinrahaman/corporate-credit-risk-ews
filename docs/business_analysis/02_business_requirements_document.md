# Business Requirements Document (BRD)

| Metadata | Value |
|---|---|
| **Document ID** | DOC-BA-002 |
| **Version** | 1.0 |
| **Author** | Sheikh Samsuddin Rahaman |
| **Date** | 2026-11-25 |
| **Status** | Approved (Simulated Portfolio Sign-Off) |
| **Intended Audience** | Credit Risk Committee, CRO, IT Architecture, Risk Analysts, QA |

## Business Requirements Register

| ID | Requirement | Business Driver | Acceptance Criteria |
|---|---|---|---|
| BR-001 | Centralise corporate borrower master, facility, and 12Q financial data | Eliminate fragmented silos | Single normalized DB with 100% referential integrity |
| BR-002 | Automate 12 derived financial ratios with zero-denominator guards | Eliminate manual Excel errors | Null-safe ratio engine matching documented formulas |
| BR-003 | Provide transparent 0–100 Model A risk scoring | Standardise risk assessment | Configurable YAML weights + top-5 contributor explanation |
| BR-004 | Estimate 12-month simulated default probability (Model B) | Proactive triage | Borrower-disjoint ML pipeline with ROC-AUC, PR-AUC, Brier |
| BR-005 | Automate 20 configurable Early Warning Signal rules | Early distress detection | Rules evaluated with deduplication & SLA tracking |
| BR-006 | Enforce structured Alert Lifecycle workflow | Timely escalation | State machine: New -> Assigned -> Review -> Escalated/Action -> Resolved -> Closed |
| BR-007 | Support Stress Testing & Scenario Analysis | Capital & watchlist planning | Baseline vs Moderate/Severe/Custom without mutating baseline |
| BR-008 | Deliver Executive, Borrower 360, Portfolio & MIS dashboards | Portfolio visibility | 8-page Streamlit app + downloadable CSV/XLSX MIS |
| BR-009 | Enforce Backend RBAC & Maker-Checker controls | Regulatory & internal control | 6 roles enforced at FastAPI layer; Maker != Checker |
| BR-010 | Maintain immutable audit logs for all risk decisions | Auditability | Every login, transition, rule change, and scenario logged |
