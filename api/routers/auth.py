"""Authentication router."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from api.deps import get_current_user, record_audit
from api.schemas.common import LoginRequest, TokenResponse
from database.models import User
from database.session import get_db
from src.security.auth import create_access_token, verify_password

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate user and issue JWT access token."""
    user = db.query(User).filter(User.username == req.username, User.is_active.is_(True)).first()
    if user is None or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    token = create_access_token(user.username, user.role.role_name)
    record_audit(db, user, "LOGIN", "User", user.username, {"role": user.role.role_name})
    db.commit()
    return TokenResponse(
        access_token=token,
        username=user.username,
        full_name=user.full_name,
        role=user.role.role_name,
    )


@router.get("/me")
def get_me(user: User = Depends(get_current_user)):
    """Return current authenticated user profile."""
    return {
        "username": user.username,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role.role_name,
    }
