# REST API Reference & RBAC Matrix

**Document ID:** DOC-TECH-002  
**Base URL:** `http://127.0.0.1:8000` | **Interactive Docs:** `/docs` (Swagger) and `/redoc`

---

## 1. Authentication
All `/api/v1/*` endpoints (except `/api/v1/health` and `/api/v1/auth/login`) require a JWT Bearer token:
```http
Authorization: Bearer <access_token>
```

| Method | Endpoint | Description | Required Permission |
|---|---|---|---|
| `GET` | `/api/v1/health` | Service health check | Public |
| `POST` | `/api/v1/auth/login` | Issue JWT access token | Public |
| `GET` | `/api/v1/auth/me` | Current user profile | Authenticated |
| `GET` | `/api/v1/borrowers` | Paginated, filterable borrower list | `borrowers:read` |
| `GET` | `/api/v1/borrowers/{borrower_id}` | Full Borrower 360 profile | `borrowers:read` |
| `GET` | `/api/v1/alerts` | Filterable EWS alerts queue | `alerts:read` |
| `POST` | `/api/v1/alerts/{alert_id}/assign` | Assign alert to analyst/manager | `alerts:assign` |
| `POST` | `/api/v1/alerts/{alert_id}/transition` | Transition alert status | `alerts:investigate` |
| `POST` | `/api/v1/alerts/{alert_id}/notes` | Add investigation note | `alerts:read` |
| `GET` | `/api/v1/portfolio/summary` | Executive portfolio KPIs | `portfolio:read` |
| `GET` | `/api/v1/portfolio/industry-exposure` | Industry concentration breakdown | `portfolio:read` |
| `POST` | `/api/v1/portfolio/scenarios/run` | Execute stress scenario | `scenarios:run` |
| `GET` | `/api/v1/portfolio/reports/export` | Export watchlist (`csv` or `xlsx`) | `reports:read` |
| `GET` | `/api/v1/admin/rules` | List 20 EWS rules | `rules:read` |
| `PUT` | `/api/v1/admin/rules/{rule_id}` | Update rule threshold (Maker-Checker) | `rules:configure` |
| `GET` | `/api/v1/admin/audit-logs` | Immutable audit trail | `audit_logs:read` |
| `GET` | `/api/v1/admin/data-quality` | Latest DQ check results | `portfolio:read` |

---

## 2. Role-Based Access Control (RBAC)

| Role | Borrowers & Portfolio | Alert Triage | Resolve Alerts | Run Scenarios | Configure Rules | Audit Logs |
|---|---|---|---|---|---|---|
| **Risk Analyst** | Read | Investigate / Escalate | No | Read | No | No |
| **Relationship Manager** | Read | Comment only | No | No | No | No |
| **Credit Risk Manager** | Read | Assign / Investigate / Escalate | Yes | Yes | Approve | No |
| **Senior Management** | Read | Read | No | Yes | No | No |
| **Auditor** | Read | Read | No | No | No | Read-Only |
| **Administrator** | Read | Full | Yes | Yes | Configure (Maker) | Read |
