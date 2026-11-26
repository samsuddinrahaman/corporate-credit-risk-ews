# Corporate Credit Risk & Early Warning System (`CreditWatch EWS`)

**Author:** Sheikh Samsuddin Rahaman  
**Project Status:** Independent Enterprise Portfolio Case Study — Simulated Banking Environment  
**Domain:** Indian Corporate Lending, Wholesale Banking, Credit Risk & Early Warning Signals (INR ₹, April–March FY)

> **Disclaimer:** This is an independent portfolio project using 100% synthetic data. It has not been commissioned, deployed, or endorsed by any financial institution and is not a certified regulatory compliance system.

## Executive Summary
`CreditWatch EWS` demonstrates an end-to-end banking transformation from manual Excel credit monitoring to an automated, auditable Early Warning System featuring:
- **Deterministic Synthetic Banking Data:** Configurable `dev` (1,000 borrowers) and `full` (10,000 borrowers, 18,000+ facilities, 360,000+ monitoring rows) profiles.
- **Dual Credit Risk Methodology:**
  - **Model A:** Configurable, explainable 0–100 rule-based risk scorer across 10 weighted components.
  - **Model B:** Calibrated Scikit-Learn 12-month simulated default probability (`LogisticRegression`, `RandomForest`, `GradientBoosting`).
- **20-Rule Early Warning Engine:** Automated alert generation, SHA-256 deduplication, SLA tracking, and full lifecycle workflow (`New Alert → Assigned → Under Review → Escalated / Action Required → Resolved → Closed`).
- **Scenario & Stress Testing:** Baseline, Moderate Stress, Severe Stress, and Custom shocks with simplified `ECL = PD × LGD × EAD`.
- **Enterprise Application & BI:** FastAPI REST API with JWT + 6-role RBAC + Maker-Checker controls, 8-page Streamlit dashboard, and Power BI Star Schema / DAX assets.

## Architecture
![CreditWatch EWS Technical Stack & Architecture](diagrams/exports/creditwatch_stack.png)

## Quickstart (Windows PowerShell)
```powershell
cd corporate-credit-risk-ews
.\.venv\Scripts\Activate.ps1
python -m database.seeds.seed_db --profile dev
# Terminal 1: FastAPI
uvicorn api.main:app --reload --port 8000
# Terminal 2: Streamlit
streamlit run app/main.py --server.port 8501
```

## Quickstart (Docker Compose)
```bash
docker compose up --build
```

## Local-Only Demo Accounts
| Username | Password | Role |
|---|---|---|
| `analyst_demo` | `Analyst@123` | Risk Analyst |
| `rm_demo` | `RmDemo@123` | Relationship Manager |
| `crm_demo` | `CrmDemo@123` | Credit Risk Manager |
| `exec_demo` | `ExecDemo@123` | Senior Management |
| `auditor_demo` | `Audit@123` | Auditor (Read-Only) |
| `admin_demo` | `Admin@123` | Administrator (Maker-Checker) |

## Testing & Documentation
```powershell
.\.venv\Scripts\pytest.exe --cov=src --cov=api --cov-report=term-missing
.\.venv\Scripts\mkdocs.exe build
```

## Licence
MIT License — see [LICENSE](LICENSE).
