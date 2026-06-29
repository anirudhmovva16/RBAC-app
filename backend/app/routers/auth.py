"""Authentication routes: login, refresh, logout."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from jose import JWTError
from sqlalchemy.orm import Session

from .. import audit
from ..database import get_db
from ..deps import get_current_user
from ..models import RefreshSession, User, utcnow
from ..schemas import LoginRequest, RefreshRequest, TokenResponse
from ..security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _issue_tokens(db: Session, user: User) -> TokenResponse:
    access = create_access_token(user.id, user.role.value)
    refresh, jti, expires_at = create_refresh_token(user.id)
    db.add(RefreshSession(jti=jti, user_id=user.id, expires_at=expires_at))
    return TokenResponse(access_token=access, refresh_token=refresh)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email).first()
    # Use a uniform error to avoid leaking which emails exist.
    invalid = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
    )
    if user is None or user.is_deleted or not verify_password(
        body.password, user.password_hash
    ):
        raise invalid
    if user.status.value != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive"
        )

    tokens = _issue_tokens(db, user)
    user.last_login = utcnow()
    audit.record(db, "LOGIN", actor=user, details=f"{user.email} logged in")
    db.commit()
    return tokens


@router.post("/refresh", response_model=TokenResponse)
def refresh(body: RefreshRequest, db: Session = Depends(get_db)):
    invalid = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token"
    )
    try:
        payload = decode_token(body.refresh_token)
        if payload.get("type") != "refresh":
            raise invalid
        jti = payload["jti"]
        user_id = int(payload["sub"])
    except (JWTError, KeyError, TypeError, ValueError):
        raise invalid

    session = (
        db.query(RefreshSession)
        .filter(RefreshSession.jti == jti, RefreshSession.revoked == False)  # noqa: E712
        .first()
    )
    if session is None or session.expires_at.replace(
        tzinfo=timezone.utc
    ) < datetime.now(timezone.utc):
        raise invalid

    user = db.query(User).filter(User.id == user_id).first()
    if user is None or user.is_deleted or user.status.value != "ACTIVE":
        raise invalid

    # Rotate: revoke the old refresh token and issue a fresh pair.
    session.revoked = True
    tokens = _issue_tokens(db, user)
    db.commit()
    return tokens


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    body: RefreshRequest,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Revoke the supplied refresh token (ends that session)."""
    try:
        payload = decode_token(body.refresh_token)
        jti = payload.get("jti")
    except JWTError:
        jti = None
    if jti:
        session = (
            db.query(RefreshSession).filter(RefreshSession.jti == jti).first()
        )
        if session and session.user_id == current.id:
            session.revoked = True
    audit.record(db, "LOGOUT", actor=current, details=f"{current.email} logged out")
    db.commit()
