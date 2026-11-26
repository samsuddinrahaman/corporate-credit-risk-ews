"""Reproducible database seed & bootstrap pipeline for CreditWatch EWS."""

import argparse
from datetime import date, datetime, timedelta
import json

import pandas as pd
from sqlalchemy import text

from database.models import (
    Alert,
    AlertHistory,
    AuditLog,
    Borrower,
    Collateral,
    CreditRating,
    DataQualityResult,
    FinancialRatio,
    FinancialStatement,
    Geography,
    Industry,
    LendingFacility,
    ModelPrediction,
    ModelVersion,
    NonFinancialRiskEvent,
    Permission,
    Repayment,
    RiskRule,
    RiskScore,
    Role,
    User,
)
from database.session import Base, SessionLocal, engine
from src.alert_engine.engine import evaluate_borrower_rules
from src.config import BASE_DIR, load_yaml_config
from src.data_generation.generator import generate_synthetic_dataset
from src.data_validation.validator import run_data_quality_checks
from src.machine_learning.pipeline import FEATURE_COLUMNS, train_and_evaluate_models
from src.risk_engine.scorer import score_borrower
from src.security.auth import DEMO_ACCOUNTS, ROLE_PERMISSIONS, hash_password


def seed_database(profile: str = "dev", reset: bool = True) -> dict[str, int]:
    """Initialize schema, generate synthetic data, run ML & EWS scoring, and seed DB."""
    if reset:
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    # Apply analytical views (PostgreSQL uses CREATE OR REPLACE VIEW; SQLite uses CREATE VIEW IF NOT EXISTS)
    views_path = BASE_DIR / "database" / "views" / "analytical_views.sql"
    if views_path.exists():
        with engine.begin() as conn:
            sql_text = views_path.read_text(encoding="utf-8")
            if engine.dialect.name == "sqlite":
                sql_text = sql_text.replace("CREATE OR REPLACE VIEW", "CREATE VIEW IF NOT EXISTS")
            for stmt in [s.strip() for s in sql_text.split(";") if s.strip()]:
                conn.execute(text(stmt))

    datasets = generate_synthetic_dataset(profile=profile, export_files=True)
    dq_results = run_data_quality_checks(datasets)

    db = SessionLocal()
    try:
        # 1. Roles, Permissions, Demo Users
        role_map: dict[str, Role] = {}
        for role_name in ROLE_PERMISSIONS:
            r = Role(role_name=role_name, description=f"Simulated {role_name} role")
            db.add(r)
            db.flush()
            role_map[role_name] = r
            for res, act in ROLE_PERMISSIONS[role_name]:
                db.add(Permission(role_id=r.role_id, resource=res, action=act))

        for uname, fname, email, pwd, rname in DEMO_ACCOUNTS:
            db.add(
                User(
                    username=uname,
                    full_name=fname,
                    email=email,
                    password_hash=hash_password(pwd),
                    role_id=role_map[rname].role_id,
                    is_active=True,
                )
            )

        # 2. EWS Rules
        ews_cfg = load_yaml_config("ews_rules.yaml")
        for rule in ews_cfg["rules"]:
            db.add(
                RiskRule(
                    rule_id=rule["rule_id"],
                    rule_name=rule["rule_name"],
                    business_description=rule["business_description"],
                    metric=rule["metric"],
                    operator=rule["operator"],
                    threshold=float(rule["threshold"]),
                    severity=rule["severity"],
                    risk_category=rule["risk_category"],
                    recommended_action=rule["recommended_action"],
                    rule_owner=rule["rule_owner"],
                    version=rule["version"],
                    effective_date=date.fromisoformat(rule["effective_date"]),
                    sla_hours=int(rule["sla_hours"]),
                    is_active=True,
                )
            )

        # 3. Data Quality Results
        for dq in dq_results:
            db.add(DataQualityResult(**dq))

        db.commit()

        # 4. Bulk insert core synthetic tables via pandas.to_sql for speed
        for table_name in [
            "industries",
            "geographies",
            "borrowers",
            "lending_facilities",
            "collateral",
            "financial_statements",
            "financial_ratios",
            "repayments",
            "credit_ratings",
            "non_financial_risk_events",
        ]:
            df = datasets[table_name]
            if len(df) > 0:
                df.to_sql(table_name, con=engine, if_exists="append", index=False, chunksize=5000)

        # 5. Train Model B & Persist Predictions
        ml_out = train_and_evaluate_models(datasets, random_seed=42, save_artifacts=True)
        summary = ml_out["summary"]
        champ_name = summary["champion_model"]
        champ_metrics = summary["models"][champ_name]

        mv = ModelVersion(
            model_name="CreditWatch-PD-12M",
            version_tag="v1.0.0",
            algorithm=champ_name,
            roc_auc=champ_metrics["roc_auc"],
            pr_auc=champ_metrics["pr_auc"],
            brier_score=champ_metrics["brier_score"],
            recall_score=champ_metrics["recall"],
            precision_score=champ_metrics["precision"],
            f1_score=champ_metrics["f1_score"],
            is_champion=True,
        )
        db.add(mv)
        db.flush()

        feat_df = ml_out["feature_df"]
        probs = ml_out["champion_pipeline"].predict_proba(feat_df[FEATURE_COLUMNS])[:, 1]
        feat_df["predicted_pd_12m"] = probs

        # Latest statements & ratings for Model A & EWS rules
        latest_stmts = (
            datasets["financial_statements"].sort_values("period_end_date").groupby("borrower_id").last()
        )
        latest_ratings = datasets["credit_ratings"].set_index("borrower_id")
        rep_6m = (
            datasets["repayments"][datasets["repayments"]["monitoring_month"] >= "2025-10"]
            .groupby("borrower_id")
            .agg(
                missed_repayment_count_6m=("missed_repayment_count", "sum"),
                sched_sum=("scheduled_amount_inr", "sum"),
                act_sum=("actual_amount_inr", "sum"),
            )
        )

        risk_cfg = load_yaml_config("risk_weights.yaml")
        scoring_dt = date(2026, 3, 31)
        now_dt = datetime(2026, 4, 1, 9, 0, 0)

        score_objs = []
        pred_objs = []
        alert_objs = []
        hist_objs = []
        alert_counter = 1

        for idx, row in feat_df.iterrows():
            b_id = row["borrower_id"]
            st = latest_stmts.loc[b_id]
            rt = latest_ratings.loc[b_id]
            rp = rep_6m.loc[b_id]
            rep_cov = float(rp["act_sum"] / rp["sched_sum"]) if rp["sched_sum"] > 0 else 1.0

            metrics = {
                "max_dpd": float(row["max_dpd"]),
                "missed_repayment_count_6m": int(rp["missed_repayment_count_6m"]),
                "repayment_coverage_ratio": rep_cov,
                "credit_utilisation": float(row["avg_utilisation_pct"]) / 100.0,
                "utilisation_spike_qoq": 0.18 if row["avg_utilisation_pct"] > 90 else 0.04,
                "revenue_growth_yoy": None if pd.isna(row["revenue_growth_yoy"]) else float(row["revenue_growth_yoy"]),
                "ebitda_margin": None if pd.isna(row["ebitda_margin"]) else float(row["ebitda_margin"]),
                "net_profit_margin": None if pd.isna(row["net_profit_margin"]) else float(row["net_profit_margin"]),
                "current_ratio": None if pd.isna(row["current_ratio"]) else float(row["current_ratio"]),
                "debt_to_equity": None if pd.isna(row["debt_to_equity"]) else float(row["debt_to_equity"]),
                "interest_coverage_ratio": None if pd.isna(row["interest_coverage_ratio"]) else float(row["interest_coverage_ratio"]),
                "dscr": None if pd.isna(row["dscr"]) else float(row["dscr"]),
                "operating_cash_flow": float(st["operating_cash_flow_inr"]),
                "rating_downgrade_notches": abs(int(rt["notch_change"])) if int(rt["notch_change"]) < 0 else 0,
                "covenant_breach_flag": int(row["covenant_breach_flag"]),
                "ltv_ratio": None if pd.isna(row["ltv_ratio"]) else float(row["ltv_ratio"]),
                "delayed_reporting_flag": int(row["delayed_reporting_flag"]),
                "high_severity_nfr_count": int(row["high_severity_nfr_count"]),
                "industry_stress_score": float(row["industry_stress_score"]),
            }

            scored = score_borrower(metrics, risk_cfg)
            score_objs.append(
                RiskScore(
                    borrower_id=b_id,
                    scoring_date=scoring_dt,
                    composite_score=scored["composite_score"],
                    risk_category=scored["risk_category"],
                    top_contributors_json=scored["top_contributors_json"],
                    scoring_version=scored["scoring_version"],
                )
            )
            pred_objs.append(
                ModelPrediction(
                    borrower_id=b_id,
                    model_version_id=mv.model_version_id,
                    prediction_date=scoring_dt,
                    predicted_pd_12m=round(float(row["predicted_pd_12m"]), 4),
                    explanation_json=scored["top_contributors_json"],
                )
            )

            triggered = evaluate_borrower_rules(b_id, metrics, ews_cfg["rules"], now=now_dt)
            for al in triggered:
                al_id = f"ALT-{alert_counter:06d}"
                alert_counter += 1
                # Assign realistic workflow states for demonstration
                mod = alert_counter % 7
                status = "New Alert"
                assigned = None
                breached = False
                if mod in (1, 2):
                    status = "Assigned"
                    assigned = "analyst_demo"
                elif mod == 3:
                    status = "Under Review"
                    assigned = "analyst_demo"
                    breached = al["severity"] == "Critical"
                elif mod == 4:
                    status = "Escalated"
                    assigned = "crm_demo"
                    breached = True
                elif mod == 5:
                    status = "Resolved"
                    assigned = "analyst_demo"

                alert_objs.append(
                    Alert(
                        alert_id=al_id,
                        borrower_id=b_id,
                        rule_id=al["rule_id"],
                        severity=al["severity"],
                        status=status,
                        priority=al["priority"],
                        assigned_to=assigned,
                        metric_value=al["metric_value"],
                        threshold_value=al["threshold_value"],
                        triggered_at=now_dt - timedelta(days=mod),
                        sla_due_at=al["sla_due_at"] - timedelta(days=mod),
                        sla_breached=breached,
                        dedup_key=al["dedup_key"],
                    )
                )
                hist_objs.append(
                    AlertHistory(
                        alert_id=al_id,
                        from_status=None,
                        to_status=status,
                        changed_by="system_ews",
                        comment="Initial EWS rule evaluation",
                    )
                )

        db.bulk_save_objects(score_objs)
        db.bulk_save_objects(pred_objs)
        db.bulk_save_objects(alert_objs)
        db.bulk_save_objects(hist_objs)
        db.add(
            AuditLog(
                username="system",
                role_name="Administrator",
                action="DATABASE_SEEDED",
                resource_type="System",
                resource_id=profile,
                details_json=json.dumps({"borrowers": len(feat_df), "alerts": len(alert_objs)}),
            )
        )
        db.commit()

        return {
            "borrowers": len(feat_df),
            "facilities": len(datasets["lending_facilities"]),
            "repayments": len(datasets["repayments"]),
            "alerts": len(alert_objs),
        }
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed CreditWatch EWS database")
    parser.add_argument("--profile", default="dev", choices=["dev", "full"])
    args = parser.parse_args()
    counts = seed_database(profile=args.profile)
    print(f"Seeded CreditWatch EWS ({args.profile}): {counts}")
