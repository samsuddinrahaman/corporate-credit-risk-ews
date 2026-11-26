"""Early Warning Alerts & Case Management router."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from api.deps import record_audit, require_permission
from api.schemas.common import AlertAssignRequest, AlertTransitionRequest, InvestigationNoteRequest
from database.models import Alert, AlertHistory, Borrower, InvestigationNote, RiskRule, User
from database.session import get_db
from src.alert_engine.engine import can_transition

router = APIRouter(prefix="/api/v1/alerts", tags=["Alerts"])


@router.get("")
def list_alerts(
    status: str | None = Query(None),
    severity: str | None = Query(None),
    sla_breached: bool | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=200),
    _user: User = Depends(require_permission("alerts", "read")),
    db: Session = Depends(get_db),
):
    """List EWS alerts with filtering and pagination."""
    q = (
        db.query(Alert, Borrower.company_name, RiskRule.rule_name, RiskRule.risk_category)
        .join(Borrower, Alert.borrower_id == Borrower.borrower_id)
        .join(RiskRule, Alert.rule_id == RiskRule.rule_id)
    )
    if status:
        q = q.filter(Alert.status == status)
    if severity:
        q = q.filter(Alert.severity == severity)
    if sla_breached is not None:
        q = q.filter(Alert.sla_breached == sla_breached)

    total = q.count()
    rows = q.order_by(Alert.triggered_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    items = [
        {
            "alert_id": a.alert_id,
            "borrower_id": a.borrower_id,
            "company_name": cname,
            "rule_id": a.rule_id,
            "rule_name": rname,
            "risk_category": rcat,
            "severity": a.severity,
            "status": a.status,
            "priority": a.priority,
            "assigned_to": a.assigned_to,
            "metric_value": a.metric_value,
            "threshold_value": a.threshold_value,
            "triggered_at": a.triggered_at.isoformat(),
            "sla_due_at": a.sla_due_at.isoformat(),
            "sla_breached": a.sla_breached,
        }
        for a, cname, rname, rcat in rows
    ]
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.post("/{alert_id}/assign")
def assign_alert(
    alert_id: str,
    req: AlertAssignRequest,
    user: User = Depends(require_permission("alerts", "assign")),
    db: Session = Depends(get_db),
):
    """Assign an alert to an analyst or manager."""
    alert = db.query(Alert).filter(Alert.alert_id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    prev = alert.status
    alert.assigned_to = req.assigned_to
    if alert.status == "New Alert":
        alert.status = "Assigned"
    db.add(
        AlertHistory(
            alert_id=alert_id,
            from_status=prev,
            to_status=alert.status,
            changed_by=user.username,
            comment=f"Assigned to {req.assigned_to}",
        )
    )
    record_audit(db, user, "ALERT_ASSIGNED", "Alert", alert_id, {"assigned_to": req.assigned_to})
    db.commit()
    return {"alert_id": alert_id, "status": alert.status, "assigned_to": alert.assigned_to}


@router.post("/{alert_id}/transition")
def transition_alert(
    alert_id: str,
    req: AlertTransitionRequest,
    user: User = Depends(require_permission("alerts", "investigate")),
    db: Session = Depends(get_db),
):
    """Transition an alert through the EWS lifecycle with validation and audit logging."""
    alert = db.query(Alert).filter(Alert.alert_id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    if not can_transition(alert.status, req.next_status):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status transition from '{alert.status}' to '{req.next_status}'",
        )
    if req.next_status == "Resolved" and user.role.role_name not in {"Credit Risk Manager", "Administrator"}:
        raise HTTPException(status_code=403, detail="Only Credit Risk Manager or Administrator can resolve alerts")

    prev = alert.status
    alert.status = req.next_status
    if req.next_status == "Escalated":
        alert.escalation_reason = req.comment
    elif req.next_status in {"Resolved", "Closed"}:
        alert.resolution_comments = req.comment

    db.add(
        AlertHistory(
            alert_id=alert_id,
            from_status=prev,
            to_status=req.next_status,
            changed_by=user.username,
            comment=req.comment,
        )
    )
    record_audit(db, user, "ALERT_TRANSITION", "Alert", alert_id, {"from": prev, "to": req.next_status})
    db.commit()
    return {"alert_id": alert_id, "previous_status": prev, "status": alert.status}


@router.post("/{alert_id}/notes")
def add_investigation_note(
    alert_id: str,
    req: InvestigationNoteRequest,
    user: User = Depends(require_permission("alerts", "read")),
    db: Session = Depends(get_db),
):
    """Attach an investigation note to an alert."""
    alert = db.query(Alert).filter(Alert.alert_id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    note = InvestigationNote(
        alert_id=alert_id,
        author_username=user.username,
        note_text=req.note_text,
        evidence_ref=req.evidence_ref,
    )
    db.add(note)
    record_audit(db, user, "INVESTIGATION_NOTE_ADDED", "Alert", alert_id, {"note_preview": req.note_text[:80]})
    db.commit()
    return {"alert_id": alert_id, "note_id": note.note_id, "author": user.username}
