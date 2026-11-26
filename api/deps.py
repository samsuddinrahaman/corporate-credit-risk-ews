"""FastAPI authentication, RBAC permission dependencies, and audit logging."""

import json
from typing import Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from database.models import AuditLog, User
from database.session import get_db
from src.security.auth import decode_access_token, has_permission

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Validate JWT bearer token and return the active User ORM instance."""
    if creds is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    try:
        payload = decode_access_token(creds.credentials)
        username = payload.get("sub")
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token") from exc

    user = db.query(User).filter(User.username == username, User.is_active.is_(True)).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    return user


def require_permission(resource: str, action: str) -> Callable:
    """FastAPI dependency factory enforcing backend RBAC."""

    def _checker(user: User = Depends(get_current_user)) -> User:
        role_name = user.role.role_name
        if not has_permission(role_name, resource, action):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{role_name}' lacks permission '{resource}:{action}'",
            )
        return user

    return _checker


def record_audit(
    db: Session,
    user: User,
    action: str,
    resource_type: str,
    resource_id: str,
    details: dict,
) -> None:
    """Write an immutable audit log entry."""
    db.add(
        AuditLog(
            username=user.username,
            role_name=user.role.role_name,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details_json=json.dumps(details),
        )
    )
