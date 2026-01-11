from fastapi import APIRouter, Depends, Query, HTTPException
from datetime import datetime
from sqlalchemy.orm import Session

from app.modules.auth.deps import get_db, get_current_user
from app.db.models import Resource
from app.modules.availability.schemas import AvailabilityResponse
from app.modules.availability.service import get_availability

router = APIRouter(prefix="/availability", tags=["availability"])


@router.get("", response_model=AvailabilityResponse)
def availability(
    resource_id: int = Query(...),
    start: datetime = Query(...),
    end: datetime = Query(...),
    slot_minutes: int = Query(30, ge=5, le=180),
    db: Session = Depends(get_db),
    _user_and_roles=Depends(get_current_user),
):
    resource = db.get(Resource, resource_id)
    if not resource or not resource.is_active:
        raise HTTPException(status_code=404, detail="Resource not found")

    result = get_availability(
        db=db,
        resource_id=resource_id,
        start=start,
        end=end,
        slot_minutes=slot_minutes,
    )

    return {
        "resource_id": resource_id,
        "start": start,
        "end": end,
        "slot_minutes": slot_minutes,
        "busy": result["busy"],
        "slots": result["slots"],
    }
