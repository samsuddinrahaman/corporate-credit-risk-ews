"""Borrowers & Borrower 360 router."""

import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from api.deps import require_permission
from database.models import (
    Alert,
    Borrower,
    FinancialRatio,
    FinancialStatement,
    Geography,
    Industry,
    LendingFacility,
    ModelPrediction,
    NonFinancialRiskEvent,
    RiskScore,
    User,
)
from database.session import get_db

router = APIRouter(prefix="/api/v1/borrowers", tags=["Borrowers"])


@router.get("")
def list_borrowers(
    search: str | None = Query(None, description="Search by Borrower ID or Company Name"),
    risk_category: str | None = Query(None),
    industry: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=200),
    _user: User = Depends(require_permission("borrowers", "read")),
    db: Session = Depends(get_db),
):
    """Paginated, filterable list of corporate borrowers with latest risk score and exposure."""
    fac_sub = (
        db.query(
            LendingFacility.borrower_id,
            func.sum(LendingFacility.sanctioned_amount_inr).label("sanctioned_inr"),
            func.sum(LendingFacility.outstanding_principal_inr).label("outstanding_inr"),
            func.max(LendingFacility.days_past_due).label("max_dpd"),
        )
        .group_by(LendingFacility.borrower_id)
        .subquery()
    )

    q = (
        db.query(
            Borrower,
            Industry.industry_name,
            Geography.city,
            Geography.region,
            RiskScore.composite_score,
            RiskScore.risk_category,
            ModelPrediction.predicted_pd_12m,
            fac_sub.c.sanctioned_inr,
            fac_sub.c.outstanding_inr,
            fac_sub.c.max_dpd,
        )
        .join(Industry, Borrower.industry_id == Industry.industry_id)
        .join(Geography, Borrower.geography_id == Geography.geography_id)
        .join(RiskScore, Borrower.borrower_id == RiskScore.borrower_id)
        .join(ModelPrediction, Borrower.borrower_id == ModelPrediction.borrower_id)
        .outerjoin(fac_sub, Borrower.borrower_id == fac_sub.c.borrower_id)
    )

    if search:
        like = f"%{search}%"
        q = q.filter((Borrower.borrower_id.ilike(like)) | (Borrower.company_name.ilike(like)))
    if risk_category:
        q = q.filter(RiskScore.risk_category == risk_category)
    if industry:
        q = q.filter(Industry.industry_name == industry)

    total = q.count()
    rows = (
        q.order_by(RiskScore.composite_score.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = [
        {
            "borrower_id": b.borrower_id,
            "company_name": b.company_name,
            "industry": ind_name,
            "city": city,
            "region": region,
            "internal_credit_rating": b.internal_credit_rating,
            "external_credit_rating": b.external_credit_rating,
            "composite_score": score,
            "risk_category": rcat,
            "predicted_pd_12m": pd12,
            "sanctioned_inr": sanc or 0.0,
            "outstanding_inr": out or 0.0,
            "max_dpd": dpd or 0,
        }
        for b, ind_name, city, region, score, rcat, pd12, sanc, out, dpd in rows
    ]
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/{borrower_id}")
def get_borrower_360(
    borrower_id: str,
    _user: User = Depends(require_permission("borrowers", "read")),
    db: Session = Depends(get_db),
):
    """Comprehensive Borrower 360 profile."""
    b = db.query(Borrower).filter(Borrower.borrower_id == borrower_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Borrower not found")

    facilities = db.query(LendingFacility).filter(LendingFacility.borrower_id == borrower_id).all()
    statements = (
        db.query(FinancialStatement)
        .filter(FinancialStatement.borrower_id == borrower_id)
        .order_by(FinancialStatement.period_end_date.asc())
        .all()
    )
    ratios = (
        db.query(FinancialRatio)
        .filter(FinancialRatio.borrower_id == borrower_id)
        .order_by(FinancialRatio.period_end_date.asc())
        .all()
    )
    score = db.query(RiskScore).filter(RiskScore.borrower_id == borrower_id).first()
    pred = db.query(ModelPrediction).filter(ModelPrediction.borrower_id == borrower_id).first()
    alerts = db.query(Alert).filter(Alert.borrower_id == borrower_id).all()
    nfr = db.query(NonFinancialRiskEvent).filter(NonFinancialRiskEvent.borrower_id == borrower_id).all()

    return {
        "profile": {
            "borrower_id": b.borrower_id,
            "company_name": b.company_name,
            "industry": b.industry.industry_name,
            "city": b.geography.city,
            "state": b.geography.state,
            "region": b.geography.region,
            "business_constitution": b.business_constitution,
            "annual_turnover_inr": b.annual_turnover_inr,
            "internal_credit_rating": b.internal_credit_rating,
            "external_credit_rating": b.external_credit_rating,
            "relationship_manager_id": b.relationship_manager_id,
            "borrower_status": b.borrower_status,
        },
        "risk_assessment": {
            "composite_score": score.composite_score if score else None,
            "risk_category": score.risk_category if score else None,
            "top_contributors": json.loads(score.top_contributors_json) if score else [],
            "predicted_pd_12m": pred.predicted_pd_12m if pred else None,
        },
        "facilities": [
            {
                "facility_id": f.facility_id,
                "facility_type": f.facility_type,
                "exposure_category": f.exposure_category,
                "sanctioned_amount_inr": f.sanctioned_amount_inr,
                "outstanding_principal_inr": f.outstanding_principal_inr,
                "interest_rate_pct": f.interest_rate_pct,
                "secured_status": f.secured_status,
                "credit_utilisation_pct": f.credit_utilisation_pct,
                "days_past_due": f.days_past_due,
                "covenant_status": f.covenant_status,
            }
            for f in facilities
        ],
        "financial_statements": [
            {
                "reporting_period": s.reporting_period,
                "revenue_inr": s.revenue_inr,
                "ebitda_inr": s.ebitda_inr,
                "net_profit_inr": s.net_profit_inr,
                "total_debt_inr": s.total_debt_inr,
                "operating_cash_flow_inr": s.operating_cash_flow_inr,
            }
            for s in statements
        ],
        "financial_ratios": [
            {
                "reporting_period": r.reporting_period,
                "debt_to_equity": r.debt_to_equity,
                "current_ratio": r.current_ratio,
                "interest_coverage_ratio": r.interest_coverage_ratio,
                "dscr": r.dscr,
                "ebitda_margin": r.ebitda_margin,
                "ltv_ratio": r.ltv_ratio,
            }
            for r in ratios
        ],
        "alerts": [
            {
                "alert_id": a.alert_id,
                "rule_id": a.rule_id,
                "severity": a.severity,
                "status": a.status,
                "priority": a.priority,
                "assigned_to": a.assigned_to,
                "sla_breached": a.sla_breached,
            }
            for a in alerts
        ],
        "non_financial_events": [
            {
                "event_date": str(e.event_date),
                "event_type": e.event_type,
                "severity": e.severity,
                "description": e.description,
                "is_synthetic": e.is_synthetic,
            }
            for e in nfr
        ],
    }
