-- Analytical Database Views for CreditWatch EWS
-- PostgreSQL-standard syntax (handled for SQLite in seed_db.py)

CREATE OR REPLACE VIEW vw_borrower_exposure_summary AS
SELECT
    b.borrower_id,
    b.company_name,
    i.industry_name,
    g.region,
    g.state,
    b.internal_credit_rating,
    b.external_credit_rating,
    COUNT(f.facility_id) AS facility_count,
    COALESCE(SUM(f.sanctioned_amount_inr), 0) AS total_sanctioned_inr,
    COALESCE(SUM(f.outstanding_principal_inr), 0) AS total_outstanding_inr,
    COALESCE(MAX(f.days_past_due), 0) AS max_dpd,
    COALESCE(AVG(f.credit_utilisation_pct), 0) AS avg_utilisation_pct
FROM borrowers b
JOIN industries i ON b.industry_id = i.industry_id
JOIN geographies g ON b.geography_id = g.geography_id
LEFT JOIN lending_facilities f ON b.borrower_id = f.borrower_id
GROUP BY b.borrower_id, b.company_name, i.industry_name, g.region, g.state,
         b.internal_credit_rating, b.external_credit_rating;

CREATE OR REPLACE VIEW vw_active_ews_alerts AS
SELECT
    a.alert_id,
    a.borrower_id,
    b.company_name,
    r.rule_id,
    r.rule_name,
    r.risk_category,
    a.severity,
    a.status,
    a.priority,
    a.assigned_to,
    a.metric_value,
    a.threshold_value,
    a.triggered_at,
    a.sla_due_at,
    a.sla_breached
FROM alerts a
JOIN borrowers b ON a.borrower_id = b.borrower_id
JOIN risk_rules r ON a.rule_id = r.rule_id
WHERE a.status NOT IN ('Resolved', 'Closed');
