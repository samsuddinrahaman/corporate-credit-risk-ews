# Business Transformation: AS-IS, TO-BE, Gap Analysis, RCA, TOM & Change Plan

| Metadata | Value |
|---|---|
| **Document ID** | DOC-BA-005 |
| **Version** | 1.0 |
| **Author** | Sheikh Samsuddin Rahaman |
| **Date** | 2026-11-25 |
| **Status** | Approved (Simulated Portfolio Sign-Off) |
| **Intended Audience** | Credit Risk Committee, CRO, IT Architecture, Risk Analysts, QA |

## 1. AS-IS vs TO-BE Process Summary
- **AS-IS:** RMs collect quarterly financials via email/Excel; Credit Analysts manually compute ratios; delinquency is spotted after 30+ DPD; MIS takes 5–7 days.
- **TO-BE:** Automated ingestion -> DQ validation -> Ratio & Model A/B scoring -> 20 EWS rules -> SLA-tracked Case Management -> Real-time Executive & Power BI MIS.

## 2. Gap Analysis
| Capability | Current State | Target State | Gap | Priority |
|---|---|---|---|---|
| Early Warning Detection | Manual quarterly review | Automated 20-rule EWS engine | No automated rules/dedup | Critical |
| Risk Scoring | Subjective spreadsheets | Explainable 0–100 + ML PD | Lack of standardization | High |
| Audit Trail | Scattered emails | Immutable DB `audit_logs` | Control & compliance gap | Critical |

## 3. Root Cause Analysis (Five Whys & Fishbone)
- **Problem:** Delayed identification of distressed borrowers.
- **Why 1:** Alerts are only raised when DPD > 30. **Why 2:** Financial ratios aren't monitored between annual reviews. **Why 3:** Data sits in siloed spreadsheets. **Why 4:** No centralized database or rules engine exists. **Why 5:** Legacy monitoring lacked unified ownership and automated ETL.

## 4. Target Operating Model (TOM) & Stakeholder RACI
- **People:** Risk Analysts (triage), RMs (borrower context), Credit Risk Managers (escalation/resolution), Auditors (read-only oversight), Admins (maker-checker config).
- **Simulated Workshop Note:** *All stakeholder workshops, RACI sign-offs, and minutes are simulated for portfolio demonstration.*
