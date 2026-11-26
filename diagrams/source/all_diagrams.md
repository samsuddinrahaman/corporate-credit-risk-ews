# CreditWatch EWS — Editable Mermaid Diagrams (All 15 Required Views)

## 1. High-Level Solution Architecture
```mermaid
flowchart LR
    SRC[Core Banking / Financials / NFR Events] --> ETL[Python Data Pipeline & DQ Validator]
    ETL --> DB[(PostgreSQL / SQLite)]
    DB --> ENG[Model A Scorer + EWS Engine + Model B ML]
    ENG --> API[FastAPI REST + RBAC + Audit]
    API --> UI[Streamlit 8-Page App]
    DB --> BI[Power BI Star Schema]
```

## 2. Technical System Architecture
```mermaid
flowchart TB
    User[Bank Risk Users] --> ST[Streamlit Frontend :8501]
    User --> API[FastAPI Backend :8000]
    ST --> ORM[SQLAlchemy 2.0]
    API --> ORM
    ORM --> PG[(PostgreSQL 16 / SQLite)]
    API --> ML[Scikit-Learn Champion Model]
```

## 3. Data Pipeline Architecture
```mermaid
flowchart LR
    GEN[Synthetic Generator] --> RAW[data/raw CSV & Parquet]
    RAW --> RAT[Financial Ratio Calculator]
    RAT --> PROC[data/processed]
    PROC --> DQ[Data Quality Validator]
    DQ --> LOAD[DB Bulk Loader]
```

## 4. Entity Relationship Diagram (Core)
```mermaid
erDiagram
    INDUSTRIES ||--o{ BORROWERS : classifies
    GEOGRAPHIES ||--o{ BORROWERS : locates
    BORROWERS ||--o{ LENDING_FACILITIES : holds
    LENDING_FACILITIES ||--o{ COLLATERAL : secured_by
    BORROWERS ||--o{ FINANCIAL_STATEMENTS : reports
    BORROWERS ||--o{ FINANCIAL_RATIOS : derives
    LENDING_FACILITIES ||--o{ REPAYMENTS : schedules
    BORROWERS ||--o{ RISK_SCORES : receives
    BORROWERS ||--o{ ALERTS : triggers
```

## 5. AS-IS Manual Credit Monitoring Process
```mermaid
flowchart TD
    A[RM Collects Excel Statements] --> B[Manual Ratio Entry]
    B --> C[Quarterly Static Review]
    C --> D{Delinquency Spotted Late?}
    D -->|Yes| E[Email Escalation & Delayed Action]
    D -->|No| F[No Alert Until Next Quarter]
```

## 6. TO-BE Automated EWS Process
```mermaid
flowchart TD
    A[Automated Data Ingestion] --> B[DQ Checks & Ratio Calculation]
    B --> C[Model A Scoring & 20 EWS Rules]
    C --> D{Alert Triggered?}
    D -->|Yes| E[Auto-Assign & SLA Timer]
    E --> F[Analyst Investigation & Notes]
    F --> G[CRM Escalation / Resolution + Audit Log]
```

## 7. Alert Lifecycle Process
```mermaid
stateDiagram-v2
    [*] --> NewAlert
    NewAlert --> Assigned
    Assigned --> UnderReview
    UnderReview --> Escalated
    UnderReview --> ActionRequired
    Escalated --> ActionRequired
    ActionRequired --> Resolved
    UnderReview --> Resolved
    Resolved --> Closed
    Resolved --> UnderReview : Reopen
```

## 8. Risk Scoring Workflow (Model A)
```mermaid
flowchart LR
    M[10 Risk Components] --> W[YAML Configurable Weights]
    W --> S[0-100 Composite Score]
    S --> C{Category}
    C -->|0-25| L[Low]
    C -->|25-50| MOD[Moderate]
    C -->|50-75| H[High]
    C -->|75-100| CR[Critical]
```

## 9. Machine Learning Pipeline (Model B)
```mermaid
flowchart LR
    F[17 Snapshot Features] --> S[Borrower-Disjoint 60/20/20 Split]
    S --> T[Train LR, RF, GB]
    T --> E[Evaluate ROC-AUC, PR-AUC, Brier]
    E --> CH[Select Champion Model]
```

## 10. Scenario Analysis Workflow
```mermaid
flowchart LR
    B[Baseline Snapshot] --> SH[Apply Revenue/Rate/Collateral Shocks]
    SH --> RE[Recompute Ratios, Score & PD]
    RE --> ECL[Simplified ECL = PD * LGD * EAD]
    ECL --> EXP[Export Comparison Report]
```

## 11. User Role & Permission Architecture
```mermaid
flowchart TB
    JWT[JWT Bearer Auth] --> RBAC{Backend RBAC Guard}
    RBAC --> RA[Risk Analyst]
    RBAC --> RM[Relationship Manager]
    RBAC --> CRM[Credit Risk Manager]
    RBAC --> SM[Senior Management]
    RBAC --> AUD[Auditor - Read Only]
    RBAC --> ADM[Administrator - Maker/Checker]
```

## 12. Target Operating Model (TOM)
```mermaid
flowchart TB
    GOV[Credit Risk Committee & Governance] --> PPL[People: Analysts, RMs, CRMs]
    GOV --> PRC[Process: TO-BE EWS & SLA]
    GOV --> TECH[Tech: FastAPI, Streamlit, Power BI]
    GOV --> DATA[Data: Star Schema & DQ Controls]
```

## 13. API Interaction Diagram
```mermaid
sequenceDiagram
    Client->>FastAPI: POST /api/v1/auth/login
    FastAPI-->>Client: JWT Access Token
    Client->>FastAPI: GET /api/v1/borrowers (Bearer JWT)
    FastAPI->>RBAC: Verify borrowers:read
    RBAC-->>FastAPI: Authorized
    FastAPI-->>Client: Paginated Borrower JSON
```

## 14. Deployment Architecture
```mermaid
flowchart LR
    DC[Docker Compose] --> PG[(PostgreSQL 16)]
    DC --> API[FastAPI Container :8000]
    DC --> UI[Streamlit Container :8501]
    API --> PG
    UI --> PG
```

## 15. Data Lineage Diagram
```mermaid
flowchart LR
    SYN[generator.py] --> CSV[data/raw & processed]
    CSV --> DB[(Relational DB)]
    DB --> PBI[powerbi/datasets Star Schema]
    DB --> MIS[Excel/CSV MIS Exports]
```
