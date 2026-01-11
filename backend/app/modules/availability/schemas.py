from pydantic import BaseModel
from datetime import datetime


class BusyInterval(BaseModel):
    start: datetime
    end: datetime
    booking_id: int


class SlotOut(BaseModel):
    start: datetime
    end: datetime
    is_available: bool
    demand_score: float


class AvailabilityResponse(BaseModel):
    resource_id: int
    start: datetime
    end: datetime
    slot_minutes: int
    busy: list[BusyInterval]
    slots: list[SlotOut]
