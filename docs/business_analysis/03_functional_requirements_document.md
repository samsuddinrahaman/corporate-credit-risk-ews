# Functional Requirements Document (FRD)

| Metadata | Value |
|---|---|
| **Document ID** | DOC-BA-003 |
| **Version** | 1.0 |
| **Author** | Sheikh Samsuddin Rahaman |
| **Date** | 2026-11-25 |
| **Status** | Approved (Simulated Portfolio Sign-Off) |
| **Intended Audience** | Credit Risk Committee, CRO, IT Architecture, Risk Analysts, QA |

## Functional Requirements Mapped to Business Requirements

| FR ID | BR ID | Module | Functional Specification |
|---|---|---|---|
| FR-001 | BR-001 | Data Pipeline | Generate deterministic synthetic data (`dev`/`full`) & run DQ checks |
| FR-002 | BR-002 | Financial Ratios | Compute Debt/Equity, Current, Quick, ICR, DSCR, EBITDA/Net Margin, LTV, Utilisation |
| FR-003 | BR-003 | Model A Scorer | Score borrowers 0–100 and classify into Low (0-25), Moderate (25-50), High (50-75), Critical (75-100) |
| FR-004 | BR-004 | Model B ML | Compare Logistic Regression, Random Forest, Gradient Boosting; persist champion PD |
| FR-005 | BR-005 | EWS Engine | Evaluate 20 YAML-configured rules with SHA-256 deduplication keys |
| FR-006 | BR-006 | Case Management | Allow assignment, investigation notes, escalation, resolution, and reopening |
| FR-007 | BR-007 | Stress Testing | Apply revenue, rate, opex, collateral, and DPD shocks; compute simplified ECL |
| FR-008 | BR-008 | Streamlit UI | Provide Borrower 360 search, interactive Plotly charts, and Excel/CSV MIS exports |
| FR-009 | BR-009 | Security / API | Authenticate via JWT; enforce role permissions on all REST endpoints |
| FR-010 | BR-010 | Audit & Admin | Log rule threshold updates with version history and maker-checker validation |
