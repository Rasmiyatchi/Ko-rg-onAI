"""Audit log of staff actions (who changed what, when). Read by the super admin panel."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import AuditLog, User


def audit(db: Session, actor: User | None, action: str, target_type: str | None = None,
          target_id: int | None = None, **details) -> None:
    """Adds an audit row to the current transaction (the caller commits). Never pass secrets in details."""
    clean = {k: v for k, v in details.items() if v is not None}
    db.add(AuditLog(actor_id=actor.id if actor else None, action=action, target_type=target_type,
                    target_id=target_id, details=clean))
