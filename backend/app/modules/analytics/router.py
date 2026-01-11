from fastapi import APIRouter, Depends, Query
from datetime import datetime
from sqlalchemy.orm import Session

from app.modules.auth.deps import get_db, require_role
from app.modules.analytics import service
from app.modules.analytics.schemas import UtilRow, PeakRow, UnderutilRow
from app.modules.analytics.export import export_csv, export_pdf

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get(
    "/utilization",
    response_model=list[UtilRow],
    dependencies=[Depends(require_role("ADMIN"))],
)
def utilization(
    start: datetime = Query(...),
    end: datetime = Query(...),
    group_by: str = Query("resource"),
    db: Session = Depends(get_db),
):
    return service.utilization(db, start, end, group_by)


@router.get(
    "/peaks",
    response_model=list[PeakRow],
    dependencies=[Depends(require_role("ADMIN"))],
)
def peaks(
    start: datetime = Query(...),
    end: datetime = Query(...),
    bucket: str = Query("hour"),
    db: Session = Depends(get_db),
):
    return service.peaks(db, start, end, bucket)


@router.get(
    "/underutilized",
    response_model=list[UnderutilRow],
    dependencies=[Depends(require_role("ADMIN"))],
)
def underutilized(
    start: datetime = Query(...),
    end: datetime = Query(...),
    threshold: float = Query(0.2, ge=0.0, le=1.0),
    db: Session = Depends(get_db),
):
    return service.underutilized(db, start, end, threshold)


@router.get(
    "/utilization/export",
    dependencies=[Depends(require_role("STAFF"))],
)
def export_utilization(
    start: datetime = Query(...),
    end: datetime = Query(...),
    group_by: str = Query("resource"),
    format: str = Query("csv", pattern="^(csv|pdf)$"),
    db: Session = Depends(get_db),
):
    rows = service.utilization(db, start, end, group_by)

    if format == "csv":
        return export_csv(
            "utilization.csv",
            headers=["key", "booked_hours"],
            rows=rows,
        )

    return export_pdf(
        "utilization.pdf",
        title="Resource Utilization Report",
        rows=rows,
    )


@router.get(
    "/peaks/export",
    dependencies=[Depends(require_role("STAFF"))],
)
def export_peaks(
    start: datetime = Query(...),
    end: datetime = Query(...),
    bucket: str = Query("hour"),
    format: str = Query("csv", pattern="^(csv|pdf)$"),
    db: Session = Depends(get_db),
):
    rows = service.peaks(db, start, end, bucket)

    if format == "csv":
        return export_csv(
            "peaks.csv",
            headers=["bucket_start", "bookings"],
            rows=rows,
        )

    return export_pdf(
        "peaks.pdf",
        title="Peak Usage Report",
        rows=rows,
    )


@router.get(
    "/underutilized/export",
    dependencies=[Depends(require_role("STAFF"))],
)
def export_underutilized(
    start: datetime = Query(...),
    end: datetime = Query(...),
    threshold: float = Query(0.2),
    format: str = Query("csv", pattern="^(csv|pdf)$"),
    db: Session = Depends(get_db),
):
    rows = service.underutilized(db, start, end, threshold)

    if format == "csv":
        return export_csv(
            "underutilized.csv",
            headers=[
                "resource_id",
                "resource_name",
                "utilization_ratio",
                "booked_hours",
                "total_hours",
            ],
            rows=rows,
        )

    return export_pdf(
        "underutilized.pdf",
        title="Underutilized Resources Report",
        rows=rows,
    )
