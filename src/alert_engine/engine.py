"""Configurable EWS rules evaluation, deduplication, SLA tracking, and lifecycle workflow."""

import hashlib
import operator
from datetime import datetime, timedelta
from typing import Any

from src.config import load_yaml_config

OPERATORS = {
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
    "==": operator.eq,
}

VALID_TRANSITIONS: dict[str, set[str]] = {
    "New Alert": {"Assigned", "Under Review", "Closed"},
    "Assigned": {"Under Review", "Escalated", "Action Required", "Resolved"},
    "Under Review": {"Escalated", "Action Required", "Resolved"},
    "Escalated": {"Action Required", "Resolved"},
    "Action Required": {"Resolved", "Escalated"},
    "Resolved": {"Closed", "Under Review"},  # Supports reopening
    "Closed": {"Under Review"},  # Supports reopening if condition recurs
}

SEVERITY_PRIORITY = {"Critical": "P1", "High": "P2", "Medium": "P3", "Low": "P4"}


def make_dedup_key(borrower_id: str, rule_id: str) -> str:
    """Create a deterministic deduplication key for (borrower_id, rule_id)."""
    return hashlib.sha256(f"{borrower_id}:{rule_id}".encode("utf-8")).hexdigest()[:32]


def evaluate_borrower_rules(
    borrower_id: str,
    metrics: dict[str, Any],
    rules: list[dict[str, Any]] | None = None,
    existing_open_dedup_keys: set[str] | None = None,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Evaluate all active EWS rules for a borrower, deduplicating against open alerts."""
    if rules is None:
        rules = load_yaml_config("ews_rules.yaml")["rules"]
    if existing_open_dedup_keys is None:
        existing_open_dedup_keys = set()
    now = now or datetime.utcnow()

    triggered: list[dict[str, Any]] = []
    for rule in rules:
        if not rule.get("is_active", True):
            continue
        metric_name = rule["metric"]
        val = metrics.get(metric_name)
        if val is None:
            continue
        op_fn = OPERATORS.get(rule["operator"])
        if op_fn is None:
            continue

        threshold = float(rule["threshold"])
        if op_fn(float(val), threshold):
            dedup_key = make_dedup_key(borrower_id, rule["rule_id"])
            if dedup_key in existing_open_dedup_keys:
                continue  # Prevent duplicate active alerts
            sla_hours = int(rule.get("sla_hours", 48))
            severity = str(rule["severity"])
            triggered.append(
                {
                    "borrower_id": borrower_id,
                    "rule_id": rule["rule_id"],
                    "severity": severity,
                    "status": "New Alert",
                    "priority": SEVERITY_PRIORITY.get(severity, "P2"),
                    "metric_value": round(float(val), 4),
                    "threshold_value": threshold,
                    "triggered_at": now,
                    "sla_due_at": now + timedelta(hours=sla_hours),
                    "sla_breached": False,
                    "dedup_key": dedup_key,
                }
            )
    return triggered


def can_transition(current_status: str, next_status: str) -> bool:
    """Validate whether an alert status transition is permitted."""
    return next_status in VALID_TRANSITIONS.get(current_status, set())
