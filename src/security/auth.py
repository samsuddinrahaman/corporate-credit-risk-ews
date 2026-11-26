"""Password hashing, JWT authentication, and Role-Based Access Control (RBAC)."""

from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt

from src.config import get_settings

# Role -> {(resource, action)} permission matrix enforced by FastAPI dependencies
ROLE_PERMISSIONS: dict[str, set[tuple[str, str]]] = {
    "Risk Analyst": {
        ("portfolio", "read"),
        ("borrowers", "read"),
        ("alerts", "read"),
        ("alerts", "investigate"),
        ("alerts", "escalate"),
        ("scenarios", "read"),
        ("reports", "read"),
    },
    "Relationship Manager": {
        ("portfolio", "read"),
        ("borrowers", "read"),
        ("alerts", "read"),
        ("alerts", "comment"),
        ("reports", "read"),
    },
    "Credit Risk Manager": {
        ("portfolio", "read"),
        ("borrowers", "read"),
        ("alerts", "read"),
        ("alerts", "investigate"),
        ("alerts", "assign"),
        ("alerts", "escalate"),
        ("alerts", "resolve"),
        ("scenarios", "read"),
        ("scenarios", "run"),
        ("rules", "read"),
        ("rules", "approve"),
        ("reports", "read"),
    },
    "Senior Management": {
        ("portfolio", "read"),
        ("borrowers", "read"),
        ("alerts", "read"),
        ("scenarios", "read"),
        ("scenarios", "run"),
        ("reports", "read"),
    },
    "Auditor": {
        ("portfolio", "read"),
        ("borrowers", "read"),
        ("alerts", "read"),
        ("rules", "read"),
        ("audit_logs", "read"),
        ("reports", "read"),
    },
    "Administrator": {
        ("portfolio", "read"),
        ("borrowers", "read"),
        ("alerts", "read"),
        ("alerts", "assign"),
        ("alerts", "investigate"),
        ("alerts", "escalate"),
        ("alerts", "resolve"),
        ("scenarios", "read"),
        ("scenarios", "run"),
        ("rules", "read"),
        ("rules", "configure"),
        ("rules", "approve"),
        ("users", "read"),
        ("users", "manage"),
        ("audit_logs", "read"),
        ("reports", "read"),
    },
}

# Local-only demo accounts (documented in README; never for production use)
DEMO_ACCOUNTS = [
    ("analyst_demo", "Aarav Mehta (Risk Analyst)", "analyst@creditwatch.local", "Analyst@123", "Risk Analyst"),
    ("rm_demo", "Priya Nair (Relationship Manager)", "rm@creditwatch.local", "RmDemo@123", "Relationship Manager"),
    ("crm_demo", "Vikramaditya Rao (Credit Risk Manager)", "crm@creditwatch.local", "CrmDemo@123", "Credit Risk Manager"),
    ("exec_demo", "Ananya Sharma (Senior Management)", "exec@creditwatch.local", "ExecDemo@123", "Senior Management"),
    ("auditor_demo", "Rajesh Iyer (Internal Auditor)", "auditor@creditwatch.local", "Audit@123", "Auditor"),
    ("admin_demo", "System Administrator", "admin@creditwatch.local", "Admin@123", "Administrator"),
]


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(subject: str, role_name: str, expires_minutes: int | None = None) -> str:
    """Create a signed JWT access token."""
    settings = get_settings()
    expire_delta = timedelta(minutes=expires_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role_name,
        "iat": now,
        "exp": now + expire_delta,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token."""
    settings = get_settings()
    return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])


def has_permission(role_name: str, resource: str, action: str) -> bool:
    """Check whether a role has permission for (resource, action)."""
    return (resource, action) in ROLE_PERMISSIONS.get(role_name, set())
