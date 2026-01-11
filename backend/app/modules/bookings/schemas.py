from datetime import datetime
from pydantic import BaseModel

class BookingCreate(BaseModel):
    resource_id: int
    start_time: datetime
    end_time: datetime
    purpose: str | None = None

class BookingOut(BaseModel):
    id: int
    resource_id: int
    requester_id: int
    status: str
    start_time: datetime
    end_time: datetime
    purpose: str | None = None
    approved_by: int | None = None

    class Config:
        from_attributes = True

class ApproveReject(BaseModel):
    reason: str | None = None
