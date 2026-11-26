-- Core Analytical SQL Queries for CreditWatch EWS

-- 1. Portfolio Exposure by Industry and Risk Category
SELECT
    i.industry_name,
    rs.risk_category,
    COUNT(DISTINCT b.borrower_id) AS borrower_count,
    ROUND(SUM(f.outstanding_principal_inr) / 10000000.0, 2) AS outstanding_cr_inr
FROM borrowers b
JOIN industries i ON b.industry_id = i.industry_id
JOIN lending_facilities f ON b.borrower_id = f.borrower_id
JOIN risk_scores rs ON b.borrower_id = rs.borrower_id
GROUP BY i.industry_name, rs.risk_category
ORDER BY outstanding_cr_inr DESC;

-- 2. Top 20 Borrowers by Outstanding Exposure
SELECT
    b.borrower_id,
    b.company_name,
    i.industry_name,
    SUM(f.sanctioned_amount_inr) AS total_sanctioned_inr,
    SUM(f.outstanding_principal_inr) AS total_outstanding_inr,
    MAX(f.days_past_due) AS max_dpd
FROM borrowers b
JOIN industries i ON b.industry_id = i.industry_id
JOIN lending_facilities f ON b.borrower_id = f.borrower_id
GROUP BY b.borrower_id, b.company_name, i.industry_name
ORDER BY total_outstanding_inr DESC
LIMIT 20;

-- 3. Alert SLA Breach Summary by Severity
SELECT
    severity,
    COUNT(*) AS total_alerts,
    SUM(CASE WHEN sla_breached = 1 THEN 1 ELSE 0 END) AS breached_alerts,
    ROUND(100.0 * SUM(CASE WHEN sla_breached = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS breach_rate_pct
FROM alerts
GROUP BY severity;
