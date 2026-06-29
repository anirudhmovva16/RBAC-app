"""Role-aware dashboard data."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import AuditLog, RefreshSession, Role, Status, User
from ..schemas import UserOut

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _recent_activity(db: Session, target_id: int, limit: int = 5):
    rows = (
        db.query(AuditLog)
        .filter((AuditLog.actor_id == target_id) | (AuditLog.target_id == target_id))
        .order_by(AuditLog.timestamp.desc())
        .limit(limit)
        .all()
    )
    return [
        {"action": r.action, "details": r.details, "timestamp": r.timestamp}
        for r in rows
    ]


@router.get("")
def dashboard(
    current: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    role = current.role

    if role == Role.USER:
        return {
            "role": role.value,
            "profile": UserOut.model_validate(current),
            "account_status": current.status.value,
            "last_login": current.last_login,
            "recent_activity": _recent_activity(db, current.id),
        }

    if role == Role.MANAGER:
        team = (
            db.query(User)
            .filter(User.manager_id == current.id, User.is_deleted == False)  # noqa: E712
            .all()
        )
        active = sum(1 for u in team if u.status == Status.ACTIVE)
        # Recent activity across the manager + the team members.
        team_ids = [current.id] + [u.id for u in team]
        rows = (
            db.query(AuditLog)
            .filter(AuditLog.actor_id.in_(team_ids) | AuditLog.target_id.in_(team_ids))
            .order_by(AuditLog.timestamp.desc())
            .limit(10)
            .all()
        )
        return {
            "role": role.value,
            "team_size": len(team),
            "active_members": active,
            "inactive_members": len(team) - active,
            "team": [UserOut.model_validate(u) for u in team],
            "recent_team_activity": [
                {"action": r.action, "actor_email": r.actor_email,
                 "details": r.details, "timestamp": r.timestamp}
                for r in rows
            ],
        }

    # ADMIN and SUPER_ADMIN share counts; SUPER_ADMIN gets extra data.
    base = db.query(User).filter(User.is_deleted == False)  # noqa: E712
    total_users = base.filter(User.role == Role.USER).count()
    total_managers = base.filter(User.role == Role.MANAGER).count()
    active = base.filter(User.status == Status.ACTIVE).count()
    inactive = base.filter(User.status == Status.INACTIVE).count()

    if role == Role.ADMIN:
        return {
            "role": role.value,
            "total_users": total_users,
            "total_managers": total_managers,
            "active_users": active,
            "inactive_users": inactive,
            "total_accounts": total_users + total_managers,
        }

    # SUPER_ADMIN
    total_admins = base.filter(User.role == Role.ADMIN).count()
    total_super_admins = base.filter(User.role == Role.SUPER_ADMIN).count()
    now = datetime.now(timezone.utc)
    active_sessions = (
        db.query(func.count(RefreshSession.id))
        .filter(RefreshSession.revoked == False, RefreshSession.expires_at > now)  # noqa: E712
        .scalar()
    )
    recent_logs = (
        db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(15).all()
    )
    return {
        "role": role.value,
        "total_users": total_users,
        "total_managers": total_managers,
        "total_admins": total_admins,
        "total_super_admins": total_super_admins,
        "active_users": active,
        "inactive_users": inactive,
        "active_sessions": active_sessions,
        "recent_logs": [
            {"action": r.action, "actor_email": r.actor_email,
             "target_email": r.target_email, "details": r.details,
             "timestamp": r.timestamp}
            for r in recent_logs
        ],
    }
