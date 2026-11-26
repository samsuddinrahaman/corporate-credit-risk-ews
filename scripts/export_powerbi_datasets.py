"""Export Power BI star schema dimension and fact CSVs from the CreditWatch EWS database."""

from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd

from database.session import engine
from src.config import BASE_DIR


def export_powerbi_star_schema() -> None:
    out_dir = BASE_DIR / "powerbi" / "datasets"
    out_dir.mkdir(parents=True, exist_ok=True)

    queries = {
        "dim_borrowers.csv": "SELECT borrower_id, company_name, industry_id, geography_id, business_constitution, incorporation_year, annual_turnover_inr, internal_credit_rating, external_credit_rating, relationship_manager_id, borrower_status FROM borrowers",
        "dim_industries.csv": "SELECT industry_id, industry_name, industry_subcategory, sector_cyclicality, industry_stress_score FROM industries",
        "dim_geographies.csv": "SELECT geography_id, city, state, region FROM geographies",
        "fact_facilities.csv": "SELECT facility_id, borrower_id, facility_type, exposure_category, sanctioned_amount_inr, disbursed_amount_inr, outstanding_principal_inr, interest_rate_pct, secured_status, credit_utilisation_pct, days_past_due, covenant_status FROM lending_facilities",
        "fact_risk_scores.csv": "SELECT score_id, borrower_id, scoring_date, composite_score, risk_category, scoring_version FROM risk_scores",
        "fact_model_predictions.csv": "SELECT prediction_id, borrower_id, prediction_date, predicted_pd_12m FROM model_predictions",
        "fact_alerts.csv": "SELECT alert_id, borrower_id, rule_id, severity, status, priority, assigned_to, metric_value, threshold_value, triggered_at, sla_due_at, sla_breached FROM alerts",
    }
    for fname, sql in queries.items():
        df = pd.read_sql(sql, con=engine)
        df.to_csv(out_dir / fname, index=False)
        print(f"Exported {fname}: {len(df)} rows")


if __name__ == "__main__":
    export_powerbi_star_schema()
