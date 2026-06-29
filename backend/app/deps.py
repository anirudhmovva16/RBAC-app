"""Authentication and role-based authorization dependencies."""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.orm import Session

from .database import get_db
from .models import ROLE_LEVEL, Role, User
from .security import decode_token

bearer_scheme = HTTPBearer(auto_error=True)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve the authenticated user from a bearer access token."""
    creds_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            raise creds_exc
        user_id = int(payload.get("sub"))
    except (JWTError, TypeError, ValueError):
        raise creds_exc

    user = db.query(User).filter(User.id == user_id).first()
    if user is None or user.is_deleted:
        raise creds_exc
    if user.status != user.status.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive"
        )
    return user


def require_role(*allowed: Role):
    """Dependency factory: allow only the listed roles."""

    def checker(current: User = Depends(get_current_user)) -> User:
        if current.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource",
            )
        return current

    return checker


def require_min_level(min_role: Role):
    """Dependency factory: allow roles at or above the given level."""

    def checker(current: User = Depends(get_current_user)) -> User:
        if ROLE_LEVEL[current.role] < ROLE_LEVEL[min_role]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource",
            )
        return current

    return checker


def can_manage_role(actor: User, target_role: Role) -> bool:
    """Can `actor` create/update/delete an account of `target_role`?

    - SUPER_ADMIN: anyone (including other super admins / admins).
    - ADMIN: only USER and MANAGER accounts.
    - everyone else: no.
    """
    if actor.role == Role.SUPER_ADMIN:
        return True
    if actor.role == Role.ADMIN:
        return target_role in (Role.USER, Role.MANAGER)
    return False
