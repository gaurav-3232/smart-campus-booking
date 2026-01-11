from pydantic import BaseModel
from datetime import datetime

class UtilRow(BaseModel):
    key: str
    booked_hours: float

class PeakRow(BaseModel):
    bucket_start: datetime
    bookings: int

class UnderutilRow(BaseModel):
    resource_id: int
    resource_name: str
    utilization_ratio: float
    booked_hours: float
    total_hours: float
