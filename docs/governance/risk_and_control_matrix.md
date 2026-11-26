# Risk & Control Matrix (RCM)

| Metadata | Value |
|---|---|
| **Document ID** | DOC-GOV-001 |
| **Version** | 1.0 |
| **Author** | Sheikh Samsuddin Rahaman |
| **Date** | 2026-11-25 |
| **Status** | Approved (Simulated Portfolio Sign-Off) |
| **Intended Audience** | Credit Risk Committee, CRO, IT Architecture, Risk Analysts, QA |

| Risk ID | Risk Description | Category | Control Description | Type | Owner | Residual Risk |
|---|---|---|---|---|---|---|
| RSK-001 | Unauthorized modification of EWS thresholds | Access & Control | RBAC (`rules:configure`) + Maker-Checker validation + `risk_rule_versions` | Preventive | Administrator | Low |
| RSK-002 | Duplicate alert fatigue for analysts | Operational | SHA-256 `(borrower_id, rule_id)` deduplication on open alerts | Preventive | Head of Credit Monitoring | Low |
| RSK-003 | Data leakage in ML PD model | Model Risk | Borrower-disjoint split + snapshot-only features | Preventive | Credit Risk Analytics Lead | Low |
| RSK-004 | Missing / zero-denominator ratio crash | Data Integrity | `safe_divide()` returning `None` + automated DQ suite | Detective | Data Engineering Lead | Low |
| RSK-005 | Unaudited alert resolution | Governance | Immutable `alert_history` & `audit_logs` + CRM-only resolution | Detective | Internal Audit | Low |
