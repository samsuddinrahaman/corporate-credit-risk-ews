# Technical Installation & Deployment Guide

**Document ID:** DOC-TECH-001  
**Version:** 1.0  
**Author:** Sheikh Samsuddin Rahaman  
**Last Updated:** 2026-11-26  

---

## 1. Prerequisites

| Component | Minimum Version | Notes |
|---|---|---|
| Python | 3.12+ (tested on 3.12 & 3.15.2) | Virtual environment recommended |
| Docker & Docker Compose | Docker 24+ / Compose v2 | Recommended for PostgreSQL 16 full stack |
| PostgreSQL | 16+ (optional for native local) | SQLite demonstration mode works out-of-the-box |
| Git | 2.40+ | Version control |

---

## 2. Local Setup (Windows 11 PowerShell)

```powershell
cd corporate-credit-risk-ews
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt

# Copy environment template
Copy-Item .env.example .env

# Seed database (dev = 1,000 borrowers; full = 10,000 borrowers)
python -m database.seeds.seed_db --profile dev
```

### Start Services Locally
```powershell
# Terminal 1: FastAPI Backend (http://127.0.0.1:8000/docs)
uvicorn api.main:app --reload --port 8000

# Terminal 2: Streamlit Dashboard (http://127.0.0.1:8501)
streamlit run app/main.py --server.port 8501
```

---

## 3. Local Setup (Linux / macOS)

```bash
cd corporate-credit-risk-ews
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env

python -m database.seeds.seed_db --profile dev
uvicorn api.main:app --host 127.0.0.1 --port 8000 &
streamlit run app/main.py --server.port 8501
```

---

## 4. Docker Compose Deployment (PostgreSQL 16 + FastAPI + Streamlit)

```bash
cd corporate-credit-risk-ews
docker compose up --build
```

- **PostgreSQL 16:** `localhost:5432` (healthchecked before `api` starts)
- **FastAPI:** `http://127.0.0.1:8000/docs`
- **Streamlit:** `http://127.0.0.1:8501`

To stop and remove containers:
```bash
docker compose down
```

---

## 5. Database Migrations (Alembic)

```powershell
# Check current revision
alembic current

# Create a new migration after modifying database/models.py
alembic revision --autogenerate -m "describe_change"

# Apply migrations
alembic upgrade head
```

---

## 6. Testing, Linting & Documentation Build

```powershell
# Lint
ruff check src api tests app/components app/pages

# Automated Tests with Coverage
pytest --cov=src --cov=api --cov-report=term-missing

# Build MkDocs Site
mkdocs build --strict
```

---

## 7. Troubleshooting

| Issue | Cause | Resolution |
|---|---|---|
| `docker` or `psql` not recognized in terminal | Terminal opened before PATH update | Restart terminal or refresh `$env:Path` from Registry |
| `401 Unauthorized` on API | Missing or expired JWT | Re-authenticate via `POST /api/v1/auth/login` |
| `403 Forbidden` on endpoint | Role lacks `(resource, action)` permission | Use a permitted role (e.g., `crm_demo` or `admin_demo`) |
| `Maker-checker violation` (`400`) | `approved_by` equals maker username | Provide a different checker username (e.g., `crm_demo`) |
