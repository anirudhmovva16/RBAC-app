"""Super Admin routes: system logs and settings."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from .. import audit
from ..database import get_db
from ..deps import require_role
from ..models import AuditLog, Role, Setting, User
from ..schemas import (
    AuditLogListResponse,
    SettingOut,
    SettingUpdate,
)

router = APIRouter(prefix="/api/admin", tags=["admin"])


# --- System logs (Super Admin only) ---
@router.get("/logs", response_model=AuditLogListResponse)
def get_logs(
    current: User = Depends(require_role(Role.SUPER_ADMIN)),
    db: Session = Depends(get_db),
    action: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
):
    q = db.query(AuditLog)
    if action:
        q = q.filter(AuditLog.action == action)
    total = q.count()
    items = (
        q.order_by(AuditLog.timestamp.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return AuditLogListResponse(
        items=items, total=total, page=page, page_size=page_size
    )


# --- System settings (Super Admin only) ---
@router.get("/settings", response_model=list[SettingOut])
def list_settings(
    current: User = Depends(require_role(Role.SUPER_ADMIN)),
    db: Session = Depends(get_db),
):
    return [SettingOut(key=s.key, value=s.value) for s in db.query(Setting).all()]


@router.put("/settings/{key}", response_model=SettingOut)
def update_setting(
    key: str,
    body: SettingUpdate,
    current: User = Depends(require_role(Role.SUPER_ADMIN)),
    db: Session = Depends(get_db),
):
    setting = db.query(Setting).filter(Setting.key == key).first()
    if setting is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown setting")
    setting.value = body.value
    audit.record(
        db, "UPDATE_SETTING", actor=current,
        details=f"{key} = {body.value}",
    )
    db.commit()
    return SettingOut(key=setting.key, value=setting.value)
