from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.db.models import Booking
from app.modules.prediction.rules_based import RulesBasedPredictor

BUSY_STATUSES = {"APPROVED", "ACTIVE"}


def to_utc(dt: datetime) -> datetime:
    """
    Ensure datetime is timezone-aware and in UTC
    """
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _overlaps(
    a_start: datetime,
    a_end: datetime,
    b_start: datetime,
    b_end: datetime,
) -> bool:
    a_start = to_utc(a_start)
    a_end = to_utc(a_end)
    b_start = to_utc(b_start)
    b_end = to_utc(b_end)
    return a_start < b_end and b_start < a_end


def get_availability(
    db: Session,
    resource_id: int,
    start: datetime,
    end: datetime,
    slot_minutes: int,
):
    # Normalize input range
    start = to_utc(start)
    end = to_utc(end)

    # 1️⃣ Fetch busy bookings
    bookings = db.scalars(
        select(Booking).where(
            Booking.resource_id == resource_id,
            Booking.status.in_(BUSY_STATUSES),
            Booking.end_time > start,
            Booking.start_time < end,
        )
    ).all()

    busy = [
        {
            "start": to_utc(b.start_time),
            "end": to_utc(b.end_time),
            "booking_id": b.id,
        }
        for b in bookings
    ]

    # 2️⃣ Demand prediction
    predictor = RulesBasedPredictor(db)
    scores = predictor.demand_scores(resource_id, start, end, slot_minutes)

    # 3️⃣ Build slot grid
    slots = []
    cur = start
    step = timedelta(minutes=slot_minutes)

    while cur < end:
        slot_start = to_utc(cur)
        slot_end = to_utc(min(cur + step, end))

        is_free = True
        for b in bookings:
            if _overlaps(
                slot_start,
                slot_end,
                b.start_time,
                b.end_time,
            ):
                is_free = False
                break

        slots.append({
            "start": slot_start,
            "end": slot_end,
            "is_available": is_free,
            "demand_score": round(float(scores.get(slot_start, 0.0)), 3),
        })

        cur += step

    return {
        "busy": busy,
        "slots": slots,
    }
