"""Minimal administrative audit events, committed with the business transaction."""
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from app.models import AuditEvent


def record_event(db, actor, action, entity_type, item, details=None):
    # Never copy request bodies, credentials, email addresses, or contact data.
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Datos duplicados o relacionados con otros registros") from None
    db.add(AuditEvent(user_id=actor.id, action=action, entity_type=entity_type,
                      entity_id=item.id, details=details or {}))
