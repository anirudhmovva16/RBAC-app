"""Helper to record audit-log entries."""
from typing import Optional

from sqlalchemy.orm import Session

from .models import AuditLog, User


def record(
    db: Session,
    action: str,
    actor: Optional[User] = None,
    target: Optional[User] = None,
    details: Optional[str] = None,
) -> None:
    """Append an audit-log entry. Caller is responsible for committing."""
    entry = AuditLog(
        actor_id=actor.id if actor else None,
        actor_email=actor.email if actor else None,
        action=action,
        target_id=target.id if target else None,
        target_email=target.email if target else None,
        details=details,
    )
    db.add(entry)
