"""Portfolio analytics, stress testing, and MIS reporting router."""

import json

import pandas as pd
from fastapi import APIRouter, Depends, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from api.deps import record_audit, require_permission
from api.schemas.common import ScenarioRunRequest
from database.models import (
    Alert,
    Borrower,
    Collateral,
    FinancialStatement,
    Industry,
    LendingFacility,
    ModelPrediction,
    RiskScore,
    Scenario,
    ScenarioResult,
    User,
)
from database.session import get_db
from src.reporting.mis_generator import dataframe_to_csv_bytes, dataframe_to_formatted_excel
from src.stress_testing.engine import run_stress_scenario

router = APIRouter(prefix="/api/v1/portfolio", tags=["Portfolio & Scenarios"])


@router.get("/summary")
def get_portfolio_summary(
    _user: User = Depends(require_permission("portfolio", "read")),
    db: Session = Depends(get_db),
):
    """Executive portfolio KPIs."""
    total_borrowers = db.query(func.count(Borrower.borrower_id)).scalar() or 0
    total_sanctioned = db.query(func.sum(LendingFacility.sanctioned_amount_inr)).scalar() or 0.0
    total_outstanding = db.query(func.sum(LendingFacility.outstanding_principal_inr)).scalar() or 0.0
    overdue_exposure = (
        db.query(func.sum(LendingFacility.outstanding_principal_inr))
        .filter(LendingFacility.days_past_due > 0)
        .scalar()
        or 0.0
    )
    high_crit_count = (
        db.query(func.count(RiskScore.score_id))
        .filter(RiskScore.risk_category.in_(["High", "Critical"]))
        .scalar()
        or 0
    )
    open_alerts = (
        db.query(func.count(Alert.alert_id))
        .filter(~Alert.status.in_(["Resolved", "Closed"]))
        .scalar()
        or 0
    )

    # Exposure at risk & illustrative ECL (assuming average 45% LGD)
    hc_ids = [r[0] for r in db.query(RiskScore.borrower_id).filter(RiskScore.risk_category.in_(["High", "Critical"])).all()]
    exposure_at_risk = (
        db.query(func.sum(LendingFacility.outstanding_principal_inr))
        .filter(LendingFacility.borrower_id.in_(hc_ids))
        .scalar()
        or 0.0
    ) if hc_ids else 0.0

    pred_rows = (
        db.query(
            ModelPrediction.predicted_pd_12m,
            func.sum(LendingFacility.outstanding_principal_inr),
        )
        .join(LendingFacility, ModelPrediction.borrower_id == LendingFacility.borrower_id)
        .group_by(ModelPrediction.borrower_id, ModelPrediction.predicted_pd_12m)
        .all()
    )
    illustrative_ecl = sum(float(pd_val) * 0.45 * float(ead or 0.0) for pd_val, ead in pred_rows)

    return {
        "total_borrowers": int(total_borrowers),
        "total_sanctioned_inr": round(float(total_sanctioned), 2),
        "total_outstanding_inr": round(float(total_outstanding), 2),
        "overdue_exposure_inr": round(float(overdue_exposure), 2),
        "high_critical_borrowers": int(high_crit_count),
        "exposure_at_risk_inr": round(float(exposure_at_risk), 2),
        "open_alerts": int(open_alerts),
        "illustrative_ecl_inr": round(float(illustrative_ecl), 2),
    }


@router.get("/industry-exposure")
def get_industry_exposure(
    _user: User = Depends(require_permission("portfolio", "read")),
    db: Session = Depends(get_db),
):
    """Industry-wise exposure and borrower count."""
    rows = (
        db.query(
            Industry.industry_name,
            func.count(func.distinct(Borrower.borrower_id)).label("borrowers"),
            func.sum(LendingFacility.outstanding_principal_inr).label("outstanding_inr"),
        )
        .join(Borrower, Industry.industry_id == Borrower.industry_id)
        .join(LendingFacility, Borrower.borrower_id == LendingFacility.borrower_id)
        .group_by(Industry.industry_name)
        .order_by(func.sum(LendingFacility.outstanding_principal_inr).desc())
        .all()
    )
    return [
        {"industry": ind, "borrowers": int(cnt), "outstanding_inr": round(float(out or 0.0), 2)}
        for ind, cnt, out in rows
    ]


