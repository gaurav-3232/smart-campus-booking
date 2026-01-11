from sqlalchemy.orm import Session
from app.db.models import UsageLog


def log_event(
    db: Session,
    *,
    action: str,
    resource_id: int,
    user_id: int | None,
    booking_id: int | None = None,
    details: dict | None = None,
):
    db.add(
        UsageLog(
            action=action,
            resource_id=resource_id,
            user_id=user_id,
            booking_id=booking_id,
            details=details or {},
        )
    )
