# Solution, Data & Risk Methodology Architecture

**Document ID:** DOC-ARCH-001  
**Version:** 1.0  

---

## 1. Layered System Architecture
1. **Data & Storage Layer:** 25-table normalized relational database (`database/models.py`) supporting PostgreSQL 16 and SQLite demonstration mode, plus analytical views (`database/views/analytical_views.sql`).
2. **Analytics & Risk Engine Layer (`src/`):**
   - `financial_ratios/calculator.py`: 12 null-safe corporate credit ratios.
   - `risk_engine/scorer.py` (**Model A**): Configurable YAML-weighted 0–100 composite score across 10 risk pillars.
   - `machine_learning/pipeline.py` (**Model B**): Borrower-disjoint 60/20/20 split comparing Logistic Regression, Random Forest, and Gradient Boosting.
   - `alert_engine/engine.py`: 20 EWS rules with SHA-256 deduplication and SLA tracking.
   - `stress_testing/engine.py`: Non-mutating shock simulation with simplified `ECL = PD × LGD × EAD`.
3. **Service Layer (`api/`):** FastAPI REST service with JWT auth, backend RBAC, and immutable `audit_logs`.
4. **Presentation & BI Layer (`app/`, `powerbi/`):** 8-page Streamlit application and Power BI Star Schema CSVs, DAX library, Power Query M scripts, and banking theme.

---

## 2. Diagram Catalogue
Editable source diagrams (Mermaid, BPMN 2.0 XML, Draw.io XML) are located in `diagrams/source/`:
- `diagrams/source/all_diagrams.md` (All 15 architecture, ERD, pipeline, sequence, and TOM diagrams)
- `diagrams/source/to_be_process.bpmn` (BPMN 2.0 XML)
- `diagrams/source/solution_architecture.drawio` (Draw.io XML)
