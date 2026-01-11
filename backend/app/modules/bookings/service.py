from datetime import timedelta

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select
from fastapi import HTTPException

from app.db.models import Booking, Resource, User
from app.modules.policies.resolver import get_effective_policy
from app.modules.analytics.logger import log_event   # ✅ NEW IMPORT


STATUS_REQUESTED = "REQUESTED"
STATUS_APPROVED = "APPROVED"
STATUS_REJECTED = "REJECTED"
STATUS_CANCELLED = "CANCELLED"

CLOSED_STATUSES = {"CANCELLED", "REJECTED"}


# =========================
# Policy helper functions
# =========================

def _check_department_access(rules: dict, user: User, roles: list[str]):
    if "ADMIN" in roles or "STAFF" in roles:
        return

    access = (rules or {}).get("department_access", {"mode": "ALLOW_ALL"})
    mode = access.get("mode", "ALLOW_ALL")
    dept_ids = set(access.get("department_ids", []) or [])

    if mode == "ALLOW_ALL":
        return

    if user.department_id is None:
        raise HTTPException(status_code=403, detail="Department required for booking")

    if mode == "ALLOW_LIST" and user.department_id not in dept_ids:
        raise HTTPException(status_code=403, detail="Department not allowed for this resource")

    if mode == "DENY_LIST" and user.department_id in dept_ids:
        raise HTTPException(status_code=403, detail="Department not allowed for this resource")


def _week_window(dt):
    week_start = dt - timedelta(days=dt.weekday())
    week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
    return week_start, week_start + timedelta(days=7)


def _sum_hours_overlap(bookings: list[Booking], week_start, week_end) -> float:
    total = 0.0
    for b in bookings:
        s = max(b.start_time, week_start)
        e = min(b.end_time, week_end)
        if e > s:
            total += (e - s).total_seconds() / 3600.0
    return total


def _check_max_hours(db, rules: dict, user_id: int, roles: list[str], start_time, end_time):
    if "ADMIN" in roles:
        return

    max_hours = (rules or {}).get("max_hours_per_user_per_week")
    if not max_hours:
        return

    week_start, week_end = _week_window(start_time)

    rows = db.scalars(
        select(Booking).where(
            Booking.requester_id == user_id,
            Booking.status.not_in(list(CLOSED_STATUSES)),
            Booking.end_time > week_start,
            Booking.start_time < week_end,
        )
    ).all()

    current = _sum_hours_overlap(rows, week_start, week_end)
    requested = (end_time - start_time).total_seconds() / 3600.0

    if current + requested > float(max_hours):
        raise HTTPException(
            status_code=403,
            detail=f"Weekly limit exceeded: {max_hours}h/week"
        )


# =========================
# Booking operations
# =========================

def create_booking(db: Session, user_id: int, roles: list[str], data) -> Booking:
    resource = db.get(Resource, data.resource_id)
    if not resource or not resource.is_active:
        raise HTTPException(status_code=404, detail="Resource not found")

    user = db.get(User, user_id)

    rules, _ = get_effective_policy(db, user, resource)

    _check_department_access(rules, user, roles)
    _check_max_hours(db, rules, user_id, roles, data.start_time, data.end_time)

    approval_rules = (rules or {}).get("approval", {})
    require_students = approval_rules.get("required_for_students", True)

    if "ADMIN" in roles or "STAFF" in roles:
        status = STATUS_APPROVED
        approved_by = user_id
    else:
        if require_students or resource.requires_approval:
            status = STATUS_REQUESTED
            approved_by = None
        else:
            status = STATUS_APPROVED
            approved_by = None

    booking = Booking(
        resource_id=data.resource_id,
        requester_id=user_id,
        status=status,
        start_time=data.start_time,
        end_time=data.end_time,
        purpose=data.purpose,
        approved_by=approved_by,
    )

    db.add(booking)
    db.flush()  # ✅ ensure booking.id exists

    log_event(
        db,
        action="BOOKING_CREATED",
        resource_id=booking.resource_id,
        user_id=user_id,
        booking_id=booking.id,
        details={
            "status": booking.status,
            "start_time": str(booking.start_time),
            "end_time": str(booking.end_time),
        },
    )

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Time slot conflict for this resource")

    db.refresh(booking)
    return booking


def approve_booking(db: Session, approver_id: int, booking_id: int) -> Booking:
    booking = db.get(Booking, booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    if booking.status != STATUS_REQUESTED:
        raise HTTPException(status_code=422, detail="Only REQUESTED bookings can be approved")

    booking.status = STATUS_APPROVED
    booking.approved_by = approver_id

    log_event(
        db,
        action="BOOKING_APPROVED",
        resource_id=booking.resource_id,
        user_id=approver_id,
        booking_id=booking.id,
    )

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Cannot approve: conflicts with another booking")

    db.refresh(booking)
    return booking


def reject_booking(db: Session, booking_id: int) -> Booking:
    booking = db.get(Booking, booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    if booking.status != STATUS_REQUESTED:
        raise HTTPException(status_code=422, detail="Only REQUESTED bookings can be rejected")

    booking.status = STATUS_REJECTED

    log_event(
        db,
        action="BOOKING_REJECTED",
        resource_id=booking.resource_id,
        user_id=None,
        booking_id=booking.id,
    )

    db.commit()
    db.refresh(booking)
    return booking


def cancel_booking(db: Session, user_id: int, roles: list[str], booking_id: int) -> Booking:
    booking = db.get(Booking, booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    is_owner = booking.requester_id == user_id
    is_admin_staff = "ADMIN" in roles or "STAFF" in roles

    if not (is_owner or is_admin_staff):
        raise HTTPException(status_code=403, detail="Forbidden")

    if booking.status in (STATUS_CANCELLED, STATUS_REJECTED):
        raise HTTPException(status_code=422, detail="Booking already closed")

    booking.status = STATUS_CANCELLED

    log_event(
        db,
        action="BOOKING_CANCELLED",
        resource_id=booking.resource_id,
        user_id=user_id,
        booking_id=booking.id,
    )

    db.commit()
    db.refresh(booking)
    return booking
