# Non-Functional Requirements (NFR) & Software Requirements Specification (SRS)

| Metadata | Value |
|---|---|
| **Document ID** | DOC-BA-004 |
| **Version** | 1.0 |
| **Author** | Sheikh Samsuddin Rahaman |
| **Date** | 2026-11-25 |
| **Status** | Approved (Simulated Portfolio Sign-Off) |
| **Intended Audience** | Credit Risk Committee, CRO, IT Architecture, Risk Analysts, QA |

## Non-Functional Requirements

| NFR ID | Category | Measurable Target |
|---|---|---|
| NFR-001 | Performance | API `/borrowers` & `/portfolio/summary` respond in < 500ms for 1,000-borrower dev profile |
| NFR-002 | Security | Passwords hashed with `bcrypt`; JWT HS256 expiry enforced; no secrets in Git |
| NFR-003 | Reliability | 100% referential integrity & balance sheet accounting identity verified by DQ suite |
| NFR-004 | Maintainability | Ruff/Black formatting, modular `src/` packages, >= 80% unit/integration test coverage on core logic |
| NFR-005 | Accessibility | Risk tiers communicated with both text badges and WCAG-contrasted colors |
| NFR-006 | Portability | Reproducible execution on Windows 11 PowerShell, Linux, and Docker Compose |
