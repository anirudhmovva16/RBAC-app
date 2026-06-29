"""User routes: self-service profile + admin user management."""
import csv
import io
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from .. import audit
from ..database import get_db
from ..deps import can_manage_role, get_current_user, require_min_level
from ..models import ROLE_LEVEL, Role, Status, User
from ..schemas import (
    PasswordChange,
    SelfUpdate,
    UserCreate,
    UserListResponse,
    UserOut,
    UserUpdate,
)
from ..security import hash_password, verify_password

router = APIRouter(prefix="/api/users", tags=["users"])


# ----------------------------------------------------------------------------
# Self-service (any authenticated user)
# ----------------------------------------------------------------------------
@router.get("/me", response_model=UserOut)
def get_my_profile(current: User = Depends(get_current_user)):
    return current


@router.patch("/me", response_model=UserOut)
def update_my_profile(
    body: SelfUpdate,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if body.email and body.email != current.email:
        if db.query(User).filter(User.email == body.email).first():
            raise HTTPException(status.HTTP_409_CONFLICT, "Email already in use")
        current.email = body.email
    if body.name is not None:
        current.name = body.name
    audit.record(db, "UPDATE_SELF", actor=current, target=current)
    db.commit()
    db.refresh(current)
    return current


@router.post("/me/password", status_code=status.HTTP_204_NO_CONTENT)
def change_my_password(
    body: PasswordChange,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(body.current_password, current.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect")
    current.password_hash = hash_password(body.new_password)
    audit.record(db, "CHANGE_PASSWORD", actor=current, target=current)
    db.commit()


# ----------------------------------------------------------------------------
# Listing / search / filter (Manager sees team; Admin+ sees system)
# ----------------------------------------------------------------------------
def _visible_query(db: Session, current: User):
    """Base query scoped to what `current` is allowed to see."""
    q = db.query(User)
    if current.role == Role.SUPER_ADMIN:
        return q
    if current.role == Role.ADMIN:
        # Admins see Users and Managers only.
        return q.filter(User.role.in_([Role.USER, Role.MANAGER]))
    if current.role == Role.MANAGER:
        # Managers see only their own team members.
        return q.filter(User.manager_id == current.id)
    raise HTTPException(
        status.HTTP_403_FORBIDDEN, "You do not have permission to list users"
    )


@router.get("", response_model=UserListResponse)
def list_users(
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    search: str | None = Query(None, description="Match name or email"),
    role: Role | None = None,
    status_filter: Status | None = Query(None, alias="status"),
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    include_deleted: bool = False,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
):
    q = _visible_query(db, current)

    if not include_deleted:
        q = q.filter(User.is_deleted == False)  # noqa: E712
    if search:
        like = f"%{search}%"
        q = q.filter(or_(User.name.ilike(like), User.email.ilike(like)))
    if role:
        q = q.filter(User.role == role)
    if status_filter:
        q = q.filter(User.status == status_filter)
    if created_from:
        q = q.filter(User.created_at >= created_from)
    if created_to:
        q = q.filter(User.created_at <= created_to)

    total = q.count()
    items = (
        q.order_by(User.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return UserListResponse(
        items=items, total=total, page=page, page_size=page_size
    )


@router.get("/export/csv")
def export_csv(
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    search: str | None = None,
    role: Role | None = None,
    status_filter: Status | None = Query(None, alias="status"),
    include_deleted: bool = False,
):
    q = _visible_query(db, current)
    if not include_deleted:
        q = q.filter(User.is_deleted == False)  # noqa: E712
    if search:
        like = f"%{search}%"
        q = q.filter(or_(User.name.ilike(like), User.email.ilike(like)))
    if role:
        q = q.filter(User.role == role)
    if status_filter:
        q = q.filter(User.status == status_filter)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["id", "name", "email", "role", "status", "is_deleted",
         "manager_id", "created_at", "last_login"]
    )
    for u in q.order_by(User.id).all():
        writer.writerow(
            [u.id, u.name, u.email, u.role.value, u.status.value, u.is_deleted,
             u.manager_id or "", u.created_at.isoformat() if u.created_at else "",
             u.last_login.isoformat() if u.last_login else ""]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=users.csv"},
    )


# ----------------------------------------------------------------------------
# Single-user fetch
# ----------------------------------------------------------------------------
def _get_target_or_404(db: Session, user_id: int) -> User:
    target = db.query(User).filter(User.id == user_id).first()
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return target


@router.get("/{user_id}", response_model=UserOut)
def get_user(
    user_id: int,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target = _get_target_or_404(db, user_id)
    if current.role == Role.MANAGER and target.manager_id != current.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not your team member")
    if current.role == Role.USER and target.id != current.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Access denied")
    if current.role == Role.ADMIN and target.role in (Role.ADMIN, Role.SUPER_ADMIN):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Access denied")
    return target


# ----------------------------------------------------------------------------
# Create (Admin & Super Admin)
# ----------------------------------------------------------------------------
@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    body: UserCreate,
    current: User = Depends(require_min_level(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    if not can_manage_role(current, body.role):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            f"You cannot create accounts with role {body.role.value}",
        )
    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already in use")

    if body.manager_id is not None:
        mgr = db.query(User).filter(User.id == body.manager_id).first()
        if mgr is None or mgr.role != Role.MANAGER:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid manager_id")

    user = User(
        name=body.name,
        email=body.email,
        password_hash=hash_password(body.password),
        role=body.role,
        manager_id=body.manager_id,
    )
    db.add(user)
    db.flush()
    audit.record(
        db, "CREATE_USER", actor=current, target=user,
        details=f"Created {user.role.value} {user.email}",
    )
    db.commit()
    db.refresh(user)
    return user


# ----------------------------------------------------------------------------
# Update (Manager: own team; Admin & Super Admin: per hierarchy)
# ----------------------------------------------------------------------------
@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    body: UserUpdate,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target = _get_target_or_404(db, user_id)

    # --- Manager path: may update only their own team members ---
    if current.role == Role.MANAGER:
        if target.manager_id != current.id:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not your team member")
        if body.role is not None or body.manager_id is not None:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN, "Managers cannot change role or assignment"
            )
        _apply_email_name(db, target, body)
        if body.status is not None:
            target.status = body.status
        audit.record(db, "UPDATE_USER", actor=current, target=target)
        db.commit()
        db.refresh(target)
        return target

    # --- Admin / Super Admin path ---
    if ROLE_LEVEL[current.role] < ROLE_LEVEL[Role.ADMIN]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Permission denied")
    if not can_manage_role(current, target.role):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "You cannot modify this account"
        )
    if body.role is not None and not can_manage_role(current, body.role):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            f"You cannot assign role {body.role.value}",
        )

    _apply_email_name(db, target, body)
    if body.status is not None:
        target.status = body.status
    if body.role is not None:
        target.role = body.role
    if body.manager_id is not None:
        mgr = db.query(User).filter(User.id == body.manager_id).first()
        if mgr is None or mgr.role != Role.MANAGER:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid manager_id")
        target.manager_id = body.manager_id

    audit.record(db, "UPDATE_USER", actor=current, target=target)
    db.commit()
    db.refresh(target)
    return target


def _apply_email_name(db: Session, target: User, body: UserUpdate):
    if body.email and body.email != target.email:
        if db.query(User).filter(User.email == body.email).first():
            raise HTTPException(status.HTTP_409_CONFLICT, "Email already in use")
        target.email = body.email
    if body.name is not None:
        target.name = body.name


# ----------------------------------------------------------------------------
# Soft delete (Admin & Super Admin)
# ----------------------------------------------------------------------------
@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    current: User = Depends(require_min_level(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    target = _get_target_or_404(db, user_id)
    if target.id == current.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot delete yourself")
    if not can_manage_role(current, target.role):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "You cannot delete this account"
        )
    target.is_deleted = True
    audit.record(
        db, "DELETE_USER", actor=current, target=target,
        details=f"Soft-deleted {target.role.value} {target.email}",
    )
    db.commit()
