from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import text

def utilization(db: Session, start: datetime, end: datetime, group_by: str):
    if group_by not in {"resource", "department", "type"}:
        raise ValueError("Invalid group_by")

    if group_by == "resource":
        group_expr = "r.name"
        join = "JOIN resources r ON r.id = b.resource_id"
    elif group_by == "department":
        group_expr = "COALESCE(d.name, 'No Department')"
        join = """
          JOIN resources r ON r.id = b.resource_id
          LEFT JOIN departments d ON d.id = r.department_id
        """
    else:
        group_expr = "r.type"
        join = "JOIN resources r ON r.id = b.resource_id"

    q = text(f"""
      SELECT
        {group_expr} AS key,
        SUM(
          EXTRACT(EPOCH FROM (LEAST(b.end_time, :end) - GREATEST(b.start_time, :start)))
        ) / 3600.0 AS booked_hours
      FROM bookings b
      {join}
      WHERE
        b.status IN ('APPROVED','ACTIVE','COMPLETED')
        AND b.end_time > :start
        AND b.start_time < :end
      GROUP BY key
      ORDER BY booked_hours DESC NULLS LAST;
    """)

    rows = db.execute(q, {"start": start, "end": end}).mappings().all()
    return [{"key": r["key"], "booked_hours": float(r["booked_hours"] or 0.0)} for r in rows]


def peaks(db: Session, start: datetime, end: datetime, bucket: str = "hour"):
    if bucket not in {"hour", "day"}:
        raise ValueError("Invalid bucket")

    trunc = "hour" if bucket == "hour" else "day"

    q = text(f"""
      SELECT
        date_trunc('{trunc}', b.start_time) AS bucket_start,
        COUNT(*) AS bookings
      FROM bookings b
      WHERE
        b.status IN ('APPROVED','ACTIVE','COMPLETED')
        AND b.start_time >= :start
        AND b.start_time < :end
      GROUP BY bucket_start
      ORDER BY bucket_start ASC;
    """)

    rows = db.execute(q, {"start": start, "end": end}).mappings().all()
    return [{"bucket_start": r["bucket_start"], "bookings": int(r["bookings"])} for r in rows]


def underutilized(db: Session, start: datetime, end: datetime, threshold: float = 0.2):
    q = text("""
      WITH booked AS (
        SELECT
          r.id AS resource_id,
          r.name AS resource_name,
          COALESCE(SUM(
            EXTRACT(EPOCH FROM (LEAST(b.end_time, :end) - GREATEST(b.start_time, :start)))
          ) / 3600.0, 0.0) AS booked_hours
        FROM resources r
        LEFT JOIN bookings b
          ON b.resource_id = r.id
          AND b.status IN ('APPROVED','ACTIVE','COMPLETED')
          AND b.end_time > :start
          AND b.start_time < :end
        WHERE r.is_active = true
        GROUP BY r.id, r.name
      )
      SELECT
        resource_id, resource_name,
        booked_hours,
        (:total_hours)::float AS total_hours,
        (booked_hours / NULLIF((:total_hours)::float, 0.0)) AS utilization_ratio
      FROM booked
      WHERE (booked_hours / NULLIF((:total_hours)::float, 0.0)) < :threshold
      ORDER BY utilization_ratio ASC;
    """)

    total_hours = (end - start).total_seconds() / 3600.0
    rows = db.execute(
        q,
        {
            "start": start,
            "end": end,
            "threshold": threshold,
            "total_hours": total_hours,
        },
    ).mappings().all()

    return [
        {
            "resource_id": int(r["resource_id"]),
            "resource_name": r["resource_name"],
            "utilization_ratio": float(r["utilization_ratio"] or 0.0),
            "booked_hours": float(r["booked_hours"] or 0.0),
            "total_hours": float(r["total_hours"] or 0.0),
        }
        for r in rows
    ]
