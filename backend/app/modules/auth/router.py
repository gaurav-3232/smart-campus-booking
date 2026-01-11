from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.modules.auth.deps import (
    get_db,
    get_current_user,
    require_any_role,
)
from app.modules.bookings.schemas import BookingCreate, BookingOut
from app.modules.bookings import service
from app.db.models import Booking

router = APIRouter(prefix="/bookings", tags=["bookings"])

# ------------------------
# Create booking (any user)
# ------------------------
@router.post("", response_model=BookingOut)
def create_booking(
    payload: BookingCreate,
    db: Session = Depends(get_db),
    user_and_roles=Depends(get_current_user),
):
    user, roles = user_and_roles
    return service.create_booking(db, user.id, roles, payload)

# ------------------------
# List my bookings
# ------------------------
@router.get("", response_model=list[BookingOut])
def list_my_bookings(
    db: Session = Depends(get_db),
    user_and_roles=Depends(get_current_user),
):
    user, _ = user_and_roles
    rows = db.scalars(
        select(Booking)
        .where(Booking.requester_id == user.id)
        .order_by(Booking.start_time.desc())
    ).all()
    return list(rows)

# ------------------------
# Cancel booking
# ------------------------
@router.post("/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    user_and_roles=Depends(get_current_user),
):
    user, roles = user_and_roles
    return service.cancel_booking(db, user.id, roles, booking_id)

# ======================================================
# ✅ APPROVALS (STAFF OR ADMIN)  ← THIS IS THE FIX
# ======================================================

# List all REQUESTED bookings
@router.get(
    "/requested",
    response_model=list[BookingOut],
    dependencies=[Depends(require_any_role("STAFF", "ADMIN"))],
)
def list_requested_bookings(db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Booking)
        .where(Booking.status == "REQUESTED")
        .order_by(Booking.start_time.asc())
    ).all()
    return list(rows)

# Approve booking
@router.post(
    "/{booking_id}/approve",
    response_model=BookingOut,
    dependencies=[Depends(require_any_role("STAFF", "ADMIN"))],
)
def approve_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    user_and_roles=Depends(get_current_user),
):
    user, _ = user_and_roles
    return service.approve_booking(db, user.id, booking_id)

# Reject booking
@router.post(
    "/{booking_id}/reject",
    response_model=BookingOut,
    dependencies=[Depends(require_any_role("STAFF", "ADMIN"))],
)
def reject_booking(
    booking_id: int,
    db: Session = Depends(get_db),
):
    return service.reject_booking(db, booking_id)
