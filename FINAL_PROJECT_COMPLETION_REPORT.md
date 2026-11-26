# Final Project Completion Report — CreditWatch EWS

**Project:** Corporate Credit Risk & Early Warning System (`CreditWatch EWS`)  
**Author:** Sheikh Samsuddin Rahaman  
**Date:** 2026-11-25  
**Status:** Independent Portfolio Project — Simulated Banking Environment

## 1. Deliverable Manifest & Validation Status

| Deliverable | File Location | Completion Status | Validation Status |
|---|---|---|---|
| Repository & Configs | `corporate-credit-risk-ews/` (`config/*.yaml`, `pyproject.toml`, `requirements.txt`) | Complete | Validated |
| Database ORM & Alembic | `database/models.py`, `database/session.py`, `alembic.ini`, `database/migrations/` | Complete | SQLite schema & views validated |
| Synthetic Data & DQ | `src/data_generation/generator.py`, `src/data_validation/validator.py`, `data/sample/` | Complete | 1,000-borrower `dev` profile seeded; 8/8 DQ checks PASS |
| Financial Ratios & Model A | `src/financial_ratios/calculator.py`, `src/risk_engine/scorer.py` | Complete | Unit-tested (100% / 98% coverage) |
| Model B ML Pipeline | `src/machine_learning/pipeline.py`, `models/evaluation/`, `models/model_cards/` | Complete | Trained LR/RF/GB; ROC/PR/Calibration PNGs & JSON saved |
| EWS Rules & Stress Testing | `src/alert_engine/engine.py`, `src/stress_testing/engine.py` | Complete | Unit & API-tested (95% / 100% coverage) |
| FastAPI Backend & RBAC | `api/main.py`, `api/deps.py`, `api/routers/` | Complete | Integration-tested via `TestClient` |
| Streamlit 8-Page App | `app/main.py`, `app/pages/dashboards.py`, `app/components/theme.py` | Complete | Source authored & DB-integrated |
| Power BI Assets | `powerbi/datasets/*.csv`, `powerbi/dax/dax_measures.dax`, `powerbi/power_query/`, `powerbi/themes/` | Complete | CSVs exported; manual PBIX assembly documented |
| BA, Governance & UAT Pack | `docs/business_analysis/`, `docs/regulatory/`, `docs/governance/`, `testing/uat/` | Complete | Markdown, DOCX, PDF, XLSX generated |
| Agile / JIRA & RTM | `project_management/jira/jira_backlog_export.csv`, `Requirements_Traceability_Matrix.xlsx` | Complete | 10 Epics, 45 Stories, 45 UAT scenarios |
| Executive Presentation | `presentation/CreditWatch_EWS_Executive_Presentation.pptx` | Complete | 15 slides with embedded ML ROC/PR chart |
| Career & Interview Pack | `docs/career/career_and_interview_pack.md` | Complete | CV bullets, STAR, 30+ Q&As |
| Docker, CI & MkDocs | `Dockerfile`, `docker-compose.yml`, `.github/workflows/ci.yml`, `mkdocs.yml` | Complete | Ruff & MkDocs strict build validated |
| Final ZIP Archive | `corporate-credit-risk-ews-v1.0.0.zip` | Complete | Packaged excluding `.venv/` & `site/` |

## 2. Known Limitations & Environment Constraints
- **Local Tooling:** `git`, `docker`, `psql`, `gh`, and `Power BI Desktop` were not installed on the build host. Consequently, local execution and testing ran against SQLite demonstration mode, Docker Compose was not executed locally, and no `.pbix` binary was fabricated.
- **Regulatory & Impairment Disclaimer:** This is an independent portfolio project using 100% synthetic data. Simplified `ECL = PD × LGD × EAD` is not an IFRS 9 / Ind AS 109 compliant impairment engine, and Model B metrics on synthetic data do not establish real-world predictive validity.

## 3. Reproducing Results
```powershell
cd corporate-credit-risk-ews
.\.venv\Scripts\python.exe -m database.seeds.seed_db --profile dev
.\.venv\Scripts\pytest.exe --cov=src --cov=api --cov-report=term-missing
.\.venv\Scripts\streamlit.exe run app/main.py
```
