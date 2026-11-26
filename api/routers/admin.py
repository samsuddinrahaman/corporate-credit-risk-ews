"""Administration, rules configuration (with maker-checker), audit logs, and health router."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from api.deps import record_audit, require_permission
from api.schemas.common import RuleThresholdUpdateRequest
from database.models import AuditLog, DataQualityResult, RiskRule, RiskRuleVersion, User
from database.session import get_db

router = APIRouter(prefix="/api/v1/admin", tags=["Administration & Audit"])


@router.get("/rules")
def list_rules(
    _user: User = Depends(require_permission("rules", "read")),
    db: Session = Depends(get_db),
):
    """List all configured EWS rules."""
    rules = db.query(RiskRule).order_by(RiskRule.rule_id.asc()).all()
    return [
        {
            "rule_id": r.rule_id,
            "rule_name": r.rule_name,
            "metric": r.metric,
            "operator": r.operator,
            "threshold": r.threshold,
            "severity": r.severity,
            "risk_category": r.risk_category,
            "sla_hours": r.sla_hours,
            "version": r.version,
            "is_active": r.is_active,
        }
        for r in rules
    ]


@router.put("/rules/{rule_id}")
def update_rule_threshold(
    rule_id: str,
    req: RuleThresholdUpdateRequest,
    user: User = Depends(require_permission("rules", "configure")),
    db: Session = Depends(get_db),
):
    """Update an EWS rule threshold with maker-checker validation and version history."""
    rule = db.query(RiskRule).filter(RiskRule.rule_id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    if req.approved_by and req.approved_by == user.username:
        raise HTTPException(status_code=400, detail="Maker-checker violation: approver cannot be the same as maker")

    prev_threshold = rule.threshold
    rule.threshold = req.new_threshold
    new_ver = f"{rule.version}.1" if "." in rule.version else "1.1"
    rule.version = new_ver

    db.add(
        RiskRuleVersion(
            rule_id=rule_id,
            version=new_ver,
            previous_threshold=prev_threshold,
            new_threshold=req.new_threshold,
            changed_by=user.username,
            approved_by=req.approved_by,
            change_reason=req.change_reason,
        )
    )
    record_audit(
        db,
        user,
        "RULE_THRESHOLD_UPDATED",
        "RiskRule",
        rule_id,
        {"old": prev_threshold, "new": req.new_threshold, "reason": req.change_reason},
    )
    db.commit()
    return {"rule_id": rule_id, "previous_threshold": prev_threshold, "new_threshold": req.new_threshold, "version": new_ver}


@router.get("/audit-logs")
def get_audit_logs(
    limit: int = Query(100, ge=1, le=500),
    _user: User = Depends(require_permission("audit_logs", "read")),
    db: Session = Depends(get_db),
):
    """Retrieve immutable audit trail entries."""
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "audit_id": log.audit_id,
            "username": log.username,
            "role_name": log.role_name,
            "action": log.action,
            "resource_type": log.resource_type,
            "resource_id": log.resource_id,
            "details_json": log.details_json,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]


@router.get("/data-quality")
def get_data_quality_results(
    _user: User = Depends(require_permission("portfolio", "read")),
    db: Session = Depends(get_db),
):
    """Return latest data quality check results."""
    rows = db.query(DataQualityResult).order_by(DataQualityResult.checked_at.desc()).limit(50).all()
    return [
        {
            "check_name": r.check_name,
            "table_name": r.table_name,
            "status": r.status,
            "records_checked": r.records_checked,
            "failures_found": r.failures_found,
            "details": r.details,
        }
        for r in rows
    ]