@router.post("/scenarios/run")
def execute_scenario(
    req: ScenarioRunRequest,
    user: User = Depends(require_permission("scenarios", "run")),
    db: Session = Depends(get_db),
):
    """Run a stress test scenario without mutating baseline borrower data."""
    # Build borrower snapshot dataframe from DB
    stmt_sub = (
        db.query(
            FinancialStatement.borrower_id,
            func.max(FinancialStatement.period_end_date).label("max_dt"),
        )
        .group_by(FinancialStatement.borrower_id)
        .subquery()
    )
    fac_sub = (
        db.query(
            LendingFacility.borrower_id,
            func.sum(LendingFacility.sanctioned_amount_inr).label("sanctioned_inr"),
            func.sum(LendingFacility.outstanding_principal_inr).label("ead_inr"),
            func.max(LendingFacility.days_past_due).label("max_dpd"),
            func.avg(LendingFacility.credit_utilisation_pct).label("avg_util"),
            func.max(LendingFacility.covenant_status).label("cov_status"),
        )
        .group_by(LendingFacility.borrower_id)
        .subquery()
    )
    col_sub = (
        db.query(
            LendingFacility.borrower_id,
            func.sum(Collateral.collateral_value_inr).label("col_val"),
        )
        .join(Collateral, LendingFacility.facility_id == Collateral.facility_id)
        .group_by(LendingFacility.borrower_id)
        .subquery()
    )

    rows = (
        db.query(
            Borrower.borrower_id,
            Borrower.company_name,
            Industry.industry_name,
            Industry.industry_stress_score,
            RiskScore.composite_score,
            RiskScore.risk_category,
            ModelPrediction.predicted_pd_12m,
            FinancialStatement,
            fac_sub.c.sanctioned_inr,
            fac_sub.c.ead_inr,
            fac_sub.c.max_dpd,
            fac_sub.c.avg_util,
            fac_sub.c.cov_status,
            col_sub.c.col_val,
        )
        .join(Industry, Borrower.industry_id == Industry.industry_id)
        .join(RiskScore, Borrower.borrower_id == RiskScore.borrower_id)
        .join(ModelPrediction, Borrower.borrower_id == ModelPrediction.borrower_id)
        .join(stmt_sub, Borrower.borrower_id == stmt_sub.c.borrower_id)
        .join(
            FinancialStatement,
            (FinancialStatement.borrower_id == stmt_sub.c.borrower_id)
            & (FinancialStatement.period_end_date == stmt_sub.c.max_dt),
        )
        .join(fac_sub, Borrower.borrower_id == fac_sub.c.borrower_id)
        .outerjoin(col_sub, Borrower.borrower_id == col_sub.c.borrower_id)
        .all()
    )

    snap_records = [
        {
            "borrower_id": b_id,
            "company_name": cname,
            "industry_name": ind_name,
            "industry_stress_score": ind_stress,
            "baseline_score": b_score,
            "baseline_category": b_cat,
            "baseline_pd": b_pd,
            "revenue_inr": st.revenue_inr,
            "ebitda_inr": st.ebitda_inr,
            "interest_expense_inr": st.interest_expense_inr,
            "total_debt_inr": st.total_debt_inr,
            "shareholder_equity_inr": st.shareholder_equity_inr,
            "current_assets_inr": st.current_assets_inr,
            "current_liabilities_inr": st.current_liabilities_inr,
            "operating_cash_flow_inr": st.operating_cash_flow_inr,
            "sanctioned_amount_inr": sanc,
            "ead_inr": ead,
            "max_dpd": max_dpd,
            "credit_utilisation": (avg_util or 60.0) / 100.0,
            "covenant_breach_flag": 1 if cov_status == "Breached" else 0,
            "delayed_reporting_flag": 1 if st.delayed_reporting_flag else 0,
            "collateral_value_inr": col_val,
            "lgd_pct": 0.45,
        }
        for b_id, cname, ind_name, ind_stress, b_score, b_cat, b_pd, st, sanc, ead, max_dpd, avg_util, cov_status, col_val in rows
    ]
    df_snap = pd.DataFrame(snap_records)
    out = run_stress_scenario(df_snap, req.model_dump())

    sc = Scenario(
        scenario_name=req.scenario_name,
        description=f"Stress run by {user.username}",
        parameters_json=json.dumps(req.model_dump()),
        created_by=user.username,
    )
    db.add(sc)
    db.flush()

    res_objs = [
        ScenarioResult(scenario_id=sc.scenario_id, **r)
        for r in out["borrower_results"].drop(columns=["company_name", "industry_name"]).to_dict(orient="records")
    ]
    db.bulk_save_objects(res_objs)
    record_audit(db, user, "SCENARIO_EXECUTED", "Scenario", str(sc.scenario_id), out["summary"])
    db.commit()

    return {"scenario_id": sc.scenario_id, "summary": out["summary"]}


@router.get("/reports/export")
def export_watchlist_report(
    fmt: str = "xlsx",
    _user: User = Depends(require_permission("reports", "read")),
    db: Session = Depends(get_db),
):
    """Export High/Critical watchlist report as CSV or formatted Excel."""
    rows = (
        db.query(
            Borrower.borrower_id,
            Borrower.company_name,
            Industry.industry_name,
            RiskScore.composite_score,
            RiskScore.risk_category,
            ModelPrediction.predicted_pd_12m,
        )
        .join(Industry, Borrower.industry_id == Industry.industry_id)
        .join(RiskScore, Borrower.borrower_id == RiskScore.borrower_id)
        .join(ModelPrediction, Borrower.borrower_id == ModelPrediction.borrower_id)
        .filter(RiskScore.risk_category.in_(["High", "Critical"]))
        .order_by(RiskScore.composite_score.desc())
        .all()
    )
    df = pd.DataFrame(
        rows,
        columns=["Borrower ID", "Company Name", "Industry", "Risk Score", "Risk Category", "Predicted PD (12M)"],
    )
    if fmt.lower() == "csv":
        return Response(
            content=dataframe_to_csv_bytes(df),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=high_risk_watchlist.csv"},
        )
    xlsx_bytes = dataframe_to_formatted_excel({"Watchlist": df}, report_title="CreditWatch EWS — High Risk Watchlist")
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=high_risk_watchlist.xlsx"},
    )
