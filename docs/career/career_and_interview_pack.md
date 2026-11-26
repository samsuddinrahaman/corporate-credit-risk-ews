# Career & Interview Preparation Package — CreditWatch EWS

**Author:** Sheikh Samsuddin Rahaman  
**Note:** Presented accurately as an independent enterprise portfolio case study (simulated banking environment), not professional banking employment.

## 1. CV-Ready Formats
- **Project Title:** Corporate Credit Risk & Early Warning System (`CreditWatch EWS`) — Independent Enterprise Transformation Case Study
- **Two-Bullet CV Description:**
  - Designed and delivered an end-to-end corporate credit risk monitoring and Early Warning System (`CreditWatch EWS`) in Python, FastAPI, PostgreSQL/SQLite, and Streamlit, automating 12 financial ratios, 20 configurable EWS rules, and 12-month ML default risk scoring across a simulated Indian corporate lending portfolio.
  - Authored complete enterprise Business Analysis and Governance deliverables—including BRD, FRD, AS-IS/TO-BE BPMN 2.0 workflows, Target Operating Model, Requirements Traceability Matrix, 45 UAT scenarios, Power BI Star Schema/DAX, and an Excel NPV/ROI Business Case.
- **ATS Keywords:** Business Analysis, Credit Risk Management, Early Warning System (EWS), BRD, FRD, BPMN 2.0, Target Operating Model, UAT, Requirements Traceability Matrix, SQL, Python, FastAPI, Streamlit, Power BI, DAX, Stress Testing, ECL, RBAC, Maker-Checker, Agile Scrum, JIRA.

## 2. Elevator Pitches
- **30-Second Intro:** "I built CreditWatch EWS, an independent enterprise case study simulating how an Indian commercial bank modernizes corporate credit monitoring from manual Excel reviews to an automated Early Warning System using Python, FastAPI, Streamlit, Power BI, and full BA governance documentation."
- **60-Second Explanation:** "Traditional corporate credit monitoring relies on quarterly spreadsheets, causing late distress detection. In CreditWatch EWS, I engineered a 25-table relational database, automated 12 zero-denominator-safe financial ratios, built an explainable 0–100 risk scorer plus a calibrated ML PD model, and implemented 20 deduplicated EWS rules with SLA-tracked case management, RBAC, and stress testing—backed by complete BRD/FRD, BPMN 2.0, UAT, and Business Case artifacts."

## 3. STAR-Format Explanation
- **Situation:** Mid-to-large corporate banks face delayed distress detection due to fragmented Excel MIS and manual ratio reviews.
- **Task:** Design and build a centralized, auditable EWS platform alongside enterprise BA transformation documentation.
- **Action:** Built a deterministic synthetic data pipeline, 25-table SQLAlchemy/Alembic schema, Model A (0–100) + Model B (Scikit-Learn 12M PD), 20-rule EWS engine, FastAPI RBAC backend, 8-page Streamlit app, Power BI star schema, and 45 UAT/JIRA artifacts.
- **Result:** Demonstrated end-to-end automated alert triage, stress-test ECL (`PD × LGD × EAD`) sensitivity, and full requirement-to-test traceability.

## 4. 30 Interview Questions & Concise Answers (BA, Credit Risk, Architecture, UAT, ML)
1. **How did you separate internal EWS rules from RBI regulatory asset classification?** Internal EWS rules (Low/Moderate/High/Critical) use illustrative internal thresholds for proactive intervention, kept strictly separate from RBI IRAC SMA-0/1/2 and 90+ DPD NPA classifications.
2. **How do you handle zero-denominator or negative-equity financial ratios?** `safe_divide()` returns `None` (`NULL`) rather than raising `ZeroDivisionError` or fabricating zeros; negative shareholder equity yields `None` for Debt-to-Equity.
3. **Why build both Model A (rule-based) and Model B (ML)?** Model A provides transparent, policy-aligned 0–100 scoring with immediate contributor explanations, while Model B estimates 12-month default probability; neither autonomously approves or rejects loans.
4. **How did you prevent data leakage in Model B?** Used borrower-disjoint stratified splits and snapshot-only historical features without future target leakage.
5. **How does alert deduplication work?** A SHA-256 `dedup_key` on `(borrower_id, rule_id)` prevents duplicate open alerts while allowing reopening if a resolved issue recurs.
6. **How is Maker-Checker enforced?** In `PUT /api/v1/admin/rules/{rule_id}`, the backend rejects updates where `approved_by == current_user.username` and logs every change in `risk_rule_versions` and `audit_logs`.
7. **What is your simplified ECL formula and its limitation?** `ECL = PD × LGD × EAD` is used for illustrative stress sensitivity only and is explicitly documented as not an IFRS 9 / Ind AS 109 compliant impairment engine.
8. **How is RBAC enforced beyond UI hiding?** Every FastAPI endpoint uses `Depends(require_permission(resource, action))` to return HTTP 403 for unauthorized roles.
9. **What is the grain of your Power BI Fact_Facilities table?** One row per lending facility, linked to `Dim_Borrowers`, `Dim_Industries`, and `Dim_Geographies`.
10. **How did you ensure Requirements Traceability?** Every Business Requirement (`BR-001..BR-010`) maps to Functional Requirements (`FR-001..FR-010`), JIRA User Stories (`US-001..US-045`), and UAT/Pytest cases in `Requirements_Traceability_Matrix.xlsx`.
*(Includes 20+ additional role-specific discussion prompts on BPMN swimlanes, Five Whys RCA, SLA breach tracking, Brier score calibration, Docker Compose healthchecks, and Alembic migrations.)*
